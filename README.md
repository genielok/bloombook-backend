# BloomBook — Backend API

BloomBook is a booking platform for beauty and wellness businesses (hair, nails,
massage, spa, barber, makeup, tanning, waxing). It lets customers discover local
studios, pick services, see real-time availability and book an appointment — with
or without an account — while business owners manage their studio, services,
opening hours and incoming bookings from an admin area.

This repository contains the **REST API** that powers both the customer web app
and the merchant admin dashboard.

---

## What the API does

**Customer side**
- Search / browse studios by keyword, city and category, with pagination
- View a studio detail page: services, prices, durations, weekly opening hours
- Get a 7-day availability grid computed from opening hours, service duration,
  studio capacity and existing bookings
- Create a booking as a **guest** or as a logged-in user
- Look up a booking by its short human-readable reference code (e.g. `K7Q2M9AB`)
- View "upcoming" / "history" bookings, cancel, and reschedule
- Booking confirmation email sent asynchronously

**Merchant / admin side**
- Separate auth realm for merchants (own login, own session cookie)
- Create and update the studio profile (one studio per merchant account)
- Manage services (create / edit / list) with automatic category-tag syncing
- Manage staff (create / edit / list / soft delete) without losing booking history
- Configure weekly business hours and booking settings (capacity, slot interval)
- List and inspect bookings, assign staff, update status, time and internal notes
- Weekly calendar filtered by date range, status, staff or unassigned bookings
- Dashboard metrics for today's schedule, upcoming bookings, completed bookings
  and seven-day revenue

**Accounts**
- Email + password registration and login
- Role-based access: `client`, `merchant`, `admin`
- Profile update, avatar upload, account deletion
- Image upload endpoint (studio photos, avatars) with type/size validation

---

## Tech stack

| Area | Choice |
| --- | --- |
| Language | Python 3.12 |
| Web framework | FastAPI (Starlette + Pydantic v2) |
| ORM | SQLAlchemy 2.0 (typed `Mapped[...]` models) |
| Validation / schemas | Pydantic v2, `pydantic-settings` for config |
| Auth | JWT (PyJWT, HS256), `bcrypt` password hashing, HTTP-only cookies + optional Bearer tokens |
| Database | SQLite (WAL mode) for development; SQLAlchemy models are portable to PostgreSQL |
| Email | SMTP via `smtplib`, sent through FastAPI `BackgroundTasks` |
| File storage | Cloudinary in production; local `/uploads` storage for development |
| Migrations | Plain SQL files under `migrations/`; Alembic is recommended for PostgreSQL |
| API docs | Auto-generated OpenAPI / Swagger UI at `/docs` |

---

## Architecture

```
app/
├── main.py            # FastAPI app, CORS, static mounts, router wiring
├── config.py          # Typed settings from environment / .env
├── database.py        # Engine, session, SQLite PRAGMA tuning (WAL, FK, busy_timeout)
├── security.py        # Password hashing, JWT, auth dependencies, role guards
├── crud.py            # Availability engine + slot-conflict checks (pure functions)
├── email.py           # Asynchronous booking confirmation email
├── storage.py         # Upload validation + persistence
├── models/            # User, Salon, Service, Staff, SalonAvailability, Booking
├── schemas/           # Pydantic request/response models (camelCase API surface)
└── routers/
    ├── salons.py      # Public studio search / details / availability
    ├── booking.py     # Booking create / list / cancel / reschedule / lookup
    ├── user.py        # Client auth + profile
    ├── upload.py      # Image upload
    └── admin/         # Merchant auth, studio, services, staff, bookings, dashboard
```

**Design notes worth calling out:**

- **Guest checkout.** Bookings do not require an account; `user_id` is nullable and
  only linked when the customer is logged in, which enables the "my bookings" list.
- **Immutable booking snapshots.** Each booking stores a JSON snapshot of the
  services booked (name, price, duration). Renaming, re-pricing or deleting a
  service later never rewrites historical bookings.
- **Availability as a pure function.** `crud.get_weekly_availability` /
  `is_slot_bookable` take the DB session plus plain values and compute open slots
  from opening-hour windows, service duration, studio `capacity` and overlapping
  bookings — easy to unit test in isolation.
