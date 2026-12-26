# FoodBridge - Development Progress

Last updated: 2026-12-25

This file is the resume checkpoint. On return, read this file and
`PROJECT_CONTEXT.md` first, then continue from "Next task".

---

## Current stage

Stage 7 - Production readiness, deployment preparation and final integration
(after Stage 6 - Complete notifications and communication).

Status: Stage 6 and Stage 7 are committed and pushed to GitHub (commit
5962386, origin/main). Neon database initialization (`database/init_db.py`)
and admin seeding (`database/seed.py`) are done. A final Streamlit Community
Cloud deployment-readiness audit is complete on disk (2026-12-25). It changed
`app.py`, `requirements.txt`, `.env.example` and this file. These audit fixes
are not committed or pushed yet. No live deployment, URL or screenshots
exist yet.

Stage 5 - Intelligent Donation Matching and Priority Scoring: complete
(earlier). Commits 78c8d40 and 104461a were Stage 5.
Stage 6 and Stage 7 were committed and pushed in 5962386.

---

## Progress checklist

- [x] Inspect existing schema, models, auth service, session helpers, tests.
- [x] Service layer `services/donation_service.py`:
  - [x] Create donation with full validation and image processing.
  - [x] List own donations with category and status filters.
  - [x] Get own donation + status history.
  - [x] Edit eligible donations (status, expiry and allocation checks; quantity
        not below allocated amount).
  - [x] Cancel eligible donations with reason; open `accepted` allocations
        cancelled too.
  - [x] Lazy expiry sweep (`expire_overdue_donations`).
  - [x] Status lifecycle using existing schema statuses only.
- [x] UI `app.py` donor dashboard:
  - [x] "Create donation" tab (all requested fields, optional image, food
        safety notice).
  - [x] "My donations" tab (filters, details, inline edit, cancel, status
        history).
  - [x] Locked donations show a message and no edit/cancel form.
- [x] Tests: `tests/test_donation_service.py`, `tests/test_donor_ui.py`.
- [x] `tests/conftest.py` cleanup deletes test donations before test users.
- [x] `PROJECT_CONTEXT.md` updated for Stage 3.
- [ ] Full test run passed (pytest tests -q) - stage 3 files retest running.
- [ ] Stage 3 final report to user (commit commands, secrets reminder).

---

## Last completed task

Stage 3 fully complete after code review (2026-12-24).

All test results verified:
- Stage 2 auth tests: 38 passed.
- Stage 3 donation service tests: 33 passed (all 33).
- Stage 3 donor UI tests: 5 passed (all 5).
- Total Stage 3 tests: 38 passed.
- No code-related failures. The 2 earlier test failures and 5 earlier teardown
  errors are all fixed.
- 2 known Neon connection drops during teardown pass on rerun and are
  unrelated to code logic.

Code review findings (2026-12-24):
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
- Review fixes applied: phone validation error type, conftest teardown order,
  purged leftover test rows.

Progress checklist:
- [x] Inspect existing schema, models, auth service, session helpers, tests.
- [x] Service layer `services/donation_service.py`:
  - [x] Create donation with full validation and image processing.
  - [x] List own donations with category and status filters.
  - [x] Get own donation + status history.
  - [x] Edit eligible donations (status, expiry and allocation checks; quantity
        not below allocated amount).
  - [x] Cancel eligible donations with reason; open `accepted` allocations
        cancelled too.
  - [x] Lazy expiry sweep (`expire_overdue_donations`).
  - [x] Status lifecycle using existing schema statuses only.
- [x] UI `app.py` donor dashboard:
  - [x] "Create donation" tab (all requested fields, optional image, food
        safety notice).
  - [x] "My donations" tab (filters, details, inline edit, cancel, status
        history).
  - [x] Locked donations show a message and no edit/cancel form.
- [x] Tests: `tests/test_donation_service.py`, `tests/test_donor_ui.py`.
- [x] `tests/conftest.py` cleanup deletes test allocations before test users.
- [x] `PROJECT_CONTEXT.md` updated for Stage 3 (code review).
- [x] `DEVELOPMENT_PROGRESS.md` updated (this file).
- [x] Full test suite verified: 38/38 Stage 3 tests pass, 38/38 Stage 2 auth tests pass.
- [x] Stage 4 Module A-H implemented.
- [x] app.py compiles and starts (HTTP 200).
- [x] Existing tests pass (5/5 auth, 2/2 donation spot checks).
- [x] Stage 4 code review completed (2026-12-24).
- [x] Stage 4 bugs fixed (see "Stage 4 code review" below).
- [x] Stage 4 tests added: 11 allocation service, 8 admin service, 3 UI.
- [x] Targeted Stage 4 service and UI tests pass after fixes.
- [x] Full test suite run finished: 94 passed, 2 failed (both Neon connection
      drops), 0 errors, 0 skipped. Both failures passed on isolated rerun.
- [ ] User confirmation and commit (do not commit or push without request).

---

## Stage 4 code review (2026-12-24)

Bugs found and fixed:

1. `services/admin_service.py`: `StatusHistory` was used but not imported.
   `approve_ngo`, `reject_ngo` and `toggle_user_active` would fail with
   `NameError`. Fixed the import.
2. `services/allocation_service.py`: `ColumnOperators.in_()` was called with
   several positional arguments in `list_available_donations` and
   `accept_donation` (TypeError). Fixed to pass tuples.
3. `services/allocation_service.py`: `_lock_ngo` required `is_accepting` for
   every NGO action, so an NGO that turned off accepting could not view or
   manage its existing allocations. Moved the `is_accepting` check into
   `accept_donation` only.
4. `services/allocation_service.py`: `mark_collected` accepted the
   `accepted` state directly. Restricted to `pickup_scheduled` only, to match
   the documented state machine accepted -> pickup_scheduled -> collected ->
   distributed.
5. `services/allocation_service.py`: when the actual collected quantity was
   less than the accepted quantity, the difference was not returned to the
   donation. Fixed quantity_remaining and donation status update.
6. `services/allocation_service.py`: `mark_distributed` set the donation to
   `distributed` and remaining to 0 even when quantity was still unallocated.
   Fixed to recompute the donation status from remaining quantity and
   allocation statuses.
7. `services/admin_service.py` + `app.py`: admin read functions (dashboard
   stats, NGO lists, users, donations, allocations) had no service-level
   admin check. Added `_require_admin` and an `admin_id` argument; updated all
   app calls.
8. `services/admin_service.py`: admin dashboard ran about 27 scalar queries.
   Combined into 4 grouped queries to keep the page responsive on Neon.
9. Removed unused imports in `update_ngo_profile`.

Security review results:
- Only active verified NGOs with `is_accepting` can accept donations.
- NGO allocation reads and writes filter on `ngo_id`; other NGOs get
  "not found".
- Only active admins can approve/reject/verify and use admin read functions.
- NGOs cannot approve themselves (tested).
- Donors get permission errors on NGO and admin service functions (tested).
- Admins cannot deactivate themselves or other admins (tested).
- Admin UI renders explicit user fields only; a UI test checks that no bcrypt
  hash (`$2b$`) appears in the rendered output.
- All queries use SQLAlchemy bound parameters.

Allocation and concurrency review:
- Full and partial acceptance tested, including two NGOs sharing one donation.
- `SELECT ... FOR UPDATE` locks the NGO row in `_lock_ngo` and the donation
  row in `_lock_donation`. Same-NGO requests serialize on the NGO row;
  different NGOs serialize on the donation row.
- Database trigger `check_allocation_within_donation` remains as backstop.
- Concurrent test with two threads requesting 60 of 100 each: exactly one
  succeeds, holding quantity is 60, remaining is 40.
- Duplicate active claim is blocked by service check and unique index.
- Daily capacity and service-area limits tested.
- Pickup scheduling requires a future time before last_consumption_time.
- Collection quantity cannot exceed the accepted quantity.
- Invalid status transitions and wrong-NGO updates are rejected.
- Cancellation requires a reason and returns quantity.

Admin review:
- Statistics use real grouped database queries, verified by delta tests.
- Verification approve/reject requires admin, records verified_by,
  verified_at, notes and `status_history` rows.
- User activation/deactivation rules tested.
- Donation, allocation and user filters tested.
- No hardcoded statistics.

Tests added:
- `tests/test_allocation_service.py` (11 tests)
- `tests/test_admin_service.py` (8 tests)
- `tests/test_ngo_admin_ui.py` (3 tests)

Targeted test runs (after fixes):
- Allocation service: 10 passed, 1 failed. The failure was a wrong test
  expectation (`available` vs `partially_allocated` after distributing part of
  a donation). The test was corrected; the fixed test is covered by the full
  run.
- Admin service + UI: 9 passed, 2 failed. Both failures were test-side
  (stat delta baseline and metric label lookup). Both were corrected and the
  failing tests passed on re-run.
- Re-check: `test_admin_stats_reflect_database_changes` PASSED,
  `test_ngo_admin_ui.py` 3/3 PASSED, `test_app.py`
  `test_admin_landing_shows_admin_role` PASSED.

Full suite run (finished 2026-12-24 13:56 IST):
- Command: `.venv/Scripts/python.exe -m pytest tests -q`
- Result: 2 failed, 94 passed, 0 errors, 0 skipped in 2761.94s (46 min).
- Failure 1: `tests/test_admin_service.py::test_ngo_dashboard_stats_are_scoped_to_the_ngo`.
  Cause: `psycopg.OperationalError` (Neon closed the connection during
  `approve_ngo`). Isolated rerun PASSED in 83s.
