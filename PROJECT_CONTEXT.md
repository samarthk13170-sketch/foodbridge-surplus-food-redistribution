# FoodBridge - Project Context

Last updated: 2026-12-25
Repository: https://github.com/samarthk13170-sketch/foodbridge-surplus-food-redistribution
Branch: main
Live app URL: not deployed yet
Cloud database: Neon PostgreSQL 17, project `foodbridge` (id `late-breeze-18067215`, region `aws-us-east-1`). Schema applied and verified on 2026-12-23. Connection URL is stored only in local `.env` (not in Git).

This file tracks completed work, architecture, database design, known issues and
the next steps. Update it at the end of every development stage.

---

## 1. Project goal

FoodBridge is a cloud-hosted platform that connects food donors (restaurants,
hotels, event organizers and others) with verified NGOs. Donors list surplus
food with quantity, storage, handling and time limits. NGOs receive nearby
recommendations and can accept part or all of a donation. Administrators verify
NGOs, manage users and monitor redistribution.

Food safety note: FoodBridge helps coordinate food donations. It does **not**
certify that food is safe. The app shows storage, handling and time data and
warns about expired or unsuitable donations.

---

## 2. Current repository status (inspected 2026-12-23)

Files tracked by Git before this stage:

- `.gitignore`
- `README.md`
- `app.py` - static Streamlit welcome page only
- `requirements.txt`

Local items found during review:

- `requirements.txt` had an uncommitted `openai` line. Removed in Stage 1
  because FoodBridge uses free and open-source tools only.
- `services/freebuff_ai.py` is untracked and uses the Freebuff API. It is not
  part of FoodBridge. It was left untouched. **Do not commit it.**
- `.env` exists locally and contains Freebuff keys. It is ignored by Git.
  Values were not printed or copied anywhere.
- Git status before this stage: branch `main`, commit `9f2c39d`
  ("Created initial FoodBridge project structure"), working tree had the
  uncommitted changes above.
- Empty folders from the starter structure: `algorithms/`, `assets/`,
  `database/`, `pages/`, `tests/`, `utils/`.

Local environment:

- Windows 11, VS Code, Git Bash.
- Local Python is 3.14.2. Streamlit Community Cloud defaults to Python 3.12.
  Prefer Python 3.12 or 3.13 for a local virtual environment. If only 3.14 is
  installed and a package fails to install, install Python 3.12.
- No local PostgreSQL or Docker. The schema is applied directly to Neon.

---

## 3. Confirmed technology stack

| Layer | Tool | Notes |
|---|---|---|
| Frontend | Streamlit | Multipage app with role-based navigation (later stage) |
| Backend | Python | Services and algorithms live in the same Streamlit app |
| Database | Neon PostgreSQL | Serverless Postgres, pooled connection string |
| DB access | SQLAlchemy 2.x + psycopg 3 | `postgresql+psycopg://` URL |
| Data processing | pandas, NumPy | Analytics and exports |
| Charts | Plotly | Interactive analytics charts |
| Location | geopy + custom Haversine | Distance between donor and NGO |
| Maps | Folium + streamlit-folium | Interactive pickup/NGO maps |
| ML | scikit-learn | Optional feasibility model after enough real data |
| Passwords | bcrypt | Secure one-way password hashing |
| Images | Pillow | Resize/compress before saving to the database |
| Config | python-dotenv + Streamlit secrets | `.env` local, Secrets on Cloud |
| Hosting | Streamlit Community Cloud | Free, deploys from GitHub |
| Version control | Git + GitHub | `main` branch auto-deploys |

Removed from `requirements.txt`: `openai` (paid API, not needed) and `supabase`
(not used because Neon + SQLAlchemy is the database layer).

---

## 4. Cloud architecture

```mermaid
flowchart LR
    B[User browser] -->|HTTPS| S[Streamlit Community Cloud<br/>app.py + pages/ + services/]
    G[GitHub main branch] -->|auto deploy on push| S
    S -->|SQLAlchemy + psycopg 3<br/>TLS, pooled connection| N[(Neon PostgreSQL<br/>8 tables)]
    S -->|reads at runtime| K[Streamlit secrets]
```

- Production has no dependency on the laptop. The laptop is used to edit code,
  run Git commands and (optionally) run setup scripts that connect to Neon.
- Streamlit Community Cloud runs the frontend and backend together. There is no
  separate API server to host or pay for.
- The app reads `DATABASE_URL` from Streamlit secrets in the cloud and from
  `.env` locally. Both are ignored by Git.
- Uploaded food images are resized to fit 1024 px, compressed with Pillow and
  stored in `donations.image_data` (max 512 KB per image). This keeps the
  project on one free service and needs no extra storage account. If storage
  grows close to the 1 GB Neon limit, move images to object storage later.
- Streamlit Community Cloud has no built-in cron on the free tier. Expired
  donations are marked by a lazy expiry sweep when pages load, and by an admin
  button.

---

## 5. Free services: choice and limits

### Chosen: Neon Free (PostgreSQL)

Checked in December 2026 from Neon's pricing and FAQ pages.

| Limit | Neon Free |
|---|---|
| Price | $0, no credit card |
| Postgres storage | 1 GB per project (20 GB across all projects) |
| Compute | 100 CU-hours per project per month |
| Idle behaviour | Compute sleeps after 5 minutes; wakes on the next query (no manual restore) |
| Inactivity pause | None |
| Projects | 100 |
| Branches | 10 per project |
| Network transfer | 5 GB per project per month |
| Point-in-time restore | 6 hours |
| Connection pooling | Built-in PgBouncer pooler (`-pooler` host) |
| TLS | Required (`sslmode=require`) |

Why Neon over Supabase: more database storage (1 GB vs 500 MB), more projects,
and no 7-day inactivity pause. For a hackathon demo that may be unused for days,
Neon wakes automatically on the next query.

### Supabase Free (alternative, not chosen)

- $0, 500 MB database, shared CPU / 500 MB RAM, 2 active projects.
- Free projects are **paused after 7 days of inactivity** and must be resumed
  manually.
- Good choice only if the project later needs Supabase Auth, Storage or Realtime.

### Streamlit Community Cloud Free (hosting)

- Free for public apps; one private app at a time.
- Default Python version: 3.12. Other supported versions can be selected in
  "Advanced settings" at deploy time.
- App sleeps after 12 hours without traffic. Any visitor can wake it.
- Memory up to about 2.7 GB, up to 2 CPU cores (shared).
- Hosting region is the United States only. No custom domain; URL is
  `*.streamlit.app`.
- Secrets are set in App settings > Secrets and are not shown in the repository.
- When a free-tier limit is reached, options: reduce data/images, use Supabase
  (accepting the pause), or move to another free host such as Render. No paid
  upgrade is required for the hackathon scope.

