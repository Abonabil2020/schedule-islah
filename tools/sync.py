#!/usr/bin/env python3
"""Sync the published weekly Google Sheet into the schedule page's embedded data.

Usage:
  python3 sync.py fetch                 -> downloads sheet.csv
  python3 sync.py diff  live.html       -> prints changes (JSON) vs the page data
  python3 sync.py build live.html out.html -> writes page with updated data block
"""
import csv, json, re, sys, hashlib, datetime, urllib.request, os

SHEET_ID = "1_clNzgr9N2INHlwY6Hyy3if_KCMEATdm"
GID = "679720642"
HERE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(HERE, "sheet.csv")

# sheet column -> JS weekday (0=Sunday ... 6=Saturday)
COLS = {1: 6, 3: 0, 5: 1, 7: 2, 9: 3, 11: 4, 13: 5}

ROOM_MAP = [  # (keyword in sheet header, room name in page)
    ("الأسنان", "عيادة الأسنان"), ("الأطفال", "عيادة الأطفال"), ("الباطنة", "عيادة الباطنة"),
    ("الجلدية", "عيادة الجلدية"), ("العظام", "عيادة العظام"), ("الجراحة", "عيادة الجراحة"),
    ("الرمد", "عيادة الرمد"), ("الأنف", "عيادة الأنف والأذن"), ("الدور الأرضي", "عيادة الدور الأرضي"),
    ("القلب", "عيادة القلب والإيكو"), ("الأشعة", "عيادة الأشعة والعلاج الطبيعي"), ("العامة", "العيادة العامة"),
]


def fetch():
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&gid={GID}"
    with urllib.request.urlopen(url, timeout=60) as r:
        data = r.read()
    if b"," not in data[:200]:
        raise SystemExit("sheet download did not return CSV")
    open(CSV_PATH, "wb").write(data)


def norm(s):
    s = str(s or "")
    s = re.sub(r"[ًٌٍَُِّْـ]", "", s)
    s = re.sub(r"[أإآا]", "ا", s).replace("ة", "ه").replace("ى", "ي").replace("ؤ", "و").replace("ئ", "ي")
    s = re.sub(r"^\s*د\s*[\.\/]?\s*", "", s)
    s = s.replace("عبد ال", "عبدال")
    s = re.sub(r"[^\w]", "", s)
    return s