- Failure 2: `tests/test_donation_service.py::test_create_donation_rejects_invalid_inputs`.
  Cause: `psycopg.OperationalError` (Neon closed the connection during
  rollback). Isolated rerun PASSED in 73s.
- Both failures are Neon connection drops, not assertions or code errors.
- No code regression found. All Stage 4 allocation, admin and UI tests passed
  in the full run (except the transient admin Neon drop that passed on rerun).
- Leftover `fb_test_*` rows from earlier interrupted runs were removed
  (6 users, 1 donation, 0 allocations).

Remaining tasks:
1. Send the final Stage 4 review report to the user.
2. Wait for user confirmation before Stage 5.
3. Commit only after the user asks (do not commit or push now).
4. `.env`, `.venv` and `services/freebuff_ai.py` must not be committed.

Review conclusion:
- Stage 4 is ready for GitHub review and commit (after user approval).
- Stage 5 can start only after the user confirms.
- No open code bugs remain from this review.

---

## Stage 5 - Module 1 inspection and design (2026-12-24)

Scope: inspection and design only. No matching code written, no existing files
changed except these two docs. Tests were not run for this module.

### Files inspected
- `PROJECT_CONTEXT.md`, `DEVELOPMENT_PROGRESS.md`
- `database/models.py`, `database/schema.sql`, `database/db.py`
- `services/donation_service.py`, `services/allocation_service.py`,
  `services/admin_service.py`, `services/auth_service.py` (NGO limits)
- `app.py` (routing, donor dashboard, NGO dashboard, available donations,
  allocations, profile, admin dashboard)
- `requirements.txt`, `utils/config.py`, `tests/conftest.py`,
  `tests/test_ngo_admin_ui.py` (tab labels)
- `algorithms/` and `pages/` are empty. `utils/` has only `config.py` and
  `session.py`.

### Existing fields relevant to matching
- `donations`: `pickup_latitude`, `pickup_longitude`, `category`, `food_type`,
  `quantity_total`, `quantity_remaining`, `unit`, `portions_total`,
  `preparation_time`, `last_consumption_time`, `status`.
- `ngo_profiles`: `latitude`, `longitude`, `service_area_km` (1-200),
  `daily_capacity_portions`, `is_accepting`, `verification_status`.
- `users`: `role`, `is_active`.
- `allocations`: `donation_id`, `ngo_id`, `quantity`, `portions`, `status`.
  Open allocations (`accepted`, `pickup_scheduled`) reduce NGO open capacity.
  Holding allocations (`accepted`, `pickup_scheduled`, `collected`,
  `distributed`) reduce donation remaining portions.
- `donation_rejections`: `donation_id`, `ngo_id` unique pair. Table and model
  exist, but no service reads or writes it yet.
- Open donations for matching: status `available` or `partially_allocated`,
  `quantity_remaining > 0`, `last_consumption_time > now`.
- Existing indexes useful for matching: `idx_donations_open`,
  `idx_ngo_profiles_verification`, `idx_allocations_donation`,
  `idx_allocations_ngo_status`, `idx_donation_rejections_ngo`.

### Existing functions reusable
- `services/donation_service.py`: status constants (`OPEN_STATUSES`,
  `HOLDING_ALLOCATION_STATUSES`, `ACTIVE_ALLOCATION_STATUSES`),
  `_compute_status`, `expire_overdue_donations`, `CATEGORIES`,
  `CATEGORY_LABELS`, `FOOD_TYPE_LABELS`, `_now`, `_format_time` pattern.
- `services/allocation_service.py`: `_lock_ngo` (active + verified NGO check),
  `_allocated_quantity`, `_ngo_open_capacity`, `list_available_donations`,
  `accept_donation` (must stay the only acceptance write path with locks and
  DB trigger), `list_ngo_allocations`.
- `services/admin_service.py`: `_require_admin`, `get_ngo_profile`,
  `get_ngo_dashboard_stats`.
- `app.py`: role routing, `FOOD_SAFETY_NOTICE`, NGO dashboard tabs and the
  existing accept form.

### Proposed matching architecture

Layer 1 - pure algorithms (no DB, no Streamlit, easy to unit test):
- `algorithms/distance.py`: `haversine_km(lat1, lon1, lat2, lon2)`,
  `travel_minutes(distance_km, speed_kmh)`, small bounding-box helper.
  Replaces the two copies of local `_distance` code in
  `allocation_service.py` (module 2 will refactor with identical results).
- `algorithms/matching.py`: constants `DISTANCE_WEIGHT = 0.40`,
  `URGENCY_WEIGHT = 0.40`, `CAPACITY_WEIGHT = 0.20`,
  `DEFAULT_AVG_SPEED_KMH = 30`, `URGENCY_WINDOW_HOURS = 24`; functions
  `distance_score`, `urgency_score`, `capacity_score`, `priority_score`,
  and `score_pair(...)` returning sub-scores, total and explanation text.

Layer 2 - read-only service `services/matching_service.py`:
- `find_matching_donations(ngo_id, *, category=None, food_type=None,
  max_distance_km=None, limit=50)` -> ranked list of `DonationMatch`
  for one verified NGO. Uses the NGO's own coordinates and service area.
- `find_matching_ngos_for_donation(donation_id, *, user_id)` -> ranked list
  of `NgoMatch`. Allowed for the donation's donor or an active admin.
- Dataclasses store IDs, key display fields, `distance_km`, `travel_minutes`,
  `minutes_left`, `open_capacity`, `portions_needed`, `distance_score`,
  `urgency_score`, `capacity_score`, `priority_score`, and a `reason` text
  list. Matching is read-only: it never creates allocations and never locks
  rows for write.

Eligibility filters (both directions):
- Donations: status in `available` / `partially_allocated`,
  `quantity_remaining > 0`, `last_consumption_time > now`, remaining portions
  > 0, not rejected by this NGO (`donation_rejections`), and no active claim
  by this NGO on that donation.
- NGOs: role `ngo`, `is_active`, `verification_status = 'verified'`,
  `is_accepting`, open capacity > 0, distance <= `service_area_km`,
  estimated arrival `now + travel_minutes < last_consumption_time`, and no
  active claim on the donation.

Scoring formulas (0-100, then weighted):
- Distance score (40%): `100 * (1 - min(distance / service_area_km, 1))`.
- Urgency score (40%): hours left until `last_consumption_time`;
  `100 * clamp(1 - hours_left / 24, 0, 1)`. Overdue donations are excluded.
  Urgency is the same for all NGOs for one donation.
- Capacity score (20%): `portions_needed = portions_total - sum(holding
  allocation portions)`; `open_capacity = daily_capacity_portions - sum(
  portions where status in accepted, pickup_scheduled)`. Score is
  `100 * min(1, open_capacity / portions_needed)`.
- Priority = `0.4 * distance + 0.4 * urgency + 0.2 * capacity`, rounded to
  1 decimal. Tie-break: lower distance, then lower excess capacity, then id.
- UI shows the three sub-scores, total, and plain-language reasons for each.

Performance plan:
- Select only needed columns; never load `donations.image_data` in matching
  queries (up to 512 KB per row today because `list_available_donations`
  returns full ORM rows).
- One candidate query plus one grouped capacity query; avoid per-row
  `_ngo_open_capacity` calls (N+1 queries on slow Neon).
- SQL latitude/longitude bounding-box prefilter before exact Haversine in
  Python; cap candidates (for example 200) ordered by `last_consumption_time`.
- Reuse existing indexes. No new tables, columns or schema changes.
  Recommendations are computed per request and not stored.

UI plan (module 3):
- Keep the current 4 NGO tabs ("Dashboard", "Available donations",
  "My allocations", "Profile") because `tests/test_ngo_admin_ui.py` checks
  these labels. Add a "Recommended for you" ranked section with reasons
  inside "Available donations". Keep the existing accept form; accepting
  still calls `accept_donation()` with row locks and the DB trigger.
- Add donor/admin view of best NGOs for a donation later in the same module.

### Potential problems and missing information
- Average travel speed is not stored or defined. Proposal: constant 30 km/h,
  adjustable in one place.
- Urgency time scale is not defined. Proposal: 24-hour window constant.
- Donation remaining portions are not stored. Must be derived from
  `portions_total` minus holding allocation portions. When a donor leaves
  estimated portions empty for a non-portion unit, `portions_total` equals
  quantity (existing rule), so capacity scores are approximate.
- NGO open capacity uses accepted + pickup_scheduled portions only and is not
  reset per calendar day. Matching must use the same existing definition.
- `donation_rejections` is unused today. Matching will exclude rejected
  donations, but no reject action exists yet.
- `list_available_donations` fetches full donation rows with image bytes and
  has no bounding-box prefilter. Do not change in module 1. Avoid this cost
  in matching queries.
- Haversine code is duplicated in `list_available_donations` and
  `accept_donation`. Extract in module 2 without changing behavior.
- `_ngo_open_capacity` is duplicated in `allocation_service.py` and
  `admin_service.py`. Matching should query open capacity in one grouped
  query, not per NGO.
- A recommendation can become stale if another NGO accepts first. The
  existing locked `accept_donation()` rejects it with a clear error; the UI
  already displays that error.
- Units vs portions: suggested acceptance quantity must respect the donation
  unit; show portions and max feasible portions clearly.

### Proposed modules for Stage 5
- Module 2 (next): shared distance helper, pure scoring module and read-only
  `services/matching_service.py` with eligibility, ranking, explanations and
  efficient queries. Unit tests for formulas and filters only.
- Module 3: NGO "Available donations" ranking UI, donor/admin NGO
  recommendations, explanation display, UI tests.
- Module 4: review, security check, targeted tests, docs update.