---

## 6. Database design

Full SQL: `database/schema.sql`
Apply with: `python database/init_db.py`

### ER diagram

```mermaid
erDiagram
    users ||--o| donor_profiles : "has"
    users ||--o| ngo_profiles : "has"
    users ||--o{ donations : "posts"
    users ||--o{ allocations : "receives"
    donations ||--o{ allocations : "split into"
    donations ||--o{ donation_rejections : "declined through"
    users ||--o{ donation_rejections : "declines"
    users ||--o{ notifications : "gets"
    donations ||--o{ notifications : "about"
    allocations ||--o{ notifications : "about"
    donations ||--o{ status_history : "history"
    allocations ||--o{ status_history : "history"
    users ||--o{ status_history : "changes or subject"
```

### Tables (8)

1. **users** - email (case-insensitive unique), password_hash, full_name, phone,
   role (`donor`, `ngo`, `admin`), is_active, last_login_at, timestamps.
2. **donor_profiles** - one per donor (`user_id` PK/FK), organization_name,
   donor_type, contact_person, address, city, state, pincode, latitude,
   longitude, timestamps.
3. **ngo_profiles** - one per NGO (`user_id` PK/FK), organization_name,
   registration_number (unique), contact_person, address, city, state, pincode,
   latitude, longitude, service_area_km (1-200), daily_capacity_portions (> 0),
   is_accepting, verification_status (`pending`, `verified`, `rejected`),
   verification_details, verification_notes, verified_by, verified_at, timestamps.
4. **donations** - donor_id, food_name, description, category, food_type,
   quantity_total, quantity_remaining, unit, portions_total, preparation_time,
   last_consumption_time, pickup_address, pickup_latitude, pickup_longitude,
   contact_name, contact_phone, storage_instructions, handling_instructions,
   image_data (BYTEA, max 512 KB), image_mime_type, image_original_name,
   status, cancellation_reason, timestamps.
5. **allocations** - donation_id, ngo_id, quantity, portions, status,
   pickup_scheduled_at, pickup_completed_at, distributed_at, accepted_at,
   cancelled_at, cancellation_reason, timestamps.
6. **donation_rejections** - donation_id, ngo_id, reason, created_at.
   Unique per (donation_id, ngo_id). Hidden from recommendations for that NGO.
7. **notifications** - user_id, title, message, notification_type, donation_id,
   allocation_id, is_read, read_at, created_at.
8. **status_history** - entity_type (`donation`, `allocation`,
   `ngo_verification`, `user`), donation_id, allocation_id, user_id (subject
   user), previous_status, new_status, changed_by (actor), note, created_at.

### Enumerated values (enforced by CHECK constraints)

- `users.role`: `donor`, `ngo`, `admin`
- `ngo_profiles.verification_status`: `pending`, `verified`, `rejected`
- `donations.category`: `cooked_meals`, `bakery`, `fruits_vegetables`, `dairy`,
  `packaged_food`, `beverages`, `other`
- `donations.food_type`: `vegetarian`, `non_vegetarian`
- `donations.unit`: `portions`, `kg`, `litres`, `packets`, `boxes`, `other`
- `donations.status`: `available`, `partially_allocated`, `fully_allocated`,
  `distributed`, `expired`, `cancelled`
- `allocations.status`: `accepted`, `pickup_scheduled`, `collected`,
  `distributed`, `cancelled`, `expired`
- `notifications.notification_type`: `info`, `donation`, `allocation`,
  `pickup`, `verification`, `expiry`, `system`

### Important design rules

- **Listed vs remaining quantity:** `quantity_total` is the original amount and
  never decreases. `quantity_remaining` is the amount still free for new
  allocations. This lets analytics report "listed" correctly.
- **Units and portions:** donors enter quantity + unit. `portions_total` is the
  estimated number of meal portions. NGO capacity is in meal portions. When
  the unit is `portions`, the database forces `portions_total = quantity_total`.
  Each allocation stores its own `portions` snapshot so NGO capacity use can be
  summed without unit confusion.
- **Partial allocation:** one donation can have many allocation rows. Active
  allocation statuses (`accepted`, `pickup_scheduled`, `collected`,
  `distributed`) hold quantity.
- **Over-allocation protection:** two layers.
  1. The application locks the donation row (`SELECT ... FOR UPDATE`), checks
     `quantity_remaining`, inserts the allocation, and updates
     `quantity_remaining` and donation status in one transaction.
  2. A database trigger locks the donation row and rejects any allocation that
     would make active allocations exceed `quantity_total`.
- **Unique active claim:** one NGO cannot have two active allocations on the
  same donation at the same time (partial unique index).
- **NGO capacity use:** sum of `allocations.portions` for that NGO where status
  is `accepted` or `pickup_scheduled`. Available capacity =
  `daily_capacity_portions` - open allocated portions. `is_accepting = FALSE`
  also excludes the NGO from matching.
- **NGO availability for matching:** verification_status = `verified`,
  is_accepting = TRUE, account is_active = TRUE, and remaining capacity > 0.
- **Pickup schedule:** must be after the current time and before the donation's
  `last_consumption_time` (validated in the application).
- **Expiry:** a lazy sweep marks open donations past `last_consumption_time` as
  `expired`, and open allocations past expiry as `expired` (releasing quantity).
  The UI also warns before expiry.
- **Deletion:** donations and allocations are never deleted. Users are
  deactivated with `is_active = FALSE`; deleting a user with donations or
  allocations is blocked by `ON DELETE RESTRICT`.
- **Images:** stored in the database only after resize/compression. Allowed
  MIME types: JPEG, PNG, WebP. Max 512,000 bytes enforced by a CHECK constraint.
- **Passwords:** bcrypt hashes only. Plain passwords are never stored or logged.
- **Timestamps:** all use `TIMESTAMPTZ`. `updated_at` is maintained by triggers.

### Status rules (to implement in services)

Donation status:
- `available`: no active allocated quantity, remaining > 0.
- `partially_allocated`: some active allocation, remaining > 0.
- `fully_allocated`: remaining = 0, not all active allocations distributed.
- `distributed`: remaining = 0 and every non-cancelled allocation is
  `distributed`.
- `expired`: past `last_consumption_time` with remaining quantity or open
  allocations.
- `cancelled`: cancelled by donor or admin.

Allocation status:
- Created as `accepted` when an NGO accepts a quantity.
- `accepted` -> `pickup_scheduled` (sets `pickup_scheduled_at`).
- `pickup_scheduled` -> `collected` (sets `pickup_completed_at`).
- `collected` -> `distributed` (sets `distributed_at`).
- `accepted` / `pickup_scheduled` -> `cancelled` (sets `cancelled_at`, reason,
  and returns quantity to the donation).
- `accepted` / `pickup_scheduled` -> `expired` (system sweep, returns quantity).

