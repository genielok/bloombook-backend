CREATE TABLE IF NOT EXISTS staff (
    id VARCHAR(36) NOT NULL PRIMARY KEY,
    salon_id VARCHAR(36) NOT NULL,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL,
    phone VARCHAR(30) NOT NULL DEFAULT '',
    role VARCHAR(120) NOT NULL,
    bio TEXT NOT NULL DEFAULT '',
    is_active BOOLEAN NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    FOREIGN KEY(salon_id) REFERENCES salons (id)
);

CREATE INDEX IF NOT EXISTS ix_staff_id ON staff (id);
CREATE INDEX IF NOT EXISTS ix_staff_salon_id ON staff (salon_id);
CREATE INDEX IF NOT EXISTS ix_staff_is_active ON staff (is_active);
