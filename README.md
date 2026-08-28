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
- Configure weekly business hours and booking settings (capacity, slot interval)
- List and inspect all bookings for the studio, update booking status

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
| Database | SQLite (WAL mode) for development; Postgres-ready via `DATABASE_URL` |
| Email | SMTP via `smtplib`, sent through FastAPI `BackgroundTasks` |
| File storage | Local disk, served under `/uploads` (pluggable storage layer) |
| Migrations | Plain SQL migration files under `migrations/` |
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
├── email.py           # Booking confirmation email
├── storage.py         # Upload validation + persistence
├── models/            # SQLAlchemy models: User, Salon, Service, SalonAvailability, Booking
├── schemas/           # Pydantic request/response models (camelCase API surface)
└── routers/
    ├── salons.py      # Public studio search / details / availability
    ├── booking.py     # Booking create / list / cancel / reschedule / lookup
    ├── user.py        # Client auth + profile
    ├── upload.py      # Image upload
    └── admin/         # Merchant auth, studio, services, bookings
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
- **Consistent response envelope.** Every endpoint returns `{ code, message, data }`
  (`ApiResponse`) or `{ code, message, data, total }` (`ListResponse`), and the
  API surface is camelCase via a shared Pydantic alias generator while the Python
  code stays snake_case.
- **Concurrency safety.** SQLite runs in WAL mode with `busy_timeout`; booking
  creation is wrapped so a slot conflict returns `409` rather than a 500.

---

## Data model

- **User** — `id`, `email` (unique), `password_hash`, `name`, `phone`, `avatar_img`, `role`
- **Salon** (studio) — profile, `city` → `timezone`, `category`, cached `service_tags`,
  `capacity`, `slot_interval_minutes`, `owner_id` (unique — one studio per merchant)
- **Service** — belongs to a salon; `name`, `service_category`, `price`, `duration_minutes`
- **SalonAvailability** — one row per weekday, `is_open` + `start_time`/`end_time`,
  guarded by DB `CHECK` / `UNIQUE` constraints
- **Booking** — `reference` (short code), salon, optional user, `service_ids` +
  `services_snapshot`, `total_price`, customer contact fields, `date` /
  `start_time` / `end_time`, `status` (`confirmed` / `cancelled` / …)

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

Tables are auto-created on startup (`Base.metadata.create_all`); schema changes
after the initial release are tracked as SQL files in `migrations/`.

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
| `GET`/`POST` | `/api/admin/services` · `/create` · `/edit` | Manage services |
| `POST` | `/api/admin/bookings/list` | Studio's bookings |
| `POST` | `/api/upload` | Image upload |

---

## Possible next steps

- Swap SQLite for Postgres and move migrations to Alembic
- Row-level locking / unique constraint on `(salon, date, slot)` for booking races
- Rate limiting on auth endpoints, refresh tokens
- Automated test suite around the availability engine
- Containerised deployment