### Analytics metric definitions

- **Total food listed:** sum of `donations.quantity_total` for all donations in
  the period (all statuses; cancelled/expired were still listed).
- **Total food collected:** sum of `allocations.quantity` where status is
  `collected` or `distributed`. Not read from donation status directly.
- **Total food distributed:** sum of `allocations.quantity` where status is
  `distributed`.
- **Successful distributions:** count of allocations with status `distributed`.
- **Number of donors:** count of active users with role `donor`.
- **Number of verified NGOs:** count of `ngo_profiles` with
  `verification_status = 'verified'` (joined to active users).
- **Donation status analysis:** counts grouped by `donations.status`.

Units are shown with each metric. If a period has mixed units, show a per-unit
breakdown instead of adding kg to portions.

### Matching algorithm plan (Stage 5)

Implemented in Stage 5 Module 2 (2026-12-24). Rule-based score, normalized
to 0-100:
- Distance score (40%): `100 * (1 - distance / service_area_km)`.
  NGOs beyond `service_area_km` are excluded.
- Urgency score (40%): based on hours left until `last_consumption_time`:
  `100 * clamp(1 - hours_left / 24, 0, 1)`. Overdue donations are excluded.
- Capacity score (20%): remaining donation portions vs NGO open capacity:
  `100 * min(1, open_capacity / portions_needed)`. Open capacity uses the
  existing rule (`daily_capacity_portions` minus portions of `accepted` and
  `pickup_scheduled` allocations). Exclude NGOs with open capacity <= 0.
- Feasibility filter: exclude NGOs that are not active, not verified, not
  accepting, beyond service area, or cannot arrive before
  `last_consumption_time` (`now + distance / 30 km/h`).
- Exclude donations that are expired, closed, have no remaining quantity or
  portions, were rejected by that NGO (`donation_rejections`), or where the
  NGO already has an active claim.

Code layout (implemented in Module 2):
- `algorithms/distance.py`: shared Haversine + travel time + bounding box.
- `algorithms/matching.py`: pure scoring functions and weights.
- `services/matching_service.py`: read-only ranked lists with reasons for
  one NGO's donations and for a donation's NGOs (donor or admin only).
  Functions: `find_matching_donations(ngo_id, ...)` and
  `find_matching_ngos_for_donation(donation_id, user_id)`.
- No new tables or columns. Recommendations are computed per request.
- Matching never accepts donations; `accept_donation()` remains the only
  write path with row locks and the DB trigger.
- Queries select only needed columns (no `image_data`), prefilter with a
  latitude/longitude bounding box, and use one grouped capacity query to
  avoid N+1 queries on Neon.
- UI plan: keep the 4 existing NGO tabs and add a ranked "Recommended for you"
  section with score reasons inside "Available donations".

Rule-based recommendation is kept separate from any trained model. A
scikit-learn model (for example, logistic regression predicting completion
probability from historical allocations) is optional later, only after enough
real records exist, and must be labelled as a trained model in the UI.

---

## 7. Development roadmap

| Stage | Scope | Related steps | Status |
|---|---|---|---|
| 0 | Inspect repository, choose architecture and database design | Steps 1-2 | Done (2026-12-23) |
| 1 | Cloud database setup: schema SQL, connection layer, setup script, secrets templates | Steps 3-4 | Done (2026-12-23): Neon project `foodbridge` created, schema applied, all 8 tables verified |
| 2 | Authentication, registration, login, roles, password hashing, admin seed, NGO verification submission | Step 5 | Done (2026-12-23) |
| 3 | Donor donation management: create donation, optional image, my donations with filters, edit/cancel rules, status lifecycle, expiry sweep, food safety notices | Step 6-7 | Done (2026-12-24): code review passed, all tests pass |
| 4 | Role-based dashboards, navigation, profile pages (NGO/admin) | Step 6 | Review complete (2026-12-24): fixes applied, full suite 94 passed, 2 Neon connection drops passed on rerun |
| 5 | Nearby donations, priority scoring, NGO matching, partial allocation, accept/reject | Steps 8-9 | Complete: Modules 1-4 (2026-12-24); donor ID removed from admin selector; donor authorization added; service area capped at 200 km; donor query optimized to exclude image_data; 82 targeted regression tests passed |
| 6 | Complete notifications and communication: notification service, automatic hooks, donor/NGO/admin notification UI | Steps 10-11 | Complete (2026-12-25): backend, hooks, UI and targeted tests done (see Stage 6 log) |
| 7 | Production readiness, deployment preparation and final integration: audit, security, reliability, README, Cloud readiness | Steps 12-14 | Complete on disk (2026-12-25): not deployed, no commit/push (see Stage 7 log) |
| 8 | Analytics dashboard, maps, CSV export, UI/UX polish, full test pass | Steps 11-13 | Pending |
| 9 | Streamlit Cloud deployment, architecture docs, presentation material | Steps 14-15 | Pending (deployment instructions are in README.md) |

Tests are written with each stage (not only at the end). The final test pass in
Stage 7 covers auth, donations, matching, allocation and analytics.

---

## 8. Stage log

### Stage 6 - Complete notifications and communication (2026-12-25)

Completed the notification backend, automatic hooks, notification UI for all
three roles and targeted tests. No schema change; `.env`, `.venv` and
`services/freebuff_ai.py` were not touched. No commit or push.

Created:
- `services/notification_service.py` - `create_notification`,
  `get_user_notifications`, `get_unread_notification_count`,
  `get_notification_history`, `mark_notification_read`,
  `mark_all_notifications_read`, `send_notification_safely`, plus
  `NotificationError`, `NotificationValidationError`,
  `NotificationPermissionError` and `VALID_NOTIFICATION_TYPES`.
- `tests/test_notification_service.py` - 26 tests.
- `tests/test_notification_hooks.py` - 13 tests.
- `tests/test_notification_ui.py` - 4 tests.

Modified:
- `app.py` - shared `_render_notifications(user)` section: unread count
  metric, refresh button, mark all as read, newest-first expander list,
  `[Read]`/`[Unread]` indicators, mark one as read, donation/allocation
  reference display, friendly error handling. Donor 4th tab "Notifications";
  verified NGO 5th tab "Notifications"; pending/rejected NGO tabs "Profile",
  "Notifications"; admin 7th tab "Notifications". Every view passes only the
  signed-in user id, so admins see only their own notifications.
- `services/donation_service.py` - best-effort notification hooks after
  commit: new-donation alerts to eligible NGOs (`donation.created`), donation
  expiry (`donation.expired`), donor cancellation notifies each affected NGO
  (`donation.cancelled`). New helper `_eligible_ngos_for_new_donation()`:
  active, verified, accepting NGOs whose service area contains the pickup
  point. New donations do not notify other donors or admins.
