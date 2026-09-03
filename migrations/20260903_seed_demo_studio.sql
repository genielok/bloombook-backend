-- BloomBook public demo data for PostgreSQL.
-- Safe to run repeatedly: stable IDs and ON CONFLICT keep the seed idempotent.
--
-- Demo admin login:
--   email:    demo.admin@bloombook.app
--   password: BloomBookDemo2026!

BEGIN;

INSERT INTO users (
    id,
    email,
    password_hash,
    name,
    avatar_img,
    phone,
    role,
    created_at
)
VALUES (
    '10000000-0000-4000-8000-000000000001',
    'demo.admin@bloombook.app',
    '$2b$12$/rEREkmMPB6sQCX/I5xxNutmpV1IDyAr42gUyzIGVsW0YrYtEvdJa',
    'BloomBook Demo Admin',
    NULL,
    '+49 30 555 0101',
    'admin',
    CURRENT_TIMESTAMP
)
ON CONFLICT (email) DO UPDATE SET
    password_hash = EXCLUDED.password_hash,
    name = EXCLUDED.name,
    phone = EXCLUDED.phone,
    role = EXCLUDED.role;

INSERT INTO salons (
    id,
    name,
    rating,
    review_num,
    category,
    city,
    address,
    timezone,
    service_tags,
    img_url,
    description,
    phone,
    email,
    capacity,
    slot_interval_minutes,
    owner_id
)
VALUES (
    '20000000-0000-4000-8000-000000000001',
    'Bloom & Glow Studio',
    '4.8',
    126,
    'hair',
    'Berlin',
    'Torstraße 120, 10119 Berlin',
    'Europe/Berlin',
    '["hair"]'::json,
    'https://images.unsplash.com/photo-1560066984-138dadb4c035?auto=format&fit=crop&w=1600&q=80',
    'A friendly Berlin studio offering modern cuts, colour and styling.',
    '+49 30 555 0102',
    'hello@bloom-glow.example',
    2,
    30,
    (SELECT id FROM users WHERE email = 'demo.admin@bloombook.app')
)
ON CONFLICT (owner_id) DO UPDATE SET
    name = EXCLUDED.name,
    rating = EXCLUDED.rating,
    review_num = EXCLUDED.review_num,
    category = EXCLUDED.category,
    city = EXCLUDED.city,
    address = EXCLUDED.address,
    timezone = EXCLUDED.timezone,
    service_tags = EXCLUDED.service_tags,
    img_url = EXCLUDED.img_url,
    description = EXCLUDED.description,
    phone = EXCLUDED.phone,
    email = EXCLUDED.email,
    capacity = EXCLUDED.capacity,
    slot_interval_minutes = EXCLUDED.slot_interval_minutes;

INSERT INTO services (
    id,
    salon_id,
    name,
    service_category,
    price,
    duration_minutes,
    description,
    active
)
VALUES
    (
        '30000000-0000-4000-8000-000000000001',
        (SELECT id FROM salons WHERE owner_id = (
            SELECT id FROM users WHERE email = 'demo.admin@bloombook.app'
        )),
        'Signature Haircut',
        'hair',
        55.00,
        60,
        'Consultation, wash, cut and finish.',
        TRUE
    ),
    (
        '30000000-0000-4000-8000-000000000002',
        (SELECT id FROM salons WHERE owner_id = (
            SELECT id FROM users WHERE email = 'demo.admin@bloombook.app'
        )),
        'Colour Refresh',
        'hair',
        89.00,
        90,
        'Root colour refresh with professional finish.',
        TRUE
    ),
    (
        '30000000-0000-4000-8000-000000000003',
        (SELECT id FROM salons WHERE owner_id = (
            SELECT id FROM users WHERE email = 'demo.admin@bloombook.app'
        )),
        'Event Styling',
        'hair',
        65.00,
        60,
        'Polished styling for events and special occasions.',
        TRUE
    )