def clean(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def is_time(s):
    return bool(re.search(r"\d", s)) and "-" in s and not re.search(r"[a-zA-Z]{2}", s)


def parse_t(tok, default_suffix):
    m = re.match(r"\s*(\d{1,2})(?:[\.:](\d{1,2}))?\s*([صظمك]?)", tok)
    if not m:
        return None, ""
    h, mi, suf = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if suf == "ك":
        suf = "م"
    eff = suf or default_suffix
    if eff == "ص":
        hh = h if h < 12 else 0
    elif eff == "ظ":
        hh = h if h >= 11 else h + 12
    else:
        hh = h if h == 12 else h + 12
    return f"{hh:02d}:{mi:02d}", suf


def parse_range(s):
    a, b = s.split("-", 1)
    e, esuf = parse_t(b, "م")
    st, ssuf = parse_t(a, esuf or "م")
    if st and e and st > e and not ssuf:  # e.g. "11 - 1 م" -> morning start
        st, _ = parse_t(a, "ص")
    return st, e


def room_of(header):
    for k, v in ROOM_MAP:
        if k in header:
            return v
    return None


def load_page(path):
    html = open(path, encoding="utf-8", newline="").read()
    m = re.search(r'(<script type="application/json" id="data">)(.*?)(</script>)', html, re.S)
    return html, m, json.loads(m.group(2))


def parse_sheet(D):
    rows = list(csv.reader(open(CSV_PATH, encoding="utf-8")))
    docs = D["doctors"]
    by_norm = {norm(d["n"]): d for d in docs}
    spec_canon = {}
    for x in docs + D["slots"] + D.get("empty", []):
        if x.get("sp"):
            spec_canon.setdefault(norm(x["sp"]), x["sp"])
    spec_canon.update({norm("فور دي 4D"): "سونار 4D", norm("مسالك ( أطفال & كبار )"): "مسالك (أطفال وكبار)",
                       norm("عظام ( كبار & اطفال )"): "عظام (كبار وأطفال)", norm("طب اسره ( باطنة -اطفال )"): "طب أسرة (باطنة - أطفال)",
                       norm("علاج طبيعي - اطفال"): "علاج طبيعي أطفال", norm("باطنه"): "باطنة وجهاز هضمي",
                       norm("جراحة مخ واعصاب"): "جراحة مخ وأعصاب", norm("صدر"): "صدر"})

    def canon_sp(s):
        return spec_canon.get(norm(s), clean(s))

    slots, empty, newdocs, unknown = [], [], [], []
    room = None
    state = {}
    for ri, row in enumerate(rows):
        row = row + [""] * (15 - len(row))
        cells = [clean(c) for c in row]
        hdr = next((c for c in cells if c.startswith("عيادة") or c == "العيادة العامة"), None)
        if hdr:
            room = room_of(hdr)
            state = {}
            continue
        if not room:
            continue
        for ci, w in COLS.items():
            if room == "عيادة الأسنان" and ci == 13:
                continue
            c = cells[ci]
            if not c:
                continue
            st = state.setdefault(ci, {})
            if is_time(c):
                s, e = parse_range(c)
                if not s:
                    continue
                cell = f"{chr(65 + ci)}{ri + 2}"
                if st.get("svc"):
                    empty.append({"r": room, "w": w, "sp": clean(st["svc"] + " " + st.get("sp", "")), "s": s, "e": e, "svc": 1})
                elif st.get("doc"):
                    d = st["doc"]
                    sp = st.get("sp") or ("أسنان" if room == "عيادة الأسنان" else d.get("sp", ""))
                    if st.get("nt") and re.search(r"اجاز", st["nt"]):
                        sp = d.get("sp", "") if not st.get("sp") else sp
                    x = {"d": d["id"], "_doc": d, "r": room, "w": w, "sp": sp, "s": s, "e": e, "cell": cell}
                    if st.get("nt"):
                        x["nt"] = st["nt"]
                    slots.append(x)
                else:
                    sp = st.get("sp") or ("أسنان" if room == "عيادة الأسنان" else "")
                    empty.append({"r": room, "w": w, "sp": sp, "s": s, "e": e})
                state[ci] = {}
                continue
            # name or spec?
            raw = c
            note = ""
            pm = re.search(r"\(\s*([^)]*)\)", raw)
            looks_name = raw.startswith("د ") or raw.startswith("د.") or norm(raw) in by_norm
            if looks_name:
                if pm and re.search(r"مؤقت", pm.group(1)):
                    note = "مؤقت"
                    raw = raw[:pm.start()].strip()
                sp_in = ""
                if " - " in raw:  # "د آمال العقاد - اسنان اطفال"
                    raw, sp_in = [t.strip() for t in raw.split(" - ", 1)]
                k = norm(raw)
                d = by_norm.get(k)
                if not d:
                    nm = "د. " + re.sub(r"^\s*د\s*[\.\/]?\s*", "", raw).strip()
                    nm = re.sub(r"\s+", " ", nm)
                    d = {"id": "", "n": nm, "g": "f" if re.search(r"(ه|ة|اء|ى)$", nm.split()[1] if len(nm.split()) > 1 else "") else "m",
                         "sp": "", "full": "", "rv": ["جديد من الجدول المعلن"]}
                    by_norm[k] = d
                    newdocs.append(d)
                state[ci] = {"doc": d}
                if sp_in:
                    sps = canon_sp(sp_in)
                    if norm(sps) == norm("اسنان اطفال"):
                        sps = "أسنان أطفال"
                    state[ci]["sp"] = sps
                if note:
                    state[ci]["nt"] = note
            elif re.search(r"كشف|علاج طبيعي", raw) and not st.get("doc") and not st.get("sp"):
                state[ci] = {"svc": raw}
            elif st.get("svc"):
                st["sp"] = clean(st.get("sp", "") + " " + raw)
            else:
                if re.search(r"اجاز", raw):
                    st["nt"] = raw
                else:
                    if pm and re.search(r"مؤقت", pm.group(1)):
                        st["nt"] = "مؤقت"
                        raw = raw[:pm.start()].strip()
                    st["sp"] = canon_sp(raw)
    return slots, empty, newdocs


def merge(D, slots, empty, newdocs):
    """Keep old slot ids (and the 'o' flag) where the slot is the same; report the changes."""
    D = json.loads(json.dumps(D))
    filled = []
    docs = {d["id"]: d for d in D["doctors"]}
    nextn = max(int(re.sub(r"\D", "", d["id"]) or 0) for d in D["doctors"]) + 1
    for d in newdocs:
        d["id"] = f"D{nextn:03d}"; nextn += 1
        docs[d["id"]] = d
    for x in slots:
        if not x["d"]:  # a doctor that is new in the sheet got its id just above
            x["d"] = x["_doc"]["id"]
        x.pop("_doc", None)
        d = docs[x["d"]]
        if not d.get("sp") and x.get("sp") and not x.get("nt"):
            d["sp"] = x["sp"]
            d["rv"] = [r for r in d.get("rv", []) if "التخصص" not in r]
            filled.append(f'تخصص اتحدد: {d["n"]} ← {x["sp"]}')
    old = list(D["slots"])
    used = set()
    out = []

    def take(pred):
        for o in old:
            if o["id"] not in used and pred(o):
                used.add(o["id"]); return o
        return None
    for x in slots:
        o = take(lambda o: o["r"] == x["r"] and o["w"] == x["w"] and o["d"] == x["d"] and o["s"] == x["s"]) \
            or take(lambda o: o["r"] == x["r"] and o["w"] == x["w"] and o["d"] == x["d"]) \
            or take(lambda o: o["r"] == x["r"] and o["w"] == x["w"] and o["s"] == x["s"])
        y = {"id": o["id"] if o else "G" + hashlib.md5(f'{x["r"]}{x["w"]}{x["s"]}{x["d"]}'.encode()).hexdigest()[:6],
             "d": x["d"], "r": x["r"], "w": x["w"], "sp": x["sp"], "s": x["s"], "e": x["e"], "o": (o or {}).get("o", 0), "cell": (o or {}).get("cell") or x["cell"]}
        if x.get("nt"):
            y["nt"] = x["nt"]
        out.append((o, y))
    DAYS = ["الأحد", "الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت"]
    nm = lambda i: docs[i]["n"] if i in docs else i
    ch = []
    for o, y in out:
        where = f'{DAYS[y["w"]]} – {y["r"]} {y["s"]}-{y["e"]}'
        if not o:
            ch.append(f'جديد: {nm(y["d"])} ({where})')
            continue
        if o["d"] != y["d"]:
            ch.append(f'تبديل: {nm(o["d"])} ← {nm(y["d"])} ({where})')
        if (o["s"], o["e"]) != (y["s"], y["e"]) and o["d"] == y["d"]:
            ch.append(f'تغيير ميعاد: {nm(y["d"])} {o["s"]}-{o["e"]} ← {y["s"]}-{y["e"]} ({DAYS[y["w"]]})')
        if o.get("nt", "") != y.get("nt", ""):
            ch.append(f'ملاحظة: {nm(y["d"])} «{o.get("nt", "")}» ← «{y.get("nt", "")}» ({where})')
        if o["sp"] != y["sp"] and o["d"] == y["d"]:
            ch.append(f'تخصص: {nm(y["d"])} «{o["sp"]}» ← «{y["sp"]}» ({where})')
    for o in old:
        if o["id"] not in used:
            ch.append(f'اتشال: {nm(o["d"])} ({DAYS[o["w"]]} – {o["r"]} {o["s"]}-{o["e"]})')
    ch += filled
    for d in newdocs:
        ch.append(f'دكتور جديد: {d["n"]}')
    keyset = lambda L: sorted(json.dumps({k: v for k, v in e.items()}, ensure_ascii=False, sort_keys=True) for e in L)
    if keyset(D.get("empty", [])) != keyset(empty):
        ch.append("المواعيد الفاضية اتغيرت")
    newD = dict(D)
    newD["doctors"] = D["doctors"] + newdocs
    pos = {o["id"]: i for i, o in enumerate(old)}
    out.sort(key=lambda t: pos.get(t[0]["id"], 10**6) if t[0] else 10**6)
    newD["slots"] = [y for _, y in out]
    newD["empty"] = D.get("empty", []) if keyset(D.get("empty", [])) == keyset(empty) else empty
    newD["src"] = {"at": datetime.date.today().isoformat(), "slots": len(out)}
    return newD, ch


def main():
    cmd = sys.argv[1]
    if cmd == "fetch":
        fetch(); print("ok"); return
    html, m, D = load_page(sys.argv[2])
    slots, empty, newdocs = parse_sheet(D)
    newD, ch = merge(D, slots, empty, newdocs)
    if cmd == "diff":
        print(json.dumps({"changes": ch, "slots": len(slots), "empty": len(empty)}, ensure_ascii=False, indent=1))
    elif cmd == "build":
        # keep only meaningful changes: if nothing changed, keep old src date too
        if not ch:
            newD["src"] = D["src"]
        blob = json.dumps(newD, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        out = html[:m.start(2)] + blob + html[m.end(2):]
        open(sys.argv[3], "w", encoding="utf-8", newline="").write(out)
        print(json.dumps({"changes": ch}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
