# FoodBridge - Development Progress

Last updated: 2026-12-24

This file is the resume checkpoint. On return, read this file and
`PROJECT_CONTEXT.md` first, then continue from "Next task".

---

## Current stage

Stage 4 - NGO and Admin Dashboards (code review complete).

Status: Stage 4 Modules A-H implemented. Code review completed, fixes
applied, full test suite run finished. Ready for user review.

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

## Next task (exact)

1. Resume the Stage 4 code review from the remaining tasks above.
2. Do not start Stage 5 until the user confirms.
3. Do not commit or push.

---

## Files currently being modified

- `PROJECT_CONTEXT.md` (Stage 3 section updated with code review results)
- `DEVELOPMENT_PROGRESS.md` (this file, updated with code review results)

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