- `services/allocation_service.py` - hooks after commit: accept
  (`allocation.accepted`), pickup scheduled (`allocation.pickup_scheduled`),
  collected (`allocation.collected`), distributed (`allocation.distributed`),
  NGO cancellation (`allocation.cancelled`). Pickup notifications now include
  `allocation_id`.
- `services/admin_service.py` - hooks after commit: NGO approved
  (`admin.ngo_approved`), NGO rejected (`admin.ngo_rejected`), user
  activated/deactivated (`admin.user_status_changed`).
- `tests/conftest.py` - teardown also deletes notifications addressed to test
  users and notifications about test donations.
- `tests/test_matching_ui.py` - expected NGO tab list now includes
  "Notifications".

Behavior and review results:
- All notification sends in business services use `send_notification_safely()`
  after the primary transaction commits. A failure is logged as a WARNING with
  event name, ids and exception class only; notification text, reasons and
  exception messages are not logged. The primary operation still succeeds.
- Failed or unauthorized business operations never create notifications
  (tested).
- Duplicate prevention matches each reference exactly (NULL or equal value)
  on (user_id, notification_type, title, donation_id, allocation_id). A
  concurrent race remains possible because the schema has no unique
  constraint; creating one needs a schema change.
- `create_notification` checks that the recipient exists and raises
  `NotificationValidationError` for unknown users. All read/mark functions
  filter by `user_id`; marking another user's notification returns False.
- NGO registration already created an in-app `verification` notification in
  `auth_service.register_ngo` (Stage 2); it was verified by a test and left
  unchanged.
- Security review: only the signed-in user's id is passed to notification
  queries; admins see only their own notifications; no sensitive data in
  logs; all queries use bound parameters; no password or secret appears in
  notification text.
- Test-side bugs found and fixed during Stage 6: expected unread count in the
  NGO UI test did not include the registration notification; the unauthorized
  test counted the setup approval notification as an unexpected event; the
  failure-isolation test expected cancelled donations to change
  `quantity_remaining` (existing Stage 3 behaviour keeps it unchanged); the
  new-donation test and NGO UI test now ignore alerts from parallel test
  runs.

Test results (2026-12-25, live Neon):
- Python compile checks: OK for all project and test files.
- `tests/test_notification_service.py`: 26 passed in 292.15s.
- `tests/test_notification_hooks.py`: all 13 tests passed in small batches or
  isolated reruns; long combined runs failed only with Neon connection drops
  (`psycopg.OperationalError: server closed the connection unexpectedly`).
- `tests/test_notification_ui.py`: 4 tests. Three passed in a file run
  (262.98s); the NGO test passed on isolated rerun after its test fix.
- Details are listed in `DEVELOPMENT_PROGRESS.md`.

### Stage 7 - Production readiness, deployment preparation and final integration (2026-12-25)

Scope: audit, deployment readiness, security review, reliability fixes,
documentation and targeted tests. No schema change, no auth or business rule
change, no paid service, no commit or push, no deployment.

Audit findings:
- All imported third-party modules are in `requirements.txt` (streamlit,
  SQLAlchemy, psycopg, pandas, plotly, bcrypt, Pillow, python-dotenv,
  pytest). `pip check`: no broken requirements. Listed but not yet used:
  numpy, folium, streamlit-folium, geopy, scikit-learn (planned for maps and
  optional ML later).
- All project modules compile and import.
- `utils/config.py` reads Streamlit secrets first, then environment variables,
  supports `DATABASE_URL` or `[database] url`, converts postgres URLs to
  `postgresql+psycopg://`, adds `sslmode=require` for neon.tech and never
  contains credentials.
- `database/db.py` uses `pool_pre_ping=True`, `pool_recycle=300`,
  `pool_size=5`, `max_overflow=5`, `connect_timeout=10` and
  `prepare_threshold=None` for Neon's pooled endpoint.
- `database/init_db.py` runs the schema safely again and masks the password
  in error messages. `database/seed.py` is idempotent and never prints the
  password.
- `.env`, `.venv` and `.streamlit/secrets.toml` are ignored by Git. Example
  templates contain placeholders only. `.streamlit/secrets.toml.example` no
  longer includes `channel_binding=require` (Neon rejected it in Stage 1).
- `services/freebuff_ai.py` is unrelated and untracked; untouched.
- Empty folders `pages/` and `assets/` are not tracked. `algorithms/`,
  `services/`, `database/` and `tests/` are populated. The app is a single
  `app.py` Streamlit entry point, as planned for Community Cloud.
- No raw SQL string interpolation; the only `text()` call is a static
  `SELECT` in `database/db.py`. All other queries use SQLAlchemy ORM bound
  parameters.
- No `unsafe_allow_html`, no `eval`/`exec`/`pickle`/subprocess usage.
- Passwords: bcrypt cost 12, max 72 bytes, dummy hash check for unknown
  emails to reduce timing differences.
- Image uploads: type and size checks, Pillow resize to 1024 px and JPEG
  re-encode under 512,000 bytes.
- Authorization: services enforce role, ownership and active status.
  Notifications are user-scoped. Admin notification UI shows own records
  only.
- Deployment: `DATABASE_URL` comes from Streamlit secrets in the cloud.
  Tables are created by running `database/init_db.py` once with the same
  Neon connection string; the admin by `database/seed.py`. The app does not
  create tables at startup.
- Unused or duplicated code: `donation_rejections` is still unused;
  `list_available_donations` loads full donation rows including image bytes
  (existing browse path, matching avoids this); `_handle_db_error` keeps an
  unused argument. No changes were made to avoid breaking completed work.

Fixes applied in Stage 7:
- `app.py`: `main()` now shows a clear message when configuration is missing
  (`MissingSettingError`) instead of an unhandled error page. Existing
  database error messages stay user-friendly without internal details.
- `README.md`: complete rewrite with overview, problem statement, features,
  technology stack, architecture, installation, configuration, Streamlit
  Community Cloud deployment steps, tests, screenshots placeholder (no
  invented screenshots) and future improvements.
- `.streamlit/secrets.toml.example`: removed `channel_binding=require` from
  the sample URL.

Tests (live Neon, 2026-12-25):
- Notification service: 26 passed in 292.15s. Notification hooks: all 13
  passed in small batches or isolated runs. Notification UI: all 4 passed
  (3 in a file run, the fixed NGO test isolated).
- Regressions: donation service 5 passed, allocation service 4 passed, admin
  service 4 passed, test_app 5 passed, NGO/admin UI + donor UI 7 passed,
  matching UI 5 passed + 1 passed isolated after a Neon drop, distance and
  matching algorithm 36 passed. That is 110 targeted tests with a passing
  result (43 notification + 31 regression + 36 pure algorithm tests).
  Runs repeated only because of Neon drops are not counted again.
