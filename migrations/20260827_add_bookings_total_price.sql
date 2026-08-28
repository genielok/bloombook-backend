ALTER TABLE bookings
ADD COLUMN total_price NUMERIC(12, 2) NOT NULL DEFAULT 0;

-- Backfill existing bookings from their immutable service price snapshots.
UPDATE bookings
SET total_price = COALESCE(
    (
        SELECT SUM(CAST(json_extract(service.value, '$.price') AS NUMERIC))
        FROM json_each(bookings.services_snapshot) AS service
    ),
    0
);
