# FoodBridge - Surplus Food Redistribution Platform

FoodBridge is a cloud-hosted web app that connects food donors (restaurants,
hotels, event organizers and others) with verified NGOs. Donors list surplus
food with quantity, storage, handling and time limits. NGOs get ranked nearby
recommendations, accept part or all of a donation, and update pickup,
collection and distribution status. Administrators verify NGOs, manage users
and monitor donations and allocations.

FoodBridge helps coordinate food donations. It does **not** certify that food
is safe. The donor is responsible for safe storage and handling. NGOs should
check the food before distribution.

## Problem statement

Large amounts of safe surplus food are thrown away every day while NGOs need
more food for their communities. Coordination is hard: donors do not know which
NGOs are nearby and able to collect, and NGOs do not know what food is
available before it expires. FoodBridge gives both sides one place to list,
match, accept and track surplus food, and gives administrators the tools to
verify NGOs and watch the process.

## Features

- **Accounts and roles:** donor, NGO and admin sign-up and login with secure
  password hashing. NGO accounts start as `pending` and need admin verification.
- **Donor dashboard:**
  - Create a donation with food category, type, quantity and unit, estimated
    meal portions, preparation and last-consumption time, pickup address and
    coordinates, storage/handling instructions and an optional compressed
    image.
  - List own donations with category and status filters.
  - Edit or cancel eligible donations. Cancellation needs a reason.
  - View status history for each donation.
  - View ranked recommended NGOs for an open donation.
  - View own notifications, with unread count, mark one or all as read, and
    refresh.
- **NGO dashboard (verified NGOs):**
  - Activity summary and capacity.
  - Browse available donations with filters.
  - Ranked "Recommended Donations" by priority score (40% distance, 40%
    urgency, 20% capacity) with plain-language reasons. Travel time is shown as
    a straight-line estimate at 30 km/h, not road navigation.
  - Accept full or partial quantities, with row locks and a database trigger
    that prevent over-allocation.
  - Schedule pickup, mark collected (with actual quantity), mark distributed,
    and cancel an allocation with a reason.
  - View own notifications, with unread count, mark one or all as read, and
    refresh.
- **Admin dashboard:**
  - Live statistics and charts from the database.
  - Approve or reject NGO verification with notes.
  - View users and activate or deactivate non-admin accounts.
  - View all donations and allocations.
  - Matching view for any open donation.
  - View own admin notifications only.
- **Automatic notifications:** best-effort in-app notifications for NGO
  registration, new donations near eligible NGOs, donation cancellation and
  expiry, allocation acceptance, pickup scheduling, collection, distribution,
  allocation cancellation, NGO approval or rejection, and user
  activation/deactivation. A failed notification is logged and never blocks the
  main action.
- **Database:** Neon PostgreSQL with 8 tables, constraints, indexes, triggers
  and status history.

## Technology stack

| Layer | Tool |
|---|---|
| Web app | Streamlit |
| Language | Python |
| Database | Neon PostgreSQL (PostgreSQL 17), SQLAlchemy 2.x, psycopg 3 |
| Charts | Plotly, pandas |
| Location | Custom Haversine helper (`algorithms/distance.py`) |
| Passwords | bcrypt |
| Images | Pillow (resize and compress) |
| Configuration | python-dotenv and Streamlit secrets |
| Hosting | Streamlit Community Cloud |
| Tests | pytest and Streamlit `AppTest` |

The app uses free and open-source tools only. No paid API is required.

## Architecture

```mermaid
flowchart LR
    B[User browser] -->|HTTPS| S[Streamlit Community Cloud<br/>app.py + services/ + algorithms/]
    G[GitHub main branch] -->|auto deploy on push| S
    S -->|SQLAlchemy + psycopg 3<br/>TLS pooled connection| N[(Neon PostgreSQL<br/>8 tables)]
    S -->|reads at runtime| K[Streamlit secrets]
```

- Streamlit runs the frontend and the service layer together. There is no
  separate API server.
- `app.py` contains the Streamlit pages and calls services only.
- `services/` contains business logic: `auth_service.py`, `donation_service.py`,
  `allocation_service.py`, `admin_service.py`, `matching_service.py` and
  `notification_service.py`.
- `algorithms/` contains pure helpers with no database access:
  `distance.py` (Haversine, travel estimate, bounding box) and `matching.py`
  (priority scoring).
- `database/` contains `schema.sql` (tables, constraints, triggers),
  `models.py` (SQLAlchemy models), `db.py` (engine and session helper),
  `init_db.py` (schema setup) and `seed.py` (admin account setup).
- `utils/` contains `config.py` (reads settings from Streamlit secrets or `.env`)
  and `session.py` (Streamlit session helpers).

### Database tables

`users`, `donor_profiles`, `ngo_profiles`, `donations`, `allocations`,
`donation_rejections`, `notifications`, `status_history`.

### Security model

- Passwords are stored only as bcrypt hashes. Plain passwords are never stored
  or logged.
- The browser session stores only the user id. Inactive accounts are signed
  out on the next page load.
- Every service call checks the role, ownership and account status in the
  service layer, not only in the UI.
- Donors can read and change only their own donations. NGOs can read and
  change only their own allocations. Admin functions require an active admin.
- Notifications are always filtered by the signed-in user id. Admins see only
  notifications addressed to their own account.
- All database queries use SQLAlchemy bound parameters.
- `.env`, `.venv` and `.streamlit/secrets.toml` are ignored by Git.

## Installation (local development)

Requirements: Python 3.12 (recommended; Streamlit Community Cloud defaults to
3.12) or a compatible version, Git, and a free Neon PostgreSQL project.

