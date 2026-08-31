ALTER TABLE bookings
ADD COLUMN staff_id VARCHAR(36) REFERENCES staff(id);

CREATE INDEX IF NOT EXISTS ix_bookings_staff_id ON bookings (staff_id);