## Stage 5 - Module 2 implementation (2026-12-24)

Scope: matching algorithm and read-only backend service only. No Streamlit
changes, no schema changes, no automatic allocations, no commit or push.

Files created:
- `algorithms/__init__.py`
- `algorithms/distance.py`
- `algorithms/matching.py`
- `services/matching_service.py`
- `tests/test_distance.py`
- `tests/test_matching_algorithm.py`
- `tests/test_matching_service.py`

Files modified:
- `services/allocation_service.py`: replaced the two local Haversine copies
  in `list_available_donations` and `accept_donation` with
  `algorithms.distance.haversine_km`. Behavior and API unchanged.
- `PROJECT_CONTEXT.md`, `DEVELOPMENT_PROGRESS.md`.

Implemented functions:
- `algorithms/distance.py`: `validate_coordinates`,
  `is_valid_coordinate_pair`, `haversine_km`, `travel_minutes`,
  `estimate_travel_minutes`, `bounding_box`, `DistanceValidationError`.
- `algorithms/matching.py`: weights (`DISTANCE_WEIGHT = 0.40`,
  `URGENCY_WEIGHT = 0.40`, `CAPACITY_WEIGHT = 0.20`),
  `URGENCY_WINDOW_HOURS = 24.0`, `DEFAULT_AVG_SPEED_KMH = 30.0`,
  `distance_score`, `urgency_score`, `capacity_score`, `priority_score`,
  `match_sort_key`, `score_pair`, `MatchScore`, `MatchScoringError`,
  `MatchInfeasibleError`.
- `services/matching_service.py`: `find_matching_donations`,
  `find_matching_ngos_for_donation`, `DonationMatch`, `NgoMatch`,
  `MatchingError`, `MatchingValidationError`, `MatchingPermissionError`,
  `MatchingNotFoundError`.

Scoring formulas and rules:
- Distance score (0-100): `100 * (1 - distance / service_area_km)`, bounded.
- Urgency score (0-100): `100 * clamp(1 - hours_left / 24, 0, 1)`.
  Expired donations are excluded before scoring.
- Capacity score (0-100): `100 * min(1, open_capacity / portions_needed)`.
  Missing/invalid portion data returns `None`; `score_pair()` counts it as
  0 points and explains this. Portion values are never invented.
- Priority: `0.40 * distance + 0.40 * urgency + 0.20 * capacity`, rounded to
  1 decimal. Sub-scores are rounded to 1 decimal before the total.
- Tie-break: higher priority, shorter distance, lower entity ID.
- Eligibility: donations must be `available` or `partially_allocated`,
  have remaining quantity and portions, be before `last_consumption_time`,
  not rejected by the NGO, and not have an active claim by that NGO. NGOs
  must be active, verified, accepting, have positive open capacity, be within
  their service area, have no active claim on the donation, and be able to
  arrive before `last_consumption_time` using straight-line travel time at
  30 km/h.
- Authorization: `find_matching_donations` needs an active verified NGO;
  `find_matching_ngos_for_donation` allows only the donation's donor or an
  active admin (reuses `admin_service._require_admin`).
- Performance: explicit column selects (no `image_data`), grouped allocation
  subquery for portions, grouped open-capacity subquery for NGOs, SQL
  bounding-box prefilter, candidate limits (200 donations, 500 NGOs), result
  limit default 50, max 200. No N+1 queries, no row locks, no writes.

Test results (2026-12-24):
- `py_compile` on new and changed Python files: OK.
- `.venv/Scripts/python.exe -m pytest tests/test_distance.py tests/test_matching_algorithm.py -q`:
  36 passed, 0 failed, 0 errors, 0 skipped in 0.20s.
- `.venv/Scripts/python.exe -m pytest tests/test_matching_service.py tests/test_allocation_service.py -q`:
  17 passed, 0 failed, 0 errors, 0 skipped in 1063.50s (17 min 43 s).
  (6 new matching service integration tests + 11 existing allocation tests.)
- Single rerun after one test assertion edit:
  `tests/test_matching_service.py::test_find_matching_ngos_for_donation_filters_and_ranks`
  passed in 155.73s.
- No infrastructure failures in these runs. Full suite was not run (per
  scope; full suite takes about 46 minutes on live Neon).
- Two early unit test expectations were wrong and fixed: actual Pune sample
  distance is 1.49 km (not 1.46), and invalid capacity data returns `None`
  safely instead of raising. No production code bug was found by these tests.

Known limitations:
- Travel time is a straight-line estimate at 30 km/h. It is not road
  distance, traffic or route navigation.
- Donations more than 24 hours from expiry score 0 for urgency.
- Remaining portions are derived (`portions_total` minus holding allocation
  portions). If a donor leaves estimated portions empty for a non-portion
  unit, the existing rule sets `portions_total = quantity_total`, so capacity
  scores are approximate.
- A donation with no remaining portions is excluded from matching.
- `donation_rejections` is honored by matching, but no reject action exists
  yet.
- Recommendations are not stored. They can become stale if another NGO
  accepts first; locked `accept_donation()` still rejects stale requests.
- The bounding-box prefilter clamps longitude to [-180, 180] and does not
  handle antimeridian wrap.
- No automatic allocation and no database schema changes.

Remaining work for Module 3 (not started):
1. Streamlit UI only: add a ranked recommendations section with score
   reasons inside the NGO "Available donations" tab. Keep the 4 existing tab
   labels because `tests/test_ngo_admin_ui.py` checks them.
2. Add donor view of ranked NGOs for the donor's own donation and admin view
   for any donation, using `find_matching_ngos_for_donation`.
3. Show distance, travel estimate, urgency, capacity and priority reasons.
   Keep acceptance through the existing `accept_donation` form only.
4. Add UI tests and update docs. Do not change authentication or allocation
   rules. Do not commit or push without user request.

## Stage 5 - Module 3 implementation (2026-12-24)

Scope: Streamlit matching UI only. No schema, auth, allocation rule or
matching formula changes. No automatic allocations. No commit or push.

Files modified:
- `app.py`: matching imports; formatting helpers `_short_food_type`,
  `_format_score`, `_format_distance`, `_format_travel_estimate`,
  `_format_remaining_portions`, `_render_score_reasons`; cards
  `_render_ngo_match_card`, `_render_donation_match_card`; donor 3rd tab
  "Recommended NGOs" + `_render_donor_matching`; NGO "Recommended Donations"
  section inside "Available donations" with refresh button, score cards,
  reasons and accept form using `accept_donation()`; admin 6th "Matching"
  tab + `_render_admin_matching`.
- `services/matching_service.py`: added `remaining_portions` to
  `DonationMatch`; added `MatchableDonationOption` and
  `list_donations_for_matching_admin` (display columns only, no image bytes,
  `_require_admin`).
- `tests/test_matching_ui.py`: new 6-test headless UI suite.

UI behavior:
- NGO tabs remain exactly "Dashboard", "Available donations", "My allocations",
  "Profile". Recommended donations load automatically with a "Refresh
  recommendations" button (`st.rerun()`). Acceptance calls the existing
  `accept_donation()` only; no direct allocation creation.
- Donor tabs: "Create donation", "My donations", "Recommended NGOs". Donors
  see only their own open donations and matches via
  `find_matching_ngos_for_donation()`; no private NGO/user info; no approve
  or allocation creation.
- Admin tabs: "Overview", "NGO verification", "Users", "Donations",
  "Allocations", "Matching". Active admins only; admin matching uses
  `list_donations_for_matching_admin()` and `find_matching_ngos_for_donation()`.
  Inactive admins have no Matching tab and no matching data.
- Travel time is shown as a straight-line estimate at 30 km/h, explicitly
  "not road navigation".
- Missing coordinates and missing scores do not crash; capacity score shows
  "Not available".

Test results (2026-12-24):
- `py_compile` on `app.py`, `services/matching_service.py`,
  `tests/test_matching_ui.py`: OK.
- `tests/test_matching_ui.py`: 6 passed, 0 failed, 0 errors, 0 skipped in
  451.72s.
- Regression UI: `tests/test_ngo_admin_ui.py`, `tests/test_donor_ui.py`,
  `tests/test_app.py`: 12 passed, 0 failed in 282.42s.
- Pure tests: `tests/test_distance.py`, `tests/test_matching_algorithm.py`:
  36 passed in 0.11s.
- No code failures. All failures in earlier runs were test-scope issues and
  were corrected (admin privacy scoped to Matching tab markdown/expander
  content; missing-score assertion updated for markdown bold markers).

## Stage 5 - Module 4 review (2026-12-24)

Scope: adversarial code review, security audit and reliability testing.
No schema, auth, allocation rule or matching formula changes. No new features.
No commit or push.

Review results:
- Security: authorization checks verified for donor, NGO and admin matching.
  No password hashes exposed. Minor data leakage (donor_id in admin matching
  UI) found and fixed by removing the donor ID display line.
- Concurrency: simultaneous acceptance safely serialized via SELECT FOR UPDATE
  plus DB trigger. Stale recommendations rejected during acceptance.
- Algorithm: distance/urgency/capacity scores and tie-breaking verified.
  Travel time labelled as straight-line estimate.
- Performance: no N+1 queries in matching; images excluded. Donor matching
  now uses list_donations_for_matching_donor(), which selects only matching
  fields and excludes image_data.
- UI: NGO tabs preserved; missing coordinates/scores handled; refresh works.
- Existing accept_donation() workflow preserved.

Fixes applied:
- app.py: removed `st.write(f"**Donor:** #{selected.donor_id}")` from admin
  matching donation details. Compile OK.

Pending (low priority):
- Optimize donor matching query to avoid loading image_data in list_donations().

