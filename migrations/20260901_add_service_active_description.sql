-- SQLite migration: persist the fields already exposed by the service forms.
ALTER TABLE services
ADD COLUMN description TEXT NOT NULL DEFAULT '';

ALTER TABLE services
ADD COLUMN active BOOLEAN NOT NULL DEFAULT 1;

CREATE INDEX IF NOT EXISTS ix_services_active ON services (active);