1. Clone the repository:

   ```bash
   git clone https://github.com/samarthk13170-sketch/foodbridge-surplus-food-redistribution.git
   cd foodbridge-surplus-food-redistribution
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate        # Windows (PowerShell)
   source .venv/bin/activate     # macOS / Linux
   ```

3. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Create the configuration file `.env` in the project root. Use the
   **pooled** connection string from the Neon dashboard (the host name contains
   `-pooler`):

   ```text
   DATABASE_URL="postgresql://USER:PASSWORD@ENDPOINT-pooler.REGION.aws.neon.tech/neondb?sslmode=require"
   ADMIN_EMAIL="admin@example.com"
   ADMIN_FULL_NAME="FoodBridge Admin"
   ADMIN_PASSWORD="use-a-long-random-password"
   ```

   See `.env.example` for a template. Never commit `.env`.

5. Create the tables in the database:

   ```bash
   python database/init_db.py
   ```

   The script is safe to run again and does not delete data.

6. Create the first admin account (safe to run again; it does not reset an
   existing admin password):

   ```bash
   python database/seed.py
   ```

7. Start the app:

   ```bash
   streamlit run app.py
   ```

   Then open the local URL that Streamlit prints (usually
   `http://localhost:8501`).

## Configuration requirements

| Name | Required | Purpose |
|---|---|---|
| `DATABASE_URL` | Yes | Neon PostgreSQL pooled connection string (`sslmode=require`). |
| `ADMIN_EMAIL` | For seeding | Email of the administrator account. |
| `ADMIN_FULL_NAME` | For seeding | Display name of the administrator. |
| `ADMIN_PASSWORD` | For seeding | Password for the administrator account. |

Settings are read from Streamlit secrets first, then from environment
variables. For local tests with Streamlit secrets, copy
`.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` (ignored by
Git).

## Deployment on Streamlit Community Cloud

No paid service is needed. You need a GitHub repository and a Neon account.

1. **GitHub repository:** push the project to a GitHub repository (public
   repositories work on the free Streamlit tier). Make sure `.env`, `.venv`
   and `.streamlit/secrets.toml` are **not** in the repository.
2. **Neon database:** create a free Neon project, copy the pooled connection
   string, and run `python database/init_db.py` once from a machine that has
   `DATABASE_URL` set. This creates the 8 tables. Run `python database/seed.py`
   once to create the admin account.
3. **Streamlit Community Cloud setup:** sign in at
   <https://share.streamlit.io> with GitHub, click "Create app", and select
   the repository, branch (`main`) and entry point file `app.py`. In
   "Advanced settings", select Python 3.12.
4. **Secrets:** in the app's "Settings" > "Secrets", paste:

   ```toml
   DATABASE_URL = "postgresql://USER:PASSWORD@ENDPOINT-pooler.REGION.aws.neon.tech/neondb?sslmode=require"
   ADMIN_EMAIL = "admin@example.com"
   ADMIN_FULL_NAME = "FoodBridge Admin"
   ADMIN_PASSWORD = "use-a-long-random-password"
   ```

   Save the secrets. They are not visible in the repository.
5. **Database initialization:** the deployed app does not create tables on
   startup. Run `database/init_db.py` and `database/seed.py` with the same
   `DATABASE_URL` before the first use (see step 2). The scripts are safe to
   run again.
6. **Deploy and verify:** click "Deploy". After the app starts, open the URL
   and check that (a) the login page loads, (b) an admin can sign in with the
   seeded admin account, (c) a test donor and NGO can register, and (d) the
   admin can approve the NGO and see it in the dashboard.
7. **Updates:** any push to the `main` branch redeploys the app.

Notes:

- Streamlit Community Cloud apps sleep after a period without traffic and wake
  on the next visit.
- Free-tier limits apply to Neon and Streamlit Community Cloud. Check their
  pricing pages for current limits.
- If the app shows "The database is not reachable right now", check the Neon
  project state and the `DATABASE_URL` secret.

## Tests

Tests use the configured Neon database and create and delete their own
`fb_test_*` accounts. Do not point tests at production data.

Run targeted tests, for example:

```bash
python -m pytest tests/test_notification_service.py tests/test_notification_ui.py -v
python -m pytest tests/test_auth_service.py tests/test_donation_service.py -v
python -m pytest tests/test_distance.py tests/test_matching_algorithm.py -v
```

The database-backed tests are slow on the free Neon tier because each query
can wait for the compute to wake and the network is remote. Run them in small
groups and use a log file for long runs. A dropped Neon connection can cause a
transient failure; rerun that test alone before treating it as a code problem.

Live Neon has no local fallback database; there is no SQLite mode.

## Screenshots

Screenshots have not been added yet. Add real screenshots of the login page,
donor dashboard, NGO recommendations and admin dashboard here after
deployment. Do not add invented images or deployment URLs.

## Future improvements

- Email or push notifications in addition to in-app notifications.
- Password reset and change-password flow.
- NGO "reject donation" action using the existing `donation_rejections` table.
- Uploaded images in object storage if the Neon storage limit is reached.
- Map view of donations and NGOs (Folium and streamlit-folium are already listed
  in `requirements.txt`).
- Analytics dashboard, CSV export and an optional scikit-learn feasibility
  model after enough real allocation history exists.
- A database-level unique constraint for notification deduplication (needs a
  schema change).

## Project documents

- `PROJECT_CONTEXT.md` - architecture, database design, stage log and known
  issues.
- `DEVELOPMENT_PROGRESS.md` - resume checkpoint, completed tasks, test results
  and the exact next task.
