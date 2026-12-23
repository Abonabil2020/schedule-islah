# CLAUDE.md: Islah clinic schedule (جدول عيادات مجمع الإصلاح الطبي)

Read this first. It holds everything needed to continue the work without starting over.

## Working with the owner (most important)

- The owner manages the clinic complex «مجمع الإصلاح الطبي». Reply in **short Egyptian Arabic**, with no long technical explanations.
- **Never infer.** Write only what you see. If you are unsure about anything (a name, a time, whether a doctor is absent), **ask**.
  The owner said: «مش عاوز استنتاج منك ابدا / اللي تشوفه اكتبه واللي شاكك منو ناقشني».
- **Do not change anything on GitHub (no commit, no push) before the owner approves.** Before each push, list exactly what will change and wait for «نفّذ».
- Do not search for anything or open outside repos and sites without asking first.
- **Images:**
  - A design image means build one like it.
  - The manager's schedule image (جدول اليوم / تعديلات اليوم) means compare it with the system, then apply after confirming the differences («اضبط على صورة المدير»).
- When reporting work, say «حدّثت». Do not say «نشرت» or «published».
- Do not use a clearly AI style in the public designs («ميبانش انها AI ابدًا»). The font is RB (`fonts/RB-*.ttf`).

## Structure

| File | Purpose |
|---|---|
| `index.html` | The whole system in one file: HTML + CSS + JS, plus the base schedule embedded in `<script type="application/json" id="data">`. |
| `database.rules.json` | Firebase Realtime Database security rules. After any change, copy it manually into Firebase ← Realtime Database ← Rules ← Publish. |
| `tools/sync.py` | Syncs the weekly sheet into the `data` block: `fetch` then `build index.html index.html`. |
| `.github/workflows/sheet-sync.yml` | Runs the sync every hour (8 am to 11 pm Cairo) and saves the page if it changed. |
| `fonts/`, `img/` | Fonts and logos. |

- **Hosting:** GitHub Pages from `main` / root. Link: https://abonabil2020.github.io/schedule-islah/
- **Firebase:**
  - Project `islah-schedule` on the free Spark plan, which allows 100 simultaneous connections.
  - The settings are in `window.ISLAH_FIREBASE` just before the main `<script>` in `index.html`.
  - Sign-in is Email/Password. The username is turned into `<user>@islah.clinic`.
  - The first admin is `admin@islah.clinic`, also allowed by `owner` in the settings and in the rules.
- The same code also runs inside a Claude artifact (`window.claude`). This is the old version, and the code picks the mode automatically. Without `ISLAH_FIREBASE` and without `window.claude`, it falls back to a local trial mode (localStorage).
- Most of the code sits inside a single `{ ... }` block, so `const S` is not visible from `page.evaluate`. Function declarations are visible.

## Roles and permissions (`roles/{uid} = {name, user, role}`)

| role | What they can do |
|---|---|
| (visitor, no sign-in) | Public view only (`S.mode='pub'`): the people's schedule, changes, vacations. No internal switch. |
| `nurse` | Names, day schedule (they land on `#day`), alerts board, team messages. |
| `reception` | Same as nurse, plus logging changes and case counts (`S.canChange`). |
| `clinics_manager` / `nursing_manager` | Same as reception. They sign in from «دخول الإدارة». |
| `admin` | Everything (`S.canEdit`): admin tiles, accounts, internal items, placement (التسكين). |

- First page: a landing page (`#land`) with «دخول التمريض», «دخول الاستعلامات», «جدول الزوار», and «دخول الإدارة» in the corner.
- Admin page: icon tiles (`#admTiles`). Each tile opens one panel (`S.admSec`). People with `canChange` see only `#chPanel`.
- In Firebase:
  - `clinicSchedule/*` is public-read except `counts`, `alerts`, `acks` and `msgs`, which are staff-only.
  - `clinicScheduleAdmin/drafts` is admin-only. It holds internal items and doctors under negotiation.

## Data (as `clinicSchedule/<collection>/<id>`)

- **Weekday `w`:** 0=Sunday … 6=Saturday.
- **The `data` block** holds `doctors`, `slots`, `empty` and `rooms`. Every slot has an id `S###`.
- **`changes`** `{t, d, from, to, s, e, at, sub, subNm, note, show, img, created}`
  - `t`: `absent` (apology), `vac` (vacation: appears only in «أطباء في إجازة الفترة القادمة», not in today's changes image), `late`, `time`, `joined`, `left`, `back`.
  - `img:false` hides it from the changes image.
- **`slotEdits`**
  - Changes to a public slot: `ds`, `sp`, `off`, `del`.
  - `N…` = a one-day slot.
  - `X<id>_<i>` = a slot of an added doctor.
  - `cover:{date:'m'|'f'}` = a doctor covering for an unnamed absent colleague.
- **`added`:** doctors added from the system (`A:<id>`).
- **`counts/<date>`:** `{map:{slotId:count}}`.
- **`meta/overrides`:** name, gender and specialty corrections.
- **`meta/physio`, `meta/rooms` (floors), `meta/specs`.**
- **`drafts`** (admin only)
  - Without `kind`: a doctor under negotiation (`R:<id>`).
  - `kind:'slot'`: an internal slot, optionally with `of:<public slot id>`.

## Testing

- Playwright is available. To test Firebase, serve a copy of the site locally and replace the gstatic requests with a simple `window.firebase` stub (memory, `onAuthStateChanged`, `ref().on/once/set`).
- Put the role in localStorage and check `S.canEdit / canChange / canPost` through `window.__S = S`, added to the test copy only.
- Always check the syntax: take the main script and run `node --check`.

## Open items (as of 2026-12-24)

1. **Data move:**
   - The data from the old system was exported to a JSON file and given to the owner.
   - It is imported from Admin ← «نسخة البيانات» ← «استيراد من ملف».
   - Make sure the import is done.
2. **«التسكين» by rooms:**
   - The owner wants places shown as «حجرة + رقمها», like the queue system (clinic-queue), with the section named «التسكين».
   - Room numbers are **not in the data**. The places are names such as «عيادة الأسنان».
   - Ask the owner for each clinic's room number, or for a field to enter them. Also ask what the room tile shows.
3. **Wednesday 23 Dec, still unanswered:**
   - د أميرة الحسيني vs د نهلة مجدي (sonar 12–3).
   - The two unnamed female doctors in pediatrics.
   - د أحمد الدداموني S261.
   - Exercise echo, د يوسف العدوي (today only, or every Wednesday?).
   - Wednesday physiotherapy hours.
   - أسماء عوض/معوض (S018).
   - The surgery row with no time.
4. **Tuesday 22:**
   - Is Eman's slot 6–8 or 8–10?
   - Should «ميعاد متغير» for Ahmed El-Hofy and Ali Hegazy be removed?
5. Mostafa Shokry: «الكلى» or «الكبد»?
6. The «انضمت إلينا» image for د هبة العجمي: no reply yet.
7. The custom domain `schedule.islah.me`: not set up yet. It needs `CNAME` and a DNS record.
8. When the system moves fully to admin entry, the sheet sync is stopped by disabling the workflow.
