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
| `admin` | Everything (`S.canEdit`): admin tiles, accounts, internal items. |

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

## Admin features added after the move

- Admin page top: stats (`#admStats`: specialties, doctors, weekly slots, rooms) and a search over specialties and doctors (`asSearch`). Clicking a doctor opens `docCard`.
- «التخصصات» tile (`#spPanel`): save a new specialty before any doctor has it (`meta/speclist`, `S.specSaved`), list all with doctor counts, rename (`spRenameDialog`) or remove unused ones. A new specialty typed in «دكتور جديد» is saved there too.
- «التخصص الدقيق والخدمات» (`#infoPanel`) has a search by clinic or doctor (`infSearch`).
- «دكتور جديد» (`#drPanel`) is a 3-step form with a live preview (`drPrev`). Doctors under negotiation are now called «دكاترة تحت التفاوض» (the name «التسكين» belongs to the rooms page).
- Sidebar: one large logo (`img/logo.png`) in a white card at the top; styles in `<style id="side2">`.

## Testing

- Playwright is available. To test Firebase, serve a copy of the site locally and replace the gstatic requests with a simple `window.firebase` stub (memory, `onAuthStateChanged`, `ref().on/once/set`).
- Put the role in localStorage and check `S.canEdit / canChange / canPost` through `window.__S = S`, added to the test copy only.
- Always check the syntax: take the main script and run `node --check`.

## Open items (as of 2026-12-24)

1. **Done:** the old data was imported (46 items) from Admin ← «نسخة البيانات».
2. **Done:** places are shown as «حجرة … + number» (`ROOM_NEW` map next to `const D`; the sheet keeps the old clinic names and the code translates them), and the «التسكين» page (`#rooms`, `renderRooms`) shows each room as a card per floor with its doctors, times, case counts and status. Staff only, not visitors. Nurse name and ticket number are not part of this system.
3. **Done (owner answered):** Wednesday sonar 12–3 stays د نهلة مجدي; pediatrics, د الدداموني and surgery stay as the sheet; Wednesday physio = kids sessions 9–5, men sessions 9–8, men exam 10–4, no behavior sessions; «إيكو بالمجهود» for د يوسف العدوي every Wednesday 5–6 pm (separate slot, room 109; his 3–5 cardiology slot is unchanged); name is د أسماء عوض; د إيمان فادي every Tuesday 6–8; «ميعاد متغير» removed for د الحوفي and د حجازي; د مصطفى شكري = الباطنة العامة والكلى. These were applied on the old Claude artifact and given to the owner as an import file for Firebase.
4. **Not wanted:** the «انضمت إلينا» image for د هبة العجمي, and (for now) a story-size people's schedule.
5. **Open:** an option to hide single empty slots («مواعيد فاضية») so they stay hidden even if the sheet still has them. The owner was asked how they want it; no answer yet.
6. **Open:** 14 doctors still carry «مش موجود في سيستم الأدوار». That note came from the old 141-doctor list; the roles system now has 172 doctors in `staffDirectory`, which needs a login. The owner said they handled it.
7. The custom domain `schedule.islah.me`: not set up yet. It needs `CNAME` and a DNS record.
8. The sheet is synced from two places: the GitHub workflow (this repo) and the owner's Claude task, which updates the old Claude artifact link. The owner asked to keep both running. When the system moves fully to admin entry, disable the workflow, and ask the owner before stopping the Claude task.