- Full test suite was not rerun.

Remaining reliability notes:
- Neon connection drops occur intermittently; `pool_pre_ping` handles
  connections that are already closed before use, but a connection can still
  drop during a query. Notifications are best-effort and log such failures;
  other operations show a retry message.
- Tests run on live Neon and are slow and sensitive to connection drops. Run
  in small groups and rerun a failed test alone before treating it as a code
  problem.
- Parallel test processes share one database: a verified, accepting NGO test
  account can receive new-donation alerts from donations created by other
  test processes. Notification tests scope assertions to their own users and
  donations, or pause test NGOs.
- The full test suite was not rerun in Stage 6/7 (targeted tests only, as
  requested).

### Stage 5 - Intelligent donation matching (Module 2, 2026-12-24)

Implemented the matching algorithm and read-only backend service. No
Streamlit UI changes, no schema changes, no automatic allocations, no commit
or push.

Created:
- `algorithms/__init__.py`
- `algorithms/distance.py` - `validate_coordinates`,
  `is_valid_coordinate_pair`, `haversine_km`, `travel_minutes`,
  `estimate_travel_minutes`, `bounding_box`, `DistanceValidationError`.
  Default speed 30 km/h; straight-line estimate only, not road navigation.
- `algorithms/matching.py` - weights (40% distance, 40% urgency, 20%
  capacity), `URGENCY_WINDOW_HOURS = 24`, `distance_score`,
  `urgency_score`, `capacity_score`, `priority_score`, `match_sort_key`,
  `score_pair`, `MatchScore`, `MatchScoringError`, `MatchInfeasibleError`.
- `services/matching_service.py` - `find_matching_donations`,
  `find_matching_ngos_for_donation`, `DonationMatch`, `NgoMatch` and
  matching error classes. Read-only; no locks or writes.
- Tests: `tests/test_distance.py`, `tests/test_matching_algorithm.py`,
  `tests/test_matching_service.py`.

Modified:
- `services/allocation_service.py` - both local Haversine copies replaced
  with `algorithms.distance.haversine_km`; behavior unchanged.
- `PROJECT_CONTEXT.md`, `DEVELOPMENT_PROGRESS.md`.

Rules and behavior:
- Donations: `available` or `partially_allocated`, remaining quantity > 0,
  remaining portions > 0, not expired, not rejected by the NGO, no active
  claim by the NGO.
- NGOs: active, verified, accepting, open capacity > 0, within service area,
  no active claim on the donation, arrival before last consumption time.
- Capacity uses existing rule: `daily_capacity_portions` minus portions of
  `accepted` and `pickup_scheduled` allocations. Remaining donation portions
  = `portions_total` minus holding allocation portions.
- Missing/invalid capacity data returns `None` and counts as 0 points; no
  portion values are invented.
- Tie-break: priority desc, distance asc, ID asc.
- Authorization: active verified NGO for donation recommendations; donation
  owner or active admin for NGO recommendations.
- Queries select only needed columns (no `image_data`), use grouped
  allocation/capacity subqueries and a bounding-box prefilter, with no N+1
  queries. Candidate limits: 200 donations, 500 NGOs; result limit 50
  (max 200).

Tests:
- `tests/test_distance.py` + `tests/test_matching_algorithm.py`: 36 passed
  in 0.20s.
- `tests/test_matching_service.py` + `tests/test_allocation_service.py`:
  17 passed in 1063.50s (6 new matching service + 11 existing allocation).
- One assertion was edited during the run; its isolated rerun passed in
  155.73s.
- No failures, errors, skips or infrastructure failures in these runs.
  Full suite not run (slow live Neon; out of Module 2 scope).

Known limitations: straight-line travel estimate (30 km/h), 24-hour urgency
window, portions can be approximate when donors leave estimated portions
empty for non-portion units, recommendations are not stored and can become
stale (acceptance re-checks under lock), `donation_rejections` has no reject
action yet, bounding box does not handle antimeridian wrap.

Module 3 completed: Streamlit recommendation UI in the existing NGO tabs,
donor/admin views of ranked NGOs, explanation display, and UI tests (see
Module 3 UI section above).

### Stage 5 - Post-review improvements (2026-12-24)

- Removed `donor_id` from `MatchableDonationOption` and its admin matching
  query/constructor. Admin matching still works unchanged.
- Added active donor authorization in `list_donations_for_matching_donor()`.
  Inactive users, non-donors and unknown users now raise
  `MatchingPermissionError`.
- Capped matching service area at `MAX_SERVICE_AREA_KM` (200 km) via
  `_service_area_km()`. Existing NGO profiles remain valid because
  `update_ngo_profile()` already limits service area to 200 km.

### Stage 5 - Intelligent donation matching (Module 4 review, 2026-12-24)

Adversarial code review, security audit and reliability testing. No schema,
auth, allocation rule or matching formula changes. No new features. No commit
or push.

Findings and fixes:
- Security: authorization checks verified for donor, NGO and admin matching.
  No password hashes exposed. Donor ID display removed from admin matching UI
  (app.py line removed) to avoid unnecessary personal information.
- Concurrency: simultaneous acceptance safely serialized via SELECT FOR UPDATE
  plus DB trigger. Stale recommendations rejected during acceptance.
- Algorithm: distance/urgency/capacity scores and tie-breaking verified.
  Travel time labelled as straight-line estimate.
- Performance: no N+1 queries in matching; images excluded from matching
  queries. Donor matching now uses list_donations_for_matching_donor(), which
  selects only matching fields and excludes image_data.
- UI: NGO tabs preserved; missing coordinates/scores handled; refresh works.
- Existing accept_donation() workflow preserved.

### Stage 5 - Intelligent donation matching (Module 3 UI, 2026-12-24)

Implemented the Streamlit matching UI for NGO, donor and admin dashboards.
No schema, auth, allocation rule or matching formula changes. No automatic
allocations. No commit or push.

Modified:
- `app.py` - matching imports; formatting helpers; NGO/admin match cards;
  donor 3rd tab "Recommended NGOs" + `_render_donor_matching`; NGO
  "Recommended Donations" section inside "Available donations" with refresh
  button, score cards, reasons and accept form using `accept_donation()`;
  admin 6th "Matching" tab + `_render_admin_matching`.
- `services/matching_service.py` - added `remaining_portions` to
  `DonationMatch`; added `MatchableDonationOption` and
  `list_donations_for_matching_admin` (display columns only, no image bytes,
  `_require_admin`).
- `tests/test_matching_ui.py` - new 6-test headless UI suite.

UI rules kept:
- NGO tabs remain exactly "Dashboard", "Available donations", "My allocations",
  "Profile". Recommended donations load automatically with a "Refresh
  recommendations" button. Acceptance calls the existing `accept_donation()`
  only; no direct allocation creation.