ON CONFLICT (id) DO UPDATE SET
    salon_id = EXCLUDED.salon_id,
    name = EXCLUDED.name,
    service_category = EXCLUDED.service_category,
    price = EXCLUDED.price,
    duration_minutes = EXCLUDED.duration_minutes,
    description = EXCLUDED.description,
    active = EXCLUDED.active;

INSERT INTO staff (
    id,
    salon_id,
    name,
    email,
    phone,
    role,
    bio,
    is_active,
    created_at,
    updated_at
)
VALUES
    (
        '40000000-0000-4000-8000-000000000001',
        (SELECT id FROM salons WHERE owner_id = (
            SELECT id FROM users WHERE email = 'demo.admin@bloombook.app'
        )),
        'Mara Voss',
        'mara@bloom-glow.example',
        '+49 30 555 0111',
        'Senior Stylist',
        'Specialises in precision cuts and natural colour.',
        TRUE,
        CURRENT_TIMESTAMP,
        CURRENT_TIMESTAMP
    ),
    (
        '40000000-0000-4000-8000-000000000002',
        (SELECT id FROM salons WHERE owner_id = (
            SELECT id FROM users WHERE email = 'demo.admin@bloombook.app'
        )),
        'Lina Hoffmann',
        'lina@bloom-glow.example',
        '+49 30 555 0112',
        'Stylist',
        'Loves modern styling and occasion looks.',
        TRUE,
        CURRENT_TIMESTAMP,
        CURRENT_TIMESTAMP
    )
ON CONFLICT (id) DO UPDATE SET
    salon_id = EXCLUDED.salon_id,
    name = EXCLUDED.name,
    email = EXCLUDED.email,
    phone = EXCLUDED.phone,
    role = EXCLUDED.role,
    bio = EXCLUDED.bio,
    is_active = EXCLUDED.is_active,
    updated_at = CURRENT_TIMESTAMP;

INSERT INTO salon_availabilities (
    id,
    salon_id,
    day_of_week,
    is_open,
    start_time,
    end_time
)
VALUES
    ('50000000-0000-4000-8000-000000000001', (SELECT id FROM salons WHERE owner_id = (SELECT id FROM users WHERE email = 'demo.admin@bloombook.app')), 0, TRUE,  '09:00', '18:00'),
    ('50000000-0000-4000-8000-000000000002', (SELECT id FROM salons WHERE owner_id = (SELECT id FROM users WHERE email = 'demo.admin@bloombook.app')), 1, TRUE,  '09:00', '18:00'),
    ('50000000-0000-4000-8000-000000000003', (SELECT id FROM salons WHERE owner_id = (SELECT id FROM users WHERE email = 'demo.admin@bloombook.app')), 2, TRUE,  '09:00', '18:00'),
    ('50000000-0000-4000-8000-000000000004', (SELECT id FROM salons WHERE owner_id = (SELECT id FROM users WHERE email = 'demo.admin@bloombook.app')), 3, TRUE,  '09:00', '20:00'),
    ('50000000-0000-4000-8000-000000000005', (SELECT id FROM salons WHERE owner_id = (SELECT id FROM users WHERE email = 'demo.admin@bloombook.app')), 4, TRUE,  '09:00', '20:00'),
    ('50000000-0000-4000-8000-000000000006', (SELECT id FROM salons WHERE owner_id = (SELECT id FROM users WHERE email = 'demo.admin@bloombook.app')), 5, TRUE,  '10:00', '16:00'),
    ('50000000-0000-4000-8000-000000000007', (SELECT id FROM salons WHERE owner_id = (SELECT id FROM users WHERE email = 'demo.admin@bloombook.app')), 6, FALSE, NULL,    NULL)
ON CONFLICT (salon_id, day_of_week) DO UPDATE SET
    is_open = EXCLUDED.is_open,
    start_time = EXCLUDED.start_time,
    end_time = EXCLUDED.end_time;

COMMIT;