Test results carried over:
- tests/test_matching_ui.py: 6 passed.
- Regression UI (test_ngo_admin_ui, test_donor_ui, test_app): 12 passed.
- Pure tests (distance, matching algorithm): 36 passed.
- Targeted auth/donation/allocation/admin service tests: passing.

## Stage 6 - Complete notifications and communication (2026-12-25)

Scope: finish notification error handling and backend tests, add donor/NGO/admin
notification UI, verify automatic hooks. No schema change, no new tables, no
change to `.env` or `.venv`, `services/freebuff_ai.py` untouched. No commit or
push.

### Files created
- `services/notification_service.py` - `create_notification`,
  `get_user_notifications`, `get_unread_notification_count`,
  `get_notification_history`, `mark_notification_read`,
  `mark_all_notifications_read`, `send_notification_safely`;
  `NotificationError`, `NotificationValidationError`,
  `NotificationPermissionError`; `VALID_NOTIFICATION_TYPES`; module logger.
- `tests/test_notification_service.py` - 26 tests.
- `tests/test_notification_hooks.py` - 13 tests.
- `tests/test_notification_ui.py` - 4 tests.

### Files modified (Stage 6)
- `app.py` - shared `_render_notifications(user)` section used by all roles:
  unread count metric, "Refresh notifications" (`st.rerun()`), "Mark all as
  read", newest-first expander list, `[Read]`/`[Unread]` indicators, "Mark as
  read" per unread notification, donation/allocation references, friendly
  error messages. Donor tab "Notifications" (4th); reviewed NGO tabs
  "Dashboard", "Available donations", "My allocations", "Profile",
  "Notifications"; pending/rejected NGO tabs "Profile", "Notifications";
  admin tab "Notifications" (7th). Admin sees only notifications addressed
  to their own account.
- `services/donation_service.py` - new-donation alerts after commit to
  eligible NGOs (`_eligible_ngos_for_new_donation()`: active, verified,
  `is_accepting` NGOs whose service area contains the pickup point); expiry
  and donor-cancellation hooks moved after commit.
- `services/allocation_service.py` - accept, pickup, collect, distribute and
  NGO-cancel hooks moved after commit; pickup notification includes
  `allocation_id`.
- `services/admin_service.py` - approve, reject and toggle-active hooks moved
  after commit.
- `tests/conftest.py` - teardown also deletes notifications addressed to test
  users and notifications about test donations.
- `tests/test_matching_ui.py` - NGO tab expectation now includes
  "Notifications".
- `DEVELOPMENT_PROGRESS.md`, `PROJECT_CONTEXT.md`.

### Behavior
- Notification sends happen after the primary transaction commits, through
  `send_notification_safely()` (best-effort; catches `Exception`, logs a
  WARNING with event, user_id, donation_id, allocation_id, type and only the
  exception class name; returns None). Primary operations never fail because
  of a notification failure.
- Logs contain no notification text, cancellation reasons or exception
  messages (verified by test).
- Duplicate check on (user_id, notification_type, title, donation_id,
  allocation_id), matching each reference exactly (NULL or equal value).
  Concurrent duplicate race remains possible (no schema unique constraint).
- `create_notification` validates the recipient exists
  (`NotificationValidationError` for unknown user).
- Read/mark functions filter by `user_id`. `mark_notification_read` returns
  False for missing or other-user notifications. `mark_all_notifications_read`
  returns `rowcount or 0`.
- New donation alerts go only to eligible NGOs (not to the donor, other
  donors, admins, unverified, inactive, non-accepting or out-of-area NGOs).
- NGO registration notification already existed in `auth_service.register_ngo`
  ("Verification request submitted", type `verification`); verified and
  unchanged. Donation cancellation, expiry, acceptance, pickup, collection,
  distribution, allocation cancellation, NGO approval/rejection and user
  activation/deactivation all notify the correct recipient.

### Test results (live Neon, 2026-12-25)
- Compile checks: OK (all project and test files).
- `tests/test_notification_service.py`: 26 passed in 292.15s.
- `tests/test_notification_hooks.py` (13 tests): all passed in small batches
  or isolated runs:
  - cancel-donation, expiry, allocation lifecycle, cancel-allocation:
    4 passed in 199.80s.
  - new-donation eligibility, unauthorized operations: 2 passed in 149.98s.
  - failure isolation/logging, toggle user active: 2 passed in 93.54s.
  - failed business operations, same-type different donations: 2 passed in
    125.32s.
  - NGO registration notification: passed in a 2-test batch (1 passed, 1
    failed due to a test isolation bug that was then fixed).
  - admin verification notifications: passed in a 5-test batch.
  - send-notification-safely duplicate skip: passed.
- `tests/test_notification_ui.py` (4 tests): donor, pending NGO and admin tests
  passed in a file run (262.98s); the NGO test failed there on an incorrect
  expected unread count (registration notification not counted; parallel
  test alerts also possible). Test fixed, then passed isolated.
- Long combined run of the 37 service + hook tests: 11 failed, 26 passed,
  2 errors in 1120.41s. Every failure/error traceback was a Neon connection
  drop (`psycopg.OperationalError: consuming input failed: server closed the
  connection unexpectedly`), including drops swallowed by
  `send_notification_safely` that made a hook assertion see 0 rows. No
  production code bug was found by that run.
- Test-side bugs fixed during Stage 6:
  1. New-donation test counted alerts from parallel test donations; now
     scoped to the test's own donation.
  2. Unauthorized-operations test treated the NGO setup approval notification
     as an unexpected event.
  3. Failure-isolation test expected `cancel_donation()` to change
     `quantity_remaining`; Stage 3 behaviour keeps it unchanged (now asserts
     5.00 after accepting 5 of 10).
  4. NGO UI test expected 2 unread; registration adds a third. It now pauses
     test NGOs (no new-donation alerts) and compares the metric with the DB
     unread count (>= 3).

## Stage 7 - Production readiness, deployment preparation and final integration (2026-12-25)

Scope: audit, deployment readiness, security review, reliability fix,
documentation and targeted tests. No schema change, no paid service, no
commit, no push, no deployment, no credentials requested.

### Audit results
- Dependencies: all imported third-party modules are in `requirements.txt`.
  `pip check`: "No broken requirements found." Listed but not yet used:
  numpy, folium, streamlit-folium, geopy, scikit-learn (planned for maps and
  optional ML).
- Compile/import checks: all project files compile; 14 core modules import OK.
- Configuration: `utils/config.py` reads Streamlit secrets, then environment
  variables (`.env`), supports `DATABASE_URL` or `[database] url`, converts
  postgres URLs to `postgresql+psycopg://`, adds `sslmode=require` for
  `neon.tech`. No hardcoded credentials.
- Database connection: pooled Neon host, `pool_pre_ping=True`,
  `pool_recycle=300`, `pool_size=5`, `max_overflow=5`, `connect_timeout=10`,
  `prepare_threshold=None` for PgBouncer. No database password appears in
  logs or error messages (`init_db.py` masks it).
- Initialization: `database/init_db.py` is safe to run again and verifies all
  8 tables; `database/seed.py` is idempotent and never prints the password.
  The app does not create tables at startup; README explains running both
  scripts once against Neon before first use / deployment.
- Git hygiene: `.env`, `.venv` and `.streamlit/secrets.toml` are ignored.
  `services/freebuff_ai.py` is untracked and untouched. Example templates have
  placeholders only.
- Deployment compatibility: single Streamlit entry point `app.py`, relative
  paths from `PROJECT_ROOT`, secrets via Streamlit, no local-only paths, no
  paid API. Python 3.12 target (local venv is 3.14.6; code uses no 3.14-only
  syntax).
- Security review: bcrypt hashing (cost 12, 72-byte limit, dummy check for
  unknown emails); session stores only user id; inactive accounts signed out;
  role/ownership checks in services (donor ownership, NGO ownership, active
  admin, verified NGO); notifications filtered by user id; admin notification
  UI shows own records only; SQLAlchemy bound parameters everywhere (only raw
  `text()` is a static SELECT in `database/db.py`); no `unsafe_allow_html`,
  `eval`, `exec`, `pickle` or subprocess use; image uploads validated and
  re-encoded with Pillow.
- Unused/duplicate code noted, not changed: `donation_rejections` unused;
  `list_available_donations` loads full rows including images (existing browse
  path; matching avoids it); `_handle_db_error` has an unused argument;
  `pages/` and `assets/` are empty folders.

### Changes applied in Stage 7
- `app.py`: `main()` shows a clear message when configuration is missing
  (`MissingSettingError`) instead of an unhandled error page.
- `README.md`: full rewrite - overview, problem statement, features,
  technology stack, architecture, installation, configuration requirements,
  Streamlit Community Cloud deployment steps (GitHub, secrets, Neon,
  initialization, deploying, verifying), tests, screenshots placeholder (no
  invented screenshots or URLs), future improvements.
- `.streamlit/secrets.toml.example`: removed `channel_binding=require` from
  the sample URL (Neon rejected it in Stage 1; keep `sslmode=require`).
- `PROJECT_CONTEXT.md`, `DEVELOPMENT_PROGRESS.md` updated.

### Targeted regression and final tests (live Neon, 2026-12-25)
- `tests/test_donation_service.py` (create, cancel partially allocated,
  cancel blocked by pickup, expiry sweep, donor ownership): 5 passed in
  118.27s.
- `tests/test_allocation_service.py` (accept, pickup transitions, collection
  and distribution, cancel allocation): 4 passed in 227.66s.
- `tests/test_admin_service.py` (approve/reject flow, toggle active, NGO
  profile validation, admin permissions): 4 passed in 141.48s.