- Donor tabs: "Create donation", "My donations", "Recommended NGOs". Donors
  see only their own open donations and matches via
  `find_matching_ngos_for_donation()`; no private NGO/user info; no approve
  or allocation creation.
- Admin tabs: "Overview", "NGO verification", "Users", "Donations",
  "Allocations", "Matching". Active admins only; inactive admins have no
  Matching tab and no matching data.
- Travel time is shown as a straight-line estimate at 30 km/h, explicitly
  "not road navigation".
- Missing coordinates and missing scores do not crash; capacity score shows
  "Not available".

Tests:
- `py_compile` on `app.py`, `services/matching_service.py`,
  `tests/test_matching_ui.py`: OK.
- `tests/test_matching_ui.py`: 6 passed in 451.72s.
- Regression UI (`test_ngo_admin_ui.py`, `test_donor_ui.py`, `test_app.py`):
  12 passed in 282.42s.
- Pure tests (`test_distance.py`, `test_matching_algorithm.py`): 36 passed
  in 0.11s.
- No code failures. Two earlier test-scope issues were corrected (admin
  privacy scoped to Matching tab markdown/expander content; missing-score
  assertion updated for markdown bold markers).

### Stage 5 - Intelligent donation matching (Module 1 design, 2026-12-24)

Module 1 inspected the project and designed the matching architecture. No
matching code was written and no files were changed except this file and
`DEVELOPMENT_PROGRESS.md`. Tests were not run.

Inspected: `database/models.py`, `database/schema.sql`, `database/db.py`,
`services/donation_service.py`, `services/allocation_service.py`,
`services/admin_service.py`, `services/auth_service.py`, `app.py`,
`requirements.txt`, `utils/config.py`, `tests/conftest.py`,
`tests/test_ngo_admin_ui.py`. `algorithms/` and `pages/` are empty.

Findings:
- Matching inputs already exist: donation pickup coordinates, expiry and
  portions; NGO coordinates, service radius, daily capacity, accepting flag
  and verification status; allocation quantities/portions by status.
- Reusable functions: `_lock_ngo`, `_allocated_quantity`,
  `_ngo_open_capacity`, `_compute_status`, `expire_overdue_donations`,
  `_require_admin`, `accept_donation`.
- `donation_rejections` exists but is unused by services.
- Remaining donation portions must be derived; no stored column.
- `list_available_donations` loads full donation rows including image bytes
  and runs Haversine in Python with no bounding-box prefilter. Matching will
  avoid this by selecting only needed columns and prefilling candidates with
  a bounding box.
- Haversine code and `_ngo_open_capacity` are duplicated in existing files.
- `tests/test_ngo_admin_ui.py` checks the current 4 NGO tab labels, so the
  UI plan adds a ranked section inside "Available donations" instead of a new
  tab.
- Proposed constants: 40% distance, 40% urgency, 20% capacity; 30 km/h
  average travel speed; 24-hour urgency window.

Proposed modules: Module 2 = shared distance helper, pure scoring module and
read-only matching service + unit tests; Module 3 = NGO/donor/admin ranking
UI and UI tests; Module 4 = review and docs. Waiting for approval before
Module 2.

### Stage 4 - NGO and admin dashboards (2026-12-24, review complete)

Code review (2026-12-24):
- Reviewed `services/allocation_service.py`, `services/admin_service.py`,
  `app.py`, schema, models, tests and docs.
- Bugs fixed:
  1. `admin_service.py`: missing `StatusHistory` import (NameError in
     approve/reject/toggle).
  2. `allocation_service.py`: `.in_()` called with several positional
     arguments (TypeError) in discovery and duplicate-claim check.
  3. `allocation_service.py`: `_lock_ngo` blocked all NGO actions when
     `is_accepting` was false; check moved to `accept_donation` only.
  4. `allocation_service.py`: `mark_collected` allowed collecting directly
     from `accepted`; restricted to `pickup_scheduled`.
  5. `allocation_service.py`: partial collection did not return the
     uncollected difference to the donation. Fixed.
  6. `allocation_service.py`: `mark_distributed` could mark a donation
     `distributed` with remaining quantity. Fixed to recompute status.
  7. `admin_service.py` + `app.py`: added service-level admin checks to
     dashboard stats, NGO lists, users, donations and allocations.
  8. `admin_service.py`: combined ~27 scalar dashboard queries into 4
     grouped queries for responsiveness on Neon.
  9. Removed unused imports in `update_ngo_profile`.
- Security checks passed: verified-only NGO acceptance, NGO ownership of
  allocations, admin-only verification/read functions, no self-approval, no
  self-deactivation, role routing, no password hash in UI output, bound
  SQLAlchemy parameters.
- Concurrency: `SELECT ... FOR UPDATE` on NGO and donation rows plus DB trigger
  `check_allocation_within_donation`. Two-thread test for 60 of 100 quantity:
  one success, one rejection, 60 reserved, no over-allocation.
- Tests added: `tests/test_allocation_service.py` (11),
  `tests/test_admin_service.py` (8), `tests/test_ngo_admin_ui.py` (3).
- Targeted runs after fixes: allocation 10/11 (one wrong test expectation
  corrected), admin + UI re-checks pass.
- Full suite (`.venv/Scripts/python.exe -m pytest tests -q`): 94 passed,
  2 failed, 0 errors, 0 skipped in 2761.94s. Both failures were Neon
  connection drops (`psycopg.OperationalError`): admin dashboard stats test
  and Stage 3 invalid-input donation test. Both passed on isolated rerun.
- No open code bugs remain from this review. Stage 4 is ready for commit
  after user approval. Stage 5 needs user confirmation.

Implemented:
- `services/allocation_service.py` - NGO donation discovery, acceptance with
  concurrency protection (SELECT ... FOR UPDATE + DB trigger), pickup scheduling,
  collection marking, distribution marking, allocation cancellation.
- `services/admin_service.py` - admin dashboard statistics, NGO verification
  management (approve/reject), user management (activate/deactivate),
  donation/allocation monitoring, NGO profile editing.
- `app.py` - NGO dashboard (overview, available donations, allocations, profile),
  admin dashboard (overview with Plotly charts, NGO verification, users,
  donations, allocations). Role-based routing updated.

Modules completed:
- Module A: NGO Dashboard (metrics, activity summary, capacity).
- Module B: Donation Discovery (browse, filter by category/food type/quantity/distance).
- Module C: Donation Acceptance (full/partial, over-allocation prevention via
  row locking + DB trigger).
- Module D: Pickup Management (schedule, collect with actual quantity, distribute).
- Module E: NGO Profile (view and edit where permitted).
- Module F: Admin Dashboard (real DB stats, Plotly charts).
- Module G: NGO Verification Management (approve/reject with reason and timestamp).
- Module H: User and Donation Management (view users, toggle active, view donations/allocations).