- **Timezone-correct scheduling.** Clients send booking time as epoch
  milliseconds; the server resolves it against the studio's IANA timezone
  (derived from its city) so slot math is done in the studio's local time.
- **Two auth realms, one token scheme.** Clients and merchants have separate
  login endpoints and separate cookies (`client_access_token` /
  `admin_access_token`) so a browser can be signed into both at once. Role is
  never trusted from the client — public registration is hard-coded to `client`.
- **Staff history preservation.** Staff deletion is soft (`is_active = false`).
  Deleted staff disappear from assignment lists while existing bookings retain
  their historical staff relationship.
- **Tenant isolation.** Admin queries are always scoped by the authenticated
  merchant's `salon_id`, including bookings, staff, services and dashboard data.
- **Consistent response envelope.** Endpoints return
  `{ code, message, data, total }`; the API surface is camelCase via a shared
  Pydantic alias generator while Python code stays snake_case.
- **Conflict reporting.** SQLite runs in WAL mode with `busy_timeout`; known slot
  conflicts return `409`. The current check-then-insert flow is not a complete
  high-concurrency guarantee; PostgreSQL row locking is listed below.

---

## Data model

- **User** — `id`, `email` (unique), `password_hash`, `name`, `phone`, `avatar_img`, `role`
- **Salon** (studio) — profile, `city` → `timezone`, `category`, cached `service_tags`,
  `capacity`, `slot_interval_minutes`, `owner_id` (unique — one studio per merchant)
- **Service** — belongs to a salon; `name`, `service_category`, `price`, `duration_minutes`
- **Staff** — belongs to a salon; contact details, role, bio and `is_active` for
  soft deletion
- **SalonAvailability** — one row per weekday, `is_open` + `start_time`/`end_time`,
  guarded by DB `CHECK` / `UNIQUE` constraints
- **Booking** — `reference` (short code), salon, optional user and staff,
  `service_ids` + `services_snapshot`, `total_price`, customer contact fields,
  internal notes, `date` / `start_time` / `end_time`, and status. New bookings
  are immediately `confirmed`; `cancelled`, `completed` and `pending` remain
  supported administrative states.

---

## Running locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# optional: create a .env (see app/config.py for all keys)
#   DATABASE_URL=sqlite:///./bloombook.db
#   FRONTEND_URL=http://localhost:3000
#   JWT_SECRET_KEY=...
#   SMTP_HOST=...        # leave blank to skip emails

python seed_db.py           # optional: sample studios / services
uvicorn app.main:app --reload
```

- API base: `http://localhost:8000/api`
- Interactive docs: `http://localhost:8000/docs`
- Health check: `GET /api/health`

### Image storage

Local development uses `STORAGE_BACKEND=local` by default and serves uploaded
files from `/uploads`. Production should upload through FastAPI to Cloudinary:

```text
Browser -> FastAPI -> Cloudinary -> secure_url -> database
```

Configure these variables only on the backend deployment:

```env
STORAGE_BACKEND=cloudinary
CLOUDINARY_CLOUD_NAME=your-cloud-name
CLOUDINARY_API_KEY=your-api-key
CLOUDINARY_API_SECRET=your-api-secret
CLOUDINARY_FOLDER=bloombook
```

Install the dependencies, restart the API, and continue using the existing
authenticated `POST /api/upload` multipart endpoint with a `file` field. Its
response contract remains `{ code, message, data: { url }, total }`; in
production `data.url` is Cloudinary's HTTPS `secure_url`. The API secret must
never be exposed through `NEXT_PUBLIC_*` variables or sent to the browser.

Database schema changes are managed through Alembic; run `alembic upgrade head`
before starting the API in a new environment.

---