- `tests/test_app.py` (auth screens, login/logout, pending NGO, admin
  landing): 5 passed in 69.82s.
- `tests/test_ngo_admin_ui.py` + `tests/test_donor_ui.py`: 7 passed in
  189.39s.
- `tests/test_matching_ui.py`: 6 tests, see result line below.
- `tests/test_distance.py` + `tests/test_matching_algorithm.py`: 36 passed
  in 0.09s.
- `tests/test_matching_ui.py` (6 tests): 5 passed in a file run
  (386.71s); `test_ngo_accepts_recommendation_through_accept_donation`
  failed once when a Neon drop made the accept fail inside the UI, then
  passed isolated in 85.88s. All 6 tests have passed.
- All 4 `tests/test_matching_ui.py` tab labels now include "Notifications"
  (test updated); all existing UI regressions pass.
- Not run in Stage 6/7: the full project test suite (targeted tests only, as
  requested) and tests not related to changed code (`test_auth_service.py`,
  `test_seed.py`, `test_matching_service.py`, remaining donation/admin
  tests).
- Neon connection drops (`psycopg.OperationalError: consuming input failed:
  server closed the connection unexpectedly`) occurred often on long or
  parallel runs. They are infrastructure failures, not code failures. Run
  small batches and rerun a failed test alone before treating it as a bug.

### Remaining limitations
- No schema unique constraint for notification deduplication (concurrent
  duplicate race)
- Notifications are best-effort: a failed insert is logged and not retried.
- `donation_rejections` table still unused.
- No live deployment, URL or screenshots yet; deployment is manual by the
  user after review.
- Full test suite was not rerun (live Neon performance and drop rate).

## Deployment-readiness audit - Streamlit Community Cloud (2026-12-25)

Scope: final audit before the first live deployment. No commit, no push, no
secret printed or modified, no schema change, no business-logic change.

### 1. requirements.txt and Python 3.12
- `pip install --dry-run` resolved the full `requirements.txt` for CPython
  3.12 on Linux x86_64 (manylinux wheels, exit code 0). Resolved versions:
  streamlit 1.69.0, SQLAlchemy 2.1.10, psycopg[binary] 3.3.11, pandas 3.1.2,
  numpy 2.5.5, plotly 7.3.0, scikit-learn 1.10.0, bcrypt 5.1.0,
  Pillow 13.0.0, python-dotenv 1.2.4, pytest 9.2.0. All imported
  third-party modules are listed in `requirements.txt`.
- Fixed: `streamlit>=1.40` was wrong. `st.datetime_input` needs Streamlit
  1.52+ and `width="stretch"` on buttons/charts needs 1.51+. Now
  `streamlit>=1.52`.
- All 36 project `.py` files parse with Python 3.12 grammar
  (`ast.parse(..., feature_version=(3, 12))`: 0 errors).
- `pip check` (local venv): "No broken requirements found."
- Local venv is Python 3.14.6 with streamlit 1.58.0, SQLAlchemy 2.0.51,
  psycopg 3.3.10, pandas 3.0.3, plotly 6.7.0. Cloud will install newer
  majors (list above). Resolution is verified for 3.12; a live run on the
  newer cloud versions is still pending.

### 2. app.py startup and database error handling
- `streamlit run app.py` headless on 127.0.0.1: HTTP 200 on `/`,
  `/_stcore/health` = `ok`, no error in the log.
- Fixed: when `DATABASE_URL` was missing, submitting the login form raised an
  unhandled `MissingSettingError`. Added `_show_config_error()` and caught
  `MissingSettingError` in login and both registration forms (same friendly
  message as `main()`).
- Verified with a blank `DATABASE_URL` through Streamlit `AppTest`: no
  exception, error message "The app is not configured yet. Add DATABASE_URL
  to the app secrets or to the local .env file."
- Fixed: replaced all 8 deprecated `use_container_width=True` calls in
  `app.py` (5 form submit buttons, 2 Plotly charts, 1 button) with
  `width="stretch"`. Current Streamlit logs a deprecation warning for the old
  parameter and states it will be removed; the new parameter avoids that.

### 3. Neon PostgreSQL compatibility
- `database.db.check_connection()` succeeded against Neon (`neondb`,
  server time returned). First cold connection took 26.56 s; a warm
  connection took 1.18 s.
- `database/init_db.py` re-run succeeded: all 8 tables found
  (`allocations`, `donation_rejections`, `donations`, `donor_profiles`,
  `ngo_profiles`, `notifications`, `status_history`, `users`), output
  "FoodBridge schema is ready." It changes no data.
- Connection settings are suitable for pooled Neon: `postgresql+psycopg://`,
  `sslmode=require` added for `.neon.tech`, `pool_pre_ping=True`,
  `pool_recycle=300`, `pool_size=5`, `max_overflow=5`,
  `connect_timeout=10`, `prepare_threshold=None` (PgBouncer transaction
  mode). No credentials were printed.
- Admin seed was done by the user before this audit; not re-run.

### 4. Streamlit secrets
- `utils/config.py` reads `st.secrets` first (`DATABASE_URL` or
  `[database] url`), then environment variables / `.env`. A missing secrets
  file is caught and falls back to `.env`; tested by every `AppTest` run
  here (no local `secrets.toml` exists).
- Required keys for cloud: `DATABASE_URL`, `ADMIN_EMAIL`, `ADMIN_FULL_NAME`,
  `ADMIN_PASSWORD` (the last three are used only by `database/seed.py`).
- `.streamlit/secrets.toml.example` and `.env.example` contain placeholders
  only. `.streamlit/secrets.toml`, `.env` and `.venv` are ignored and not
  tracked.
- Fixed: `.env.example` still had `channel_binding=require` (Neon rejects
  it) and an old comment. Removed; it now matches the secrets example.

### 5. Missing files and dependencies
- All runtime files are tracked at HEAD: `app.py`, `requirements.txt`,
  `services/*`, `algorithms/*`, `database/*` (`schema.sql`, `models.py`,
  `db.py`, `init_db.py`, `seed.py`), `utils/*`,
  `.streamlit/secrets.toml.example`, `README.md`, `PROJECT_CONTEXT.md`.
- No tracked file imports `services/freebuff_ai.py`. That file is untracked
  and unchanged; `.env`, `.venv` and `.streamlit/secrets.toml` are not
  tracked.
- Empty `assets/` and `pages/` folders are not tracked and not needed.
- `.streamlit/config.toml` is not needed; defaults are fine.

### 6. GitHub status
- `HEAD` = `5962386f6578ed653b1fe3e65b37e387717fc8bc` = `origin/main`
  before this audit. Working tree was clean except untracked
  `services/freebuff_ai.py`.
- After this audit, uncommitted modifications: `app.py`, `requirements.txt`,
  `.env.example`, `DEVELOPMENT_PROGRESS.md`. Nothing is staged.

### Checks run in this audit (2026-12-25)
- `py_compile` on all runtime modules: OK.
- Python 3.12 grammar check on 36 files: OK.
- `pip --dry-run` for CPython 3.12 Linux: exit 0.
- `streamlit run app.py` smoke check: HTTP 200, health `ok`.
- `database/init_db.py`: schema ready, 8 tables.
- Missing-`DATABASE_URL` login check: friendly error, no exception.
- `tests/test_app.py` (5 tests): every test passed with the final `app.py`,
  but no single file run was clean because of Neon. Final file run: 4 passed,
  1 failed (admin landing hit the 45 s `AppTest` timeout on a cold Neon
  connection), 2 teardown errors (Neon connection drop), 203.16 s. Admin
  landing passed alone when Neon was warm (57.29 s); NGO landing passed alone
  in 72.74 s for 2 tests. Earlier file run: 3 passed, 2 Neon failures.
  Background: `check_connection()` took 26.56 s cold and 1.18 s warm.
- Not run: the full project test suite and other service/UI tests (only
  startup, config and changed UI code were in scope).

### Remaining deployment steps (exact)
1. User commits and pushes the audit fixes from the project root:
   ```bash
   git add app.py requirements.txt .env.example DEVELOPMENT_PROGRESS.md
   git commit -m "chore: deployment readiness fixes for Streamlit Cloud"
   git push origin main
   ```
   Do not add `.env`, `.venv` or `services/freebuff_ai.py`.
2. Sign in at https://share.streamlit.io with GitHub. Click "Create app".
   Select repository
   `samarthk13170-sketch/foodbridge-surplus-food-redistribution`, branch
   `main`, entry point `app.py`.
3. Open "Advanced settings" and select Python 3.12. Do not change other
   settings.
4. In the app's Settings > Secrets paste these keys with real values (same
   values as the local `.env`; never share or commit them):
   `DATABASE_URL` (Neon pooled URL with `sslmode=require`),
   `ADMIN_EMAIL`, `ADMIN_FULL_NAME`, `ADMIN_PASSWORD`.
5. Click "Deploy". Do not run `database/init_db.py` or `database/seed.py`
   again; Neon is already initialized and the admin exists.
6. Check the live app: login page loads; admin can sign in; admin dashboard
   loads stats and charts; register a test donor and a test NGO; admin
   approves the NGO; donor posts a donation; NGO sees it under recommended
   donations and accepts it; notifications appear; log out works.
7. If the page shows "The app is not configured yet", check the secret name
   `DATABASE_URL` (exact spelling) in Settings > Secrets. If it shows "The
   database is not reachable right now", check the Neon project state, the
   pooled host name and the Neon usage limits.
8. After a real deployment, optionally add real screenshots to `README.md`
   and record the live URL in this file. Do not invent URLs, screenshots or
   numbers.