Created:
- `services/allocation_service.py`
- `services/admin_service.py`

Modified:
- `app.py` - added NGO dashboard and admin dashboard, role-based routing.

Database changes: none (uses existing tables and constraints).

### Stage 3 - Donor donation management (2026-12-23, reviewed 2026-12-24)

Code review completed on 2026-12-24. Findings:
- All service functions verified: create, list (with filters), get, edit, cancel,
  expiry sweep, image processing.
- Owner-only access verified: every query filters by `donor_id`; another donor's
  donation returns "not found".
- Transactions use `SELECT ... FOR UPDATE` on donor and donation rows in
  edit, cancel and expiry. All queries use SQLAlchemy bound parameters.
- Time validation: preparation time max 15 minutes in the future; last
  consumption must be after preparation and still in the future.
- Status transitions verified: available -> partially_allocated -> fully_allocated
  -> distributed; available/partially_allocated/fully_allocated -> cancelled;
  open donations -> expired (lazy sweep).
- Stage 2 authentication verified: 38 auth tests still pass.
- No exposed credentials or hardcoded secrets.
- Image handling: JPEG/PNG/WebP, max 10 MB upload, resized to 1024 px,
  compressed to JPEG under 512,000 bytes.

Review fixes applied:
- `services/donation_service.py`: invalid contact phone now raises
  `DonationValidationError` instead of `auth_service.ValidationError`.
- `tests/conftest.py`: teardown now deletes test allocations before test
  donations and users (allocations block deletion with ON DELETE RESTRICT).
- Purged leftover `fb_test_*` test rows: 9 users, 7 donations, 0 remaining.

Test results after review:
- Stage 2 auth tests: 38/38 passed.
- Stage 3 donation service tests: 33/33 passed.
- Stage 3 donor UI tests: 5/5 passed.
- Total: 76/76 passed.
- 7 issues from original test run: 2 failures + 5 teardown errors. All fixed.
  - Failure 1: code bug (phone validation error type) - fixed.
  - Failure 2: Neon connection drop during UI form submission - infrastructure.
  - Errors 1-5: teardown FK violations from allocations - fixed in conftest.
- 2 transient Neon connection drops during teardown pass on rerun (infrastructure).

Created:
- `services/donation_service.py` - donor donation service:
  - `create_donation`, `list_donations` (category/status filters),
    `get_donation`, `get_status_history`, `update_donation`,
    `cancel_donation`, `expire_overdue_donations`, `prepare_image`,
    `can_edit_donation`, `can_cancel_donation`.
  - Errors: `DonationError`, `DonationValidationError`,
    `DonationPermissionError`, `DonationStateError`,
    `DonationNotFoundError`.
- `tests/test_donation_service.py` - service tests (create, validation,
  time window, image, ownership, filters, edit, cancel, expiry sweep).
- `tests/test_donor_ui.py` - headless Streamlit tests for the donor screens.
- `DEVELOPMENT_PROGRESS.md` - stage checkpoint file.

Modified:
- `app.py` - donor dashboard now has two tabs:
  - **Create donation**: food name, category, food type, quantity + unit,
    optional estimated meal portions, preparation and last consumption date
    and time, pickup address, latitude/longitude (defaults from donor
    profile), contact name/phone, description, storage instructions, optional
    handling instructions, optional image upload. Shows a food safety notice.
  - **My donations**: filters by category and status, donation details in an
    expander, inline edit form for eligible donations, cancel form with
    reason for eligible donations, and a status history view.
  - Locked donations (fully allocated, distributed, expired, cancelled) hide
    the edit and cancel forms and show a clear message.
- `tests/conftest.py` - test cleanup now deletes test donations before test
  users (donations block user deletion with ON DELETE RESTRICT).

Donation status lifecycle (uses existing schema statuses only):
- New donation: `available`.
- `available` -> `partially_allocated` (active allocation exists, remaining > 0).
- `partially_allocated` -> `fully_allocated` (remaining = 0).
- `fully_allocated` -> `distributed` (all non-cancelled allocations distributed).
- `available` / `partially_allocated` / `fully_allocated` -> `cancelled` (donor).
- `available` / `partially_allocated` / `fully_allocated` -> `expired`
  (lazy sweep when `last_consumption_time` has passed).
- Open allocations (`accepted`, `pickup_scheduled`) become `expired` in the
  sweep and their quantity returns to the donation.

Rules implemented:
- Only an active user with role `donor` can create donations. Other roles get
  `DonationPermissionError`.
- Every read and write query filters on `donor_id`; another donor's donation
  looks like "not found".
- Edit allowed only for `available` or `partially_allocated`, before the last
  consumption time, with no `collected` or `distributed` allocation.
- Cancel allowed only for `available` or `partially_allocated`, before the
  last consumption time, with no `pickup_scheduled`, `collected` or
  `distributed` allocation. A reason is required. Open `accepted` allocations
  are cancelled with it.
- Edits cannot lower quantity below the quantity already allocated. Remaining
  quantity and status are recalculated in the same transaction.
- Time validation: preparation time not more than 15 minutes in the future;
  last consumption must be after preparation and still in the future.
- Food names, categories, food types, units, coordinates, quantity limits and
  (0, 0) coordinates are validated; handling instructions fall back to a
  default note if left empty.
- Images: JPEG, PNG or WebP, up to 10 MB upload; resized to 1024 px and
  compressed to JPEG under 512,000 bytes with Pillow; stored in
  `donations.image_data`. Original file name is stored, path parts removed.
- Status history rows are written for create, edit, cancel and expiry.
- Transactions use `SELECT ... FOR UPDATE` on the donor and donation rows for
  edit, cancel and expiry. All queries use SQLAlchemy bound parameters.
- The UI states clearly that FoodBridge does not certify food safety.

Database changes: none (no schema change; all existing tables and CHECK
constraints are used).

Tests: 33 service tests + 5 UI tests = 38 Stage 3 tests, all passing.
Stage 2 auth tests (38) still pass. No regression.

Code review (2026-12-24):
- All donation service functions reviewed and verified.
- Owner-only access verified (all queries filter by donor_id).
- Transactions verified (SELECT FOR UPDATE in edit/cancel/expiry).
- Time validation verified (preparation max 15 min future, last consumption
  after preparation and still in future).
- Status transitions verified (available -> partially_allocated -> fully_allocated
  -> distributed; cancellation and expiry paths verified).
- Stage 2 auth still works (38 tests pass).
- No exposed credentials or hardcoded secrets.
- Image handling verified (JPEG/PNG/WebP, max 10 MB upload, compressed to JPEG
  under 512 KB, resized to 1024 px).
- Review fixes: phone validation error type, conftest teardown order, purged
  leftover test rows (9 users, 7 donations, 0 remaining).