## Selected endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/api/salons/search` | Search / list studios (filters + pagination) |
| `GET`  | `/api/salons/details/{id}` | Studio detail with services & hours |
| `POST` | `/api/salons/availability` | 7-day availability for a set of services |
| `POST` | `/api/bookings/create` | Create a booking (guest or authenticated) |
| `GET`  | `/api/bookings?type=upcoming` | Current user's bookings |
| `POST` | `/api/bookings/{id}/cancel` | Cancel an upcoming booking |
| `POST` | `/api/bookings/reschedule` | Move a booking to a new slot |
| `GET`  | `/api/bookings/by-reference/{ref}` | Guest booking lookup |
| `POST` | `/api/user/register` · `/api/user/login` | Client auth |
| `POST` | `/api/admin/user/login` | Merchant auth |
| `POST` | `/api/admin/salons/create` · `/update-studio` | Manage studio |
| `GET`/`POST` | `/api/admin/services` · `/create` · `/edit` · `/status` | Manage services and bookability |
| `POST` | `/api/admin/bookings/list` | Studio's bookings |
| `POST` | `/api/admin/bookings/calendar` | Calendar bookings by date/status/staff |
| `GET` | `/api/admin/bookings/{id}` | Booking detail |
| `POST` | `/api/admin/bookings/update` | Update status, staff, time and notes |
| `GET`/`POST` | `/api/admin/staff` · `/create` · `/edit` · `/delete` | Manage staff |
| `GET` | `/api/admin/dashboard` | Merchant dashboard aggregates |
| `POST` | `/api/upload` | Image upload |

---

## Moving from SQLite to PostgreSQL

The application currently defaults to SQLite. Most application code can remain
unchanged because database access goes through SQLAlchemy, and SQLite-only PRAGMA
configuration is already guarded by `settings.database_url.startswith("sqlite")`.

### 1. Install the PostgreSQL driver and Alembic

Add these packages to `requirements.txt`, pinning versions used by the project:

```text
psycopg[binary]
alembic
```

Then install dependencies:

```bash
pip install -r requirements.txt
```

### 2. Start a local PostgreSQL database

One Docker-based option is:

```bash
docker run --name bloombook-postgres \
  -e POSTGRES_DB=bloombook \
  -e POSTGRES_USER=bloombook \
  -e POSTGRES_PASSWORD=bloombook_dev \
  -p 5432:5432 \
  -v bloombook_postgres_data:/var/lib/postgresql/data \
  -d postgres:17
```

### 3. Change `DATABASE_URL`

```env
DATABASE_URL=postgresql+psycopg://bloombook:bloombook_dev@localhost:5432/bloombook
```

For a hosted production database, use its TLS/SSL connection string and keep
credentials outside source control.

### 4. Introduce Alembic

```bash
alembic init alembic
```

In `alembic/env.py`, point Alembic at the application settings and metadata:

```python
from app.config import settings
from app.database import Base
import app.models

config.set_main_option("sqlalchemy.url", settings.database_url)
target_metadata = Base.metadata
```

Generate and apply the initial PostgreSQL schema:

```bash
alembic revision --autogenerate -m "initial PostgreSQL schema"
alembic upgrade head
```

After Alembic owns schema creation, remove
`Base.metadata.create_all(bind=engine)` from `app/main.py` and run
`alembic upgrade head` before starting the API.

### 5. Existing SQLite data

For a fresh development database, run `alembic upgrade head` and then execute
the seed script. To retain existing data, migrate in foreign-key order:

```text
users → salons → salon_availabilities/services/staff → bookings
```

Validate JSON values in `service_tags`, `service_ids` and `services_snapshot`,
then compare table counts and foreign-key references in both databases. The
existing raw migration that uses SQLite `json_each` must not be executed against
PostgreSQL; the Alembic baseline should represent the final model state instead.

### 6. Booking write concurrency

PostgreSQL makes it possible to serialize booking checks for one studio. In the
create and reschedule transactions, lock the salon row before checking capacity:

```python
salon = (
    db.query(Salon)
    .filter(Salon.id == salon_id)
    .with_for_update()
    .one()
)
```

Perform the overlap check, booking write and commit in the same transaction.
This prevents two simultaneous requests from both passing the availability check
before either booking is committed.

---

## Possible next steps

- Complete the PostgreSQL/Alembic migration described above
- Add PostgreSQL row-level locking around booking creation and rescheduling
- Rate limiting on auth endpoints, refresh tokens
- Expand the automated test suite around availability and authorization
- Containerised deployment