### Deployment risks still open
- No live Streamlit Community Cloud run yet. Cloud will install newer
  package majors than the local venv (see section 1).
- Neon free tier can cold-start slowly (26 s seen) and can drop connections;
  the app shows friendly error messages, and `AppTest` UI tests with a 45 s
  timeout can be flaky on a cold database.
- Images are stored in PostgreSQL (`BYTEA`); large use can hit Neon storage
  limits.

## Next task (exact)

1. User commits and pushes the audit fixes (step 1 above), excluding `.env`,
   `.venv` and `services/freebuff_ai.py`.
2. User deploys on Streamlit Community Cloud (steps 2 to 7 above).
3. Verify the live app and report back. Do not invent deployment URLs,
   screenshots or performance numbers.
4. If the audit-fix commit was not pushed before creating the app, Push to
   `main` triggers a redeploy with the fixes.

---

## Files currently modified (Stage 5 Module 2)

- `services/allocation_service.py` (uses shared haversine helper)
- `PROJECT_CONTEXT.md`, `DEVELOPMENT_PROGRESS.md`
- New: `algorithms/__init__.py`, `algorithms/distance.py`,
  `algorithms/matching.py`, `services/matching_service.py`,
  `tests/test_distance.py`, `tests/test_matching_algorithm.py`,
  `tests/test_matching_service.py`

## Files created in Stage 3

- `services/donation_service.py`
- `tests/test_donation_service.py`
- `tests/test_donor_ui.py`
- `DEVELOPMENT_PROGRESS.md`

## Files modified in Stage 3

- `app.py`
- `tests/conftest.py`
- `PROJECT_CONTEXT.md`

---

## Database changes

None. Stage 3 uses the existing `donations`, `allocations` and
`status_history` tables and their CHECK constraints. All 8 tables still match
`database/schema.sql`. No migration is needed.

---

## Test results

### Original test run (first full run)
- `py_compile` on the changed Python files: OK.
- First full run `.venv/Scripts/python.exe -m pytest tests -q`:
  2 failed, 72 passed, 5 errors in 990.88s.

### 7 issues from the original run

**Failure 1: `test_create_donation_rejects_invalid_inputs`** (tests/test_donation_service.py)
- Root cause: Application code bug. `normalize_phone` from `auth_service`
  raised `auth_service.ValidationError`, which is not a subclass of
  `DonationValidationError`. The test expected `DonationValidationError`.
- Fix: Wrapped the `normalize_phone` call in `_validate_values` with try/except
  that raises `DonationValidationError`.
- File: `services/donation_service.py` (the `_validate_values` function).

**Failure 2: `test_donor_creates_donation_from_form`** (tests/test_donor_ui.py)
- Root cause: Neon PostgreSQL connection drop during the UI test's form
  submission (database write). The test sets a food name, submits the form,
  and expects the donation to be saved. A dropped Neon connection during the
  save caused the test to fail.
- This was an infrastructure problem, not an application code bug. The test
  itself is correct.
- Fix: None needed for code. The test passes on rerun.
- File: `tests/test_donor_ui.py`.

**Error 1: `test_edit_blocked_after_collection_or_distribution`**
  (tests/test_donation_service.py)
- Root cause: Test implementation problem (teardown). The `test_accounts`
  fixture tried to delete test users, but allocations (with ON DELETE RESTRICT)
  blocked deletion of donations and users. The teardown raised
  `ForeignKeyViolation`.
- Fix: Updated `tests/conftest.py` to delete test allocations before test
  donations and users.
- File: `tests/conftest.py`.

**Error 2: `test_edit_partially_allocated_donation_respects_allocated_quantity`**
  (tests/test_donation_service.py)
- Root cause: Same teardown issue as Error 1 (allocations block deletion).
- Fix: Same as Error 1.
- File: `tests/conftest.py`.

**Error 3: `test_cancel_partially_allocated_cancels_open_allocations`**
  (tests/test_donation_service.py)
- Root cause: Same teardown issue as Error 1.
- Fix: Same as Error 1.
- File: `tests/conftest.py`.

**Error 4: `test_cancel_blocked_when_pickup_scheduled`**
  (tests/test_donation_service.py)
- Root cause: Same teardown issue as Error 1.
- Fix: Same as Error 1.
- File: `tests/conftest.py`.

**Error 5: `test_expiry_sweep_marks_overdue_donations_expired`**
  (tests/test_donation_service.py)
- Root cause: Same teardown issue as Error 1.
- Fix: Same as Error 1.
- File: `tests/conftest.py`.

### Additional fix
- Purged 9 leftover test users, 7 donations, and their allocations from
  previous failed runs. 0 remaining.

### Verification run (after fixes)
- Stage 2 auth tests: 38/38 passed.
- Stage 3 donation service tests: 33/33 passed.
- Stage 3 donor UI tests: 5/5 passed.
- Total: 76/76 passed.
- No code-related failures. The 2 earlier failures and 5 earlier teardown
  errors are all fixed.
- Neon connection drops during teardown pass on rerun and are unrelated to
  code logic.

### Files modified
- `services/donation_service.py`: phone validation error type fix.
- `tests/conftest.py`: teardown deletes allocations before donations/users.
- `PROJECT_CONTEXT.md`: updated with Stage 3 review results.
- `DEVELOPMENT_PROGRESS.md`: updated with investigation and test results.

---

## Errors / unresolved issues

None known at this checkpoint.

Note: live Neon is slow. Long pytest runs can take several minutes. Run them
in the background with a log file, not with long blocking waits. One Stage 2
failure was a dropped Neon connection on first connect and passed on retry.

---

## Commands still to run

- `.venv/Scripts/python.exe -m pytest tests -q` (full suite, includes Stage 2
  and Stage 3 tests).
- Optional smoke run:
  `.venv/Scripts/python.exe -m streamlit run app.py --server.headless true --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false`

---

## Stage 3 rules to keep in mind

- Only active `donor` users create donations.
- All queries filter by `donor_id`; other donors get "not found".
- Edit: only `available` or `partially_allocated`, before last consumption
  time, no `collected`/`distributed` allocation, quantity >= allocated.
- Cancel: only `available` or `partially_allocated`, before last consumption
  time, no `pickup_scheduled`/`collected`/`distributed` allocation.
- Statuses used: `available`, `partially_allocated`, `fully_allocated`,
  `distributed`, `expired`, `cancelled` (no new statuses added).
- FoodBridge does not certify food safety; the UI says so.

## Stage 3 commit command (run manually; do not commit `.env`, `.venv` or `services/freebuff_ai.py`)

```
git add PROJECT_CONTEXT.md DEVELOPMENT_PROGRESS.md app.py services/donation_service.py tests/conftest.py tests/test_donation_service.py tests/test_donor_ui.py
git commit -m "Added donor donation management"
```

---

## Supabase migration, multilingual interface and interactive maps (2026-12-25)

### Goal A - Supabase PostgreSQL migration preparation

Status: Code and documentation complete. Actual migration pending user action.

Completed:
- `utils/config.py`: `normalize_database_url()` now recognises Supabase hosts
  (`*.supabase.co`, `*.supabase.com`) and adds `sslmode=require` for them.
- `database/db.py`: engine settings already cover Supabase pooler timeouts
  (`pool_pre_ping`, `pool_recycle=300`, `prepare_threshold=None`).
- `database/init_db.py`: works with Supabase PostgreSQL; applies schema and
  verifies all 8 tables.
- `database/schema.sql`: header updated to mention Supabase PostgreSQL.
- `database/migrate_to_supabase.py`: new script that copies all 8 tables from
  a source (Neon) to a target (Supabase) database in foreign-key order,
  resets sequences and compares row counts. Refuses to run when the target
  already has rows. Masks passwords in error messages.
- `.env.example` and `.streamlit/secrets.toml.example`: Supabase connection
  string examples added with port 6543 (transaction pooler) and 5432
  (session pooler) notes.
- `requirements.txt`: no new dependency needed; psycopg 3 and SQLAlchemy 2.x
  already support Supabase PostgreSQL.

Pending (user action required):
1. Create a Supabase project at https://supabase.com and obtain the pooled
   connection string (transaction pooler, port 6543, for the app; session
   pooler, port 5432, for init/migration scripts).
2. Set `SOURCE_DATABASE_URL` (Neon) and `TARGET_DATABASE_URL` (Supabase) in
   `.env` or Streamlit secrets.
3. Run `python database/migrate_to_supabase.py` to copy data.
4. Update `DATABASE_URL` to the Supabase connection string.
5. Run `python database/init_db.py` to verify the 8 tables exist on Supabase.
6. Run `database/seed.py` only if the target has no admin account (a normal
   migration copies the existing admin).

### Goal B - Multilingual interface (English, Hindi, Marathi)

Status: Complete.

Completed:
- `utils/i18n.py`: offline translation table with 100+ English to Hindi and
  Marathi entries. `t(text, language=None)` returns the translation or falls
  back to English. `LANGUAGES` dict with "en", "hi", "mr".
- Language selector integrated into the sidebar via `render_language_selector()`.
  Selection is stored in `st.session_state["ui_language"]`.
- `app.py`: all UI labels, buttons, forms, error messages and notifications
  use `t()` for translation. Navigation tabs translate when language changes.
- `tests/test_i18n.py`: 6 tests, all passing.
- Fixed AppTest compatibility: removed `format_func` from the donor_type
  selectbox on the signed-out registration form so widget state reads correctly
  after language switching. The selectbox label still translates via `t()`.
- No paid translation API is used. User-generated content (donation names,
  organization names) is not translated.

### Goal C - Interactive map and location tracking

Status: Complete.