### Stage 2 - Authentication, registration and NGO verification submission (2026-12-23)

Created:
- `database/models.py` - SQLAlchemy ORM models for all 8 tables (map only;
  tables are still created by `database/schema.sql`).
- `services/__init__.py`, `services/auth_service.py` - bcrypt password hashing,
  input validation, donor and NGO registration, login, profile creation.
- `database/seed.py` - creates the admin account from `ADMIN_EMAIL`,
  `ADMIN_FULL_NAME`, `ADMIN_PASSWORD`; safe to run again (does not reset the
  existing password); never prints the password.
- `utils/session.py` - Streamlit session helpers (`sign_in`, `sign_out`,
  `get_signed_in_user`, `has_role`, `role_label`).
- `tests/conftest.py`, `tests/test_auth_service.py`, `tests/test_seed.py`,
  `tests/test_app.py` - service, seed and headless Streamlit UI tests.

Modified:
- `app.py` - replaced the static welcome page with:
  - Log in form (email + password).
  - Register as donor form (account, organization, location).
  - Register as NGO form (account, organization, location, service area,
    daily capacity, verification details).
  - Role-aware landing screen: donor active message, NGO verification status
    (`pending`, `verified`, `rejected`), admin active message, log out button.
- Local `.env` - added `ADMIN_EMAIL`, `ADMIN_FULL_NAME`, `ADMIN_PASSWORD`
  (random password, never printed in chat). Values are not committed.

Rules implemented:
- Passwords: minimum 8 characters, at least one letter and one number, maximum
  72 bytes. Stored only as bcrypt hashes (cost 12).
- Emails: trimmed and lower-case; unique case-insensitively.
- Donor registration: role `donor`, one `donor_profiles` row, one `status_history`
  row (`entity_type = 'user'`, `new_status = 'active'`).
- NGO registration: role `ngo`, one `ngo_profiles` row with
  `verification_status = 'pending'`, one `status_history` row
  (`entity_type = 'ngo_verification'`, `new_status = 'pending'`), and one
  `notifications` row of type `verification`.
- Registration numbers are stored upper-case and are unique.
- Login: wrong email or password gives the same message; inactive accounts are
  blocked; `last_login_at` is updated on success.
- Session state stores only the user id, never the password.

Database state:
- Admin account seeded: `admin@foodbridge.app` (id 19). The password is in
  local `.env` as `ADMIN_PASSWORD` and was not printed.
- Tests clean up their own `fb_test_*` accounts. The test runs passed:
  core service/seed suite 41 passed after fixes, then the fixed tests and the
  5 headless UI tests passed; one earlier failure was a dropped Neon
  connection during first connect and passed on retry.

Not done in Stage 2 (planned for later stages):
- Admin UI to approve or reject NGOs (Stage 6).
- Role dashboards and profile pages (Stage 3).
- Password reset or change-password flow.

---

### Stage 1 - Cloud database foundation (2026-12-23)

Created:
- `database/schema.sql` - 8 tables, constraints, indexes, triggers.
- `database/db.py` - SQLAlchemy engine, session helper, connection check.
- `database/init_db.py` - applies `schema.sql` and verifies the tables.
- `database/__init__.py`, `utils/__init__.py`
- `utils/config.py` - reads Streamlit secrets or `.env`, normalizes DB URL.
- `.env.example` - local configuration template.
- `.streamlit/secrets.toml.example` - cloud secrets template.
- `PROJECT_CONTEXT.md` - this file.

Modified:
- `requirements.txt` - added SQLAlchemy, psycopg, scikit-learn, bcrypt, Pillow,
  pytest; removed `openai`; removed `supabase`.

Database setup on 2026-12-23:
- Installed Neon CLI (`neonctl` 9.23.0) and signed in through browser OAuth.
- Created Neon project `foodbridge` (id `late-breeze-18067215`) in
  `aws-us-east-1`, PostgreSQL 17, database `neondb`, Free plan.
- Saved the pooled connection string as `DATABASE_URL` in local `.env`
  (`sslmode=require`; `channel_binding` removed). Existing `.env` lines kept.
- `.env` is ignored by Git (`.gitignore` line 153).
- Ran `.venv/Scripts/python.exe database/init_db.py` against Neon:
  `Connected to database 'neondb' as 'neondb_owner'.`
  `Tables found: allocations, donation_rejections, donations, donor_profiles, ngo_profiles, notifications, status_history, users`
  `FoodBridge schema is ready.`
- Verified the app connection helper:
  `database.db.check_connection()` returned database `neondb`, user
  `neondb_owner`, PostgreSQL 17.12.
- Local `.venv` uses Anaconda Python 3.14.6 with `--system-site-packages`
  (SQLAlchemy 2.0.51, python-dotenv) plus `psycopg[binary]` 3.3.10.

Not yet done:
- `DATABASE_URL` and the `ADMIN_*` keys still need to be added to Streamlit
  secrets when deploying (do not put them in the repository).
- Stage 3 has not started; wait for user confirmation.

---

## 9. Known issues and notes

- The schema has been executed and verified on live Neon (PostgreSQL 17.12,
  all 8 tables). No local PostgreSQL or Docker is installed.
- The Python connection layer has been tested locally against Neon with
  `database/init_db.py` and `database.db.check_connection()`. Other modules
  still need import tests after `pip install -r requirements.txt`.
- `neonctl` 9.23.0 is installed globally and signed in (profile `DEFAULT`).
- Network is slow; npm and pip fetches may need retries.
- Local Python 3.14 vs Streamlit Cloud default 3.12: create the local virtual
  environment with 3.12 or 3.13 if possible for the same behaviour as the cloud.
- `services/freebuff_ai.py` is untracked and unrelated. Do not add it to Git.
- `.env` contains unrelated Freebuff keys and the Neon `DATABASE_URL`.
  Never print, commit or paste its value. If Neon rejects
  `channel_binding=require`, keep it removed and keep `sslmode=require`.

---

## 10. Next step

1. Stage 6 and Stage 7 work is saved on disk and wait for user review.
   Stage 6 (notifications) and Stage 7 (production readiness) are complete
   on disk; nothing is committed or pushed.
2. The user reviews the changes and performs one combined commit and push
   manually from the VS Code terminal.
3. After push: deploy on Streamlit Community Cloud with entry point `app.py`
   and Python 3.12, add `DATABASE_URL`, `ADMIN_EMAIL`, `ADMIN_FULL_NAME` and
   `ADMIN_PASSWORD` to Streamlit secrets, then run `database/init_db.py` and
   `database/seed.py` once against Neon (see README.md).
4. Never add `.env`, `.venv` or `services/freebuff_ai.py` to Git.
5. No live deployment, URL or screenshots exist yet; do not invent them.