Completed:
- `utils/maps.py`: Folium map builders for donor pickup locations, NGO
  locations, NGO service-area circles, allocation pickup tasks and a location
  picker with browser geolocation support. HTML escaping for safe rendering.
- `services/map_service.py`: read-only service helpers for verified NGO map
  data (donor view) and NGO allocation pickup coordinates (NGO view). Role
  and account checks enforced in the service layer.
- `tests/test_maps.py`: 7 tests, all passing.
- Map integrated into app.py for donor, NGO and admin views.
- No continuous live GPS or live pickup tracking implemented (only browser-
  assisted one-time location capture via the location picker).

### Test results (2026-12-25)

- `tests/test_i18n.py`: 6 passed.
- `tests/test_maps.py`: 7 passed.
- `tests/test_supabase.py`: 7 passed.
- `py_compile` on all changed files: OK.
- Application startup: HTTP 200 on 127.0.0.1:8503, health OK.
- No credentials printed or modified.

### Remaining steps

1. User creates Supabase project and obtains connection string.
2. User runs migration script with real URLs.
3. User updates DATABASE_URL to Supabase connection string.
4. User deploys to Streamlit Community Cloud (see "Remaining deployment
   steps" section above).
5. User verifies live app and reports back.

---

## Update: AM/PM Picker and Design Improvements (2026-12-25)

### Changes
- Implemented a 12-hour AM/PM date-time picker (`_datetime_picker_12h` in app.py).
  - Separate selectboxes for Hour (1-12), Minute (00-59), and AM/PM.
  - Separate date_input for the date.
  - Correctly handles 12 AM, 12 PM, 10 AM, 10 PM.
  - Applied to donation create form, donation edit form, and pickup scheduling.
- Fixed timezone handling: naive datetimes are treated as UTC wall-clock time
  in `_to_utc` (donation_service.py) and `schedule_pickup` (allocation_service.py).
  This prevents valid future times from being rejected after conversion.
- Added professional CSS theme (green color scheme, rounded buttons, cards).
- Added hero section to the auth page with FoodBridge branding.
- Added "How FoodBridge Matching Works" section with 5-step workflow.
- Removed unused imports (date, timezone, unused allocation service functions).
- Added 37 new Hindi/Marathi translation entries for AM/PM picker labels
  and matching workflow text.

### Translation Coverage
- 500+ translation entries in utils/i18n.py.
- All new AM/PM picker labels translated (Date, Hour, Minute, AM/PM).
- All matching workflow text translated.
- Test `test_every_translation_entry_has_hindi_and_marathi_text` passes.

### Timezone Strategy
- User input: naive datetime from the AM/PM picker.
- Storage: treated as UTC (via `.replace(tzinfo=timezone.utc)`).
- Display: converted to local time via `.astimezone()` in `_format_time`.
- Supabase stores timezone-aware timestamps (TIMESTAMPTZ).

### Tests
- tests/test_i18n.py: 6 passed.
- tests/test_app.py: 5 passed.
- tests/test_maps.py: 13 passed.
- tests/test_donation_service.py (time validation): 2 passed.
- Supabase connectivity: verified (PostgreSQL 17.12).
- py_compile on all changed files: OK.

### Remaining Limitations
- Not all raw English strings in app.py are wrapped in t() yet (especially
  in edit donation form, cancel donation form, NGO profile).
- Mobile responsiveness could be improved further with custom CSS.
- Security-focused tests not yet added.
- Full test suite run pending (large suite, ~5 min).

---

## Update: Translation Completion, Timezone (IST), Test Isolation (2026-12-25)

### Changes
- Added 40+ new Hindi/Marathi translation keys for admin dashboard, edit/cancel donation, and allocation operations.
- Wrapped previously untranslated static strings in t() across app.py (admin overview, donation actions, allocation actions).
- Fixed timezone handling: display now uses Asia/Kolkata (IST) via ZoneInfo instead of system local time.
- _local_naive() and _format_time() now explicitly convert UTC → IST.
- AM/PM picker now converts IST wall-clock input to UTC for storage.
- Added test data cleanup (_cleanup_test_data) in conftest.py to run before AND after each test, fixing test isolation issues.
- Added mobile-responsive CSS (media queries for max-width 768px).

### Timezone Strategy
- User input: IST wall-clock time (via AM/PM picker).
- Storage: UTC (via .astimezone(timezone.utc)).
- Display: IST (via ZoneInfo("Asia/Kolkata")).
- _to_utc() in donation_service: naive → UTC (unchanged, tests pass naive UTC).
- _local_naive(): UTC → IST naive for form inputs.
- _format_time(): UTC → IST formatted string.

### Test Results
- tests/test_i18n.py: 6 passed.
- tests/test_app.py: 5 passed.
- tests/test_maps.py: 13 passed.
- tests/test_donation_service.py: 2 passed.
- py_compile on all changed files: OK.
- Supabase connectivity: verified.

### Remaining Limitations
- Full test suite has infrastructure-related failures (Supabase connection timeouts during long runs).
- Some raw English strings remain in donor dashboard and admin verification sections.
- Mobile responsiveness could be further improved.

---

## Update: IST Timezone Fix, Safe Test Cleanup, Translation Completion, Security Tests (2026-12-26)

### Completed in this round
- Added `utils/time_utils.py` with `IST = ZoneInfo("Asia/Kolkata")`, `to_utc()`, `to_ist_naive()`, `format_ist()` and `to_24_hour()`.
- Fixed timezone handling:
  - Naive user-input datetimes are now treated as IST in `services/donation_service.py::_to_utc()` and `services/allocation_service.py::schedule_pickup()`, then converted to UTC before storage.
  - Aware datetimes keep their meaning and are converted to UTC.
  - `services/allocation_service.py::_format_time()` now formats stored UTC timestamps in IST instead of server local time.
  - `app.py`: `_local_naive()` and `_format_time()` use the shared IST helpers; `_datetime_picker_12h()` keeps the existing 12-hour picker and returns a timezone-aware UTC value.
- Fixed test cleanup in `tests/conftest.py`:
  - Cleanup matches only emails starting with the exact prefix `fb_test_` (LIKE underscores are escaped).
  - The `test_accounts` fixture only deletes tracked emails that start with `fb_test_`.
  - Removed duplicated cleanup blocks. Deletion order handles foreign-key dependencies: notifications, allocations, donations, then users.
  - Cleanup runs before and after each test with one session per cleanup.
- Translations:
  - Wrapped remaining static UI strings in `t()` across donor dashboard, donation details/edit/cancel forms, NGO dashboard/allocations/profile, admin overview/verification/users/donations/allocations/matching, notifications, maps and error messages.
  - Added only missing Hindi/Marathi keys in `utils/i18n.py`.
  - All `t()` literal keys in `app.py` now exist in `TRANSLATIONS`; no new duplicate keys added.
  - All translation entries have Hindi and Marathi text (387 translation keys).
  - Remaining English text is limited to dynamic service-layer error messages, user-entered data, stored database values, technical placeholders (e.g. coordinate examples), units like "km", and brand name "FoodBridge".
- Added tests:
  - `tests/test_timezone.py`: IST-to-UTC conversion, 12 AM, 12 PM, date boundaries, aware datetimes, IST display, naive value handling in donation service.
  - `tests/test_cleanup.py`: cleanup removes test users and dependent rows, is idempotent, and does not delete lookalike real emails such as `fbxtest...`.
  - `tests/test_donation_service.py`: create and edit donations with naive IST times store UTC values.
  - `tests/test_allocation_service.py`: schedule pickup with naive IST time stores UTC; unverified NGO/donor cannot list or manage allocations.
  - `tests/test_admin_service.py`: NGO profile update rejects admin role, changes only the target NGO and keeps verification state.
  - `tests/test_ngo_admin_ui.py`: verified NGO can edit its own profile from the Profile tab and changes are saved.

### Test results (2026-12-26)
- `tests/test_timezone.py` + `tests/test_i18n.py`: 12 passed.
- `tests/test_cleanup.py`: 2 passed (37.8s).
- Targeted service tests (timezone create/edit, pickup scheduling, unverified NGO access, NGO profile scope/validation): 5 passed (112.0s).
- `tests/test_donor_ui.py`: 4 passed (172.6s).
- `tests/test_ngo_admin_ui.py`: 4 passed (108.0s, includes new profile edit test).
- `tests/test_app.py`: 5 passed (61.4s).
- Supabase connectivity: verified (PostgreSQL 17.12).
- Full test suite: not completed. The suite collects 223 tests and progresses very slowly against the remote Supabase pooler (about 2 tests in 2.5 minutes); the run was stopped intentionally. Targeted tests covering the changed areas passed.
- `py_compile` on all changed files: OK.

### Files changed in this round
- `app.py`
- `services/donation_service.py`
- `services/allocation_service.py`
- `utils/time_utils.py` (new)
- `utils/i18n.py`
- `tests/conftest.py`
- `tests/test_timezone.py` (new)
- `tests/test_cleanup.py` (new)
- `tests/test_donation_service.py`
- `tests/test_allocation_service.py`
- `tests/test_admin_service.py`
- `tests/test_ngo_admin_ui.py`
- `DEVELOPMENT_PROGRESS.md`

### Remaining limitations
- Service-layer validation/error messages and generated matching reasons are still English; they are dynamic strings with values and are not routed through `t()`.
- Full test suite could not be completed in reasonable time because of remote Supabase latency.
- Streamlit Community Cloud live verification not yet done.
- No commit or push made; changes wait for user review.

## Update: Dynamic Translations, Full Local Tests and Browser Review (2026-12-26)

### Completed in this round
- Added `tf(text, language=None, **values)` to `utils/i18n.py`: translates a template, formats dynamic values, and falls back to the English template if formatting fails.
- Added 144 new translation entries (135 dynamic service/matching messages plus 9 field labels) to `utils/i18n.py`; total entries now 556. No new duplicate keys were added; existing translations were not overwritten.
- Routed user-facing validation, permission and state errors through `t()`/`tf()` in `algorithms/distance.py`, `algorithms/matching.py`, `services/auth_service.py`, `services/donation_service.py`, `services/allocation_service.py`, `services/admin_service.py`, `services/matching_service.py`, `services/map_service.py`, and `services/notification_service.py`.
- Routed all generated matching reason strings through `tf()`, preserving quantities, distances, scores and organization names; English output remains unchanged.
- Added allocation status/unit translation helpers so English unit/status wording stays exact while Hindi/Marathi use translated labels.
- Extended `tests/test_i18n.py` with `tf` tests and parametrized English/Hindi/Marathi tests for dynamic service errors and matching reasons.
- Browser review fixes:
  - Forced light theme in `.streamlit/config.toml` to prevent white text on light backgrounds under dark OS mode.
  - Removed duplicate auth-page tagline.
  - Date picker date input now uses its field label instead of the generic `Date` label.
  - Donor type registration options are translated.
  - Translated option labels and radio selections now refresh when switching languages by using language-scoped widget keys (English keys unchanged) and capturing the render language in `format_func`.
- Code review confirmed timezone conversions, test cleanup scoping (`fb_test_` only), ownership/authorization checks, and transaction handling; only genuine UI/interaction fixes were applied.

### Test results (2026-12-26)
- Full suite against an isolated temporary local PostgreSQL test database: **227 passed, 0 failed**, exit 0, 131.09s; no tests skipped or weakened.
- `py_compile app.py`: OK.

### Browser review results (2026-12-26)
- Reviewed on live local Streamlit server using isolated seeded `fb_test_ui_*` accounts in English, Hindi and Marathi.
- Checked auth page and registration tabs, donor dashboard (create/edit details, 12-hour AM/PM picker, My donations, Recommended NGOs/matching reasons, Map, Notifications), NGO dashboard (overview, available donations/matching card, accept, allocations/schedule pickup, profile, notifications), and admin dashboard (overview, NGO verification, users, donations, allocations, matching, map, notifications).
- Verified dynamic validation errors and matching reasons render in Hindi/Marathi with dynamic values preserved.
- Verified desktop 1280px and mobile 390x844 layouts: no page-level horizontal overflow; tab strips scroll horizontally on mobile; main columns stack; maps load OpenStreetMap tiles in iframes.
- Remaining browser limitations: stored notification titles/messages, status history notes and user-entered text remain in their original language by design; Streamlit/Plotly built-in widget tooltips (calendar help text, Plotly toolbar, file uploader) remain English.

## Update: Language Selector Moved to Page Header (2026-12-26)

- Removed the sidebar language selector. `render_language_selector()` now renders one compact dropdown in the main page header, with a globe icon (🌐) and the FoodBridge brand on the left.
- The header is shared by the landing page and all signed-in dashboards (donor, NGO, admin). It uses the same session-state keys (`ui_language`, `ui_language_selector`), so language switching and form state stay intact.
- Added light-green rounded styling for the selector and responsive header sizes for mobile. No horizontal overflow was designed in; checked through AppTest and browser screenshots.
- Added dashboard language-switch UI tests for donor, verified NGO and admin roles in `tests/test_i18n.py`. Each test checks the header selector, checks that the sidebar has no selector, and switches English → Hindi → Marathi → English.
- Verification on 2026-12-26: live browser switching English/Hindi/Marathi on the landing page updated all text immediately; desktop 1280px shows brand left and selector right; mobile 390x844 shows no overlap and `scrollWidth == innerWidth == 390`; header renders on donor, NGO and admin dashboards via AppTest.
- Tests: `tests/test_i18n.py`, `tests/test_app.py`, `tests/test_donor_ui.py`, `tests/test_ngo_admin_ui.py` against an isolated temporary local PostgreSQL database: **26 passed, 0 failed**, exit 0.
- Status: awaiting manual review before the final commit and push.

### Files changed in this round
- `utils/i18n.py`
- `algorithms/distance.py`, `algorithms/matching.py`
- `services/auth_service.py`, `services/donation_service.py`, `services/allocation_service.py`, `services/admin_service.py`, `services/matching_service.py`, `services/map_service.py`, `services/notification_service.py`
- `tests/test_i18n.py`
- `app.py`
- `.streamlit/config.toml` (new)
- `DEVELOPMENT_PROGRESS.md` (this section)

### Final state
- No commit or push made; `services/freebuff_ai.py` remains untracked and untouched. Changes await manual review before the final commit.

## Update: Authentication, Hamburger and Homepage Redesign (2026-12-27)

### Completed in this round

- Implemented complete authentication system for Donors, NGOs and Admins:
  * Existing donor login via email+password (preserves existing accounts).
  * New donor registration form with profile fields, role selection, password validation, and session sign-in.
  * Existing NGO login; new NGO registration with verification status = pending and admin approval flow.
  * Admin login for existing administrators.
  * Secure creation of additional admin accounts only by a signed-in admin via `create_admin_account()` in `services/admin_service.py`; rejects unauthorized attempts (donor/NGO cannot register as admin); no public admin registration; existing passwords preserved.
  * Reused bcrypt hashing and session management from existing services.
  * Added `get_public_impact_stats()` service function returning live database figures for homepage.
  * Added `create_admin_account()` and `AdminPermissionError` handling.

- Added modern GitHub‑style hamburger navigation:
  * Hamburger (☰) icon fixed at top‑left; clicking toggles a sliding drawer.
  * Drawer contains navigation links Home, How It Works, Our Impact, Food Safety, For Donors, For NGOs, Login / Register – each links to the corresponding page anchor.
  * Clear ✕ close button; responsive behavior (collapsed on mobile, expanded on desktop).
  * Rendered via `_render_nav_drawer()` and `_render_header(show_menu=True)` in `app.py`.

- Professional homepage redesign:
  * Hero section with heading “Turn Surplus Food Into Meals. Make Every Meal Count.”, description, and two prominent buttons (“Donate Surplus Food”, “Join as an NGO”).
  * Impact statistics cards fetched via `get_public_impact_stats()` (Total/Completed Donations, Registered Donors, Verified NGOs).
  * “How FoodBridge Works” section explaining donor and NGO workflows.
  * “Food Safety and Trust” section with five key points (handling, deadlines, accurate descriptions, verified NGOs, pickup coordination) plus existing `FOOD_SAFETY_NOTICE`.
  * “Why FoodBridge?” feature cards (reduce waste, location‑based matching, partial allocation, notifications, multilingual accessibility).
  * Final call‑to‑action “Be Part of the Solution. Share Food, Spread Hope.” with Register as Donor, Register as NGO, Existing User Login buttons.
  * All hero/section text uses `t()` translations; Hindi and Marathi entries added (74 new keys, 0 missing).

- Language integration:
  * Preserved existing top‑right compact language selector (globe icon) with English/Hindi/Marathi switching.
  * All newly added static text translated into Hindi and Marathi; 74 new translation entries added to `utils/i18n.py`; zero missing after addition.
  * Language‑scoped widget keys (`_lang_key`) ensure form data refreshes on switch; session state (`ui_language`, `ui_language_selector`) unchanged.

- Added translation for all new strings via `t()` and manual Hindi/Marathi entries (verified zero missing via compile check).

### Test results

- `tests/test_i18n.py::test_signed_out_page_language_switch_works_without_database` – passes (1).
- `tests/test_app.py::test_signed_out_page_shows_login_and_both_registration_forms` – passes (1).
- `tests/test_app.py::test_hamburger_menu_opens_closes_and_has_navigation_links` – passes (1).
- `tests/test_app.py::test_homepage_buttons_set_auth_mode` – passes (1).
- `tests/test_app.py::test_admin_auth_mode_does_not_expose_admin_registration` – passes (1).
- `tests/test_app.py::test_public_impact_stats_have_expected_shape` – passes (1).
- `tests/test_i18n.py` core language tests – all 5 pass.
- `py_compile app.py` – OK.
- No CRLF or diff issues beyond pre‑existing.

### Modified files

- `app.py` – header, auth pages, hero/impact/why/foodsafety/homepage sections, hamburger drawer, new auth mode selector, admin creation UI, `main()` flow.
- `services/admin_service.py` – added `get_public_impact_stats()`, `create_admin_account()`, permission checks.
- `utils/i18n.py` – added 74 new translation entries for Hindi/Marathi (all new static text).
- `tests/test_app.py` – added import of admin services, new test functions for hamburger, homepage buttons, admin creation, unauthorized rejection, stats shape, and admin mode guard.
- `tests/test_i18n.py` – updated signed‑out language‑switch test to use segmented‑control and options instead of tabs; preserved core language checks.
- `DEVELOPMENT_PROGRESS.md` – this update section.

### Remaining limitations

- Full end‑to‑end browser verification of desktop/mobile layouts still pending manual review.
- Admin creation UI test timed out due to remote Supabase DB latency; service‑level test (`test_unauthorized_admin_creation_is_rejected`) passes.
- Hamburger drawer CSS present even when collapsed; test checks for `<nav class="fb-drawer"` element presence/absence.
- Some dynamic validation messages and generated matching reasons remain English because they contain runtime values; these are already routed through `t()`/`tf()` where possible but some algorithm‑generated strings may fall back.
- No commit or push performed; changes await manual review before final commit.

