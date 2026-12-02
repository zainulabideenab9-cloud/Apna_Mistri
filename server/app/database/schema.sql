PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL CHECK(length(trim(name)) BETWEEN 2 AND 100),
    phone TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('customer', 'worker', 'administrator')),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS areas (
    area_id TEXT PRIMARY KEY,
    area_name TEXT NOT NULL UNIQUE,
    latitude REAL NOT NULL CHECK(latitude BETWEEN -90 AND 90),
    longitude REAL NOT NULL CHECK(longitude BETWEEN -180 AND 180),
    neighbor_area_ids TEXT NOT NULL DEFAULT '',
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS job_categories (
    category_id TEXT PRIMARY KEY,
    category_name TEXT NOT NULL UNIQUE,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS worker_profiles (
    user_id INTEGER PRIMARY KEY,
    cnic TEXT NOT NULL UNIQUE
        CHECK(length(cnic) = 13 AND cnic NOT GLOB '*[^0-9]*'),
    service_category_id TEXT,
    area_id TEXT,
    experience TEXT,
    verification_status TEXT NOT NULL DEFAULT 'Pending'
        CHECK(verification_status IN ('Pending', 'Approved', 'Rejected')),
    verification_reason TEXT,
    trust_score REAL NOT NULL DEFAULT 50.0 CHECK(trust_score BETWEEN 0 AND 100),
    availability TEXT NOT NULL DEFAULT 'Available'
        CHECK(availability IN ('Available', 'Busy')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY(service_category_id) REFERENCES job_categories(category_id),
    FOREIGN KEY(area_id) REFERENCES areas(area_id)
);

CREATE TABLE IF NOT EXISTS bookings (
    booking_id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_user_id INTEGER NOT NULL,
    worker_user_id INTEGER NOT NULL,
    category_id TEXT NOT NULL,
    area_id TEXT NOT NULL,
    job_description TEXT,
    estimated_min_pkr REAL,
    estimated_max_pkr REAL,
    status TEXT NOT NULL DEFAULT 'Pending'
        CHECK(status IN ('Pending', 'Accepted', 'Declined', 'InProgress', 'Completed', 'Cancelled')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(customer_user_id) REFERENCES users(user_id),
    FOREIGN KEY(worker_user_id) REFERENCES worker_profiles(user_id),
    FOREIGN KEY(category_id) REFERENCES job_categories(category_id),
    FOREIGN KEY(area_id) REFERENCES areas(area_id)
);

CREATE INDEX IF NOT EXISTS idx_bookings_worker_status
    ON bookings(worker_user_id, status);

CREATE INDEX IF NOT EXISTS idx_bookings_customer
    ON bookings(customer_user_id, created_at);

CREATE TABLE IF NOT EXISTS ratings (
    rating_id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL UNIQUE,
    customer_user_id INTEGER NOT NULL,
    worker_user_id INTEGER NOT NULL,
    rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
    review TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(booking_id) REFERENCES bookings(booking_id),
    FOREIGN KEY(customer_user_id) REFERENCES users(user_id),
    FOREIGN KEY(worker_user_id) REFERENCES worker_profiles(user_id)
);

CREATE TABLE IF NOT EXISTS complaints (
    complaint_id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL,
    customer_user_id INTEGER NOT NULL,
    worker_user_id INTEGER NOT NULL,
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Open'
        CHECK(status IN ('Open', 'UnderReview', 'Resolved')),
    decision TEXT CHECK(decision IN ('Upheld', 'NotUpheld') OR decision IS NULL),
    resolution_note TEXT,
    resolved_by INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolved_at TEXT,
    FOREIGN KEY(booking_id) REFERENCES bookings(booking_id),
    FOREIGN KEY(customer_user_id) REFERENCES users(user_id),
    FOREIGN KEY(worker_user_id) REFERENCES worker_profiles(user_id),
    FOREIGN KEY(resolved_by) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS survey_rates (
    survey_id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id TEXT NOT NULL,
    area_id TEXT,
    service_description TEXT NOT NULL,
    quoted_price_pkr REAL NOT NULL CHECK(quoted_price_pkr > 0),
    survey_date TEXT NOT NULL,
    source_type TEXT NOT NULL DEFAULT 'survey',
    notes TEXT,
    FOREIGN KEY(category_id) REFERENCES job_categories(category_id),
    FOREIGN KEY(area_id) REFERENCES areas(area_id)
);

CREATE INDEX IF NOT EXISTS idx_survey_rates_category_area
    ON survey_rates(category_id, area_id);

CREATE TABLE IF NOT EXISTS subscriptions (
    subscription_id INTEGER PRIMARY KEY AUTOINCREMENT,
    worker_user_id INTEGER NOT NULL,
    plan_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Inactive'
        CHECK(status IN ('Active', 'Inactive', 'Expired', 'Cancelled')),
    starts_at TEXT,
    expires_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(worker_user_id) REFERENCES worker_profiles(user_id)
);

CREATE TABLE IF NOT EXISTS event_logs (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_user_id INTEGER,
    event_type TEXT NOT NULL,
    entity_type TEXT,
    entity_id TEXT,
    event_data_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(actor_user_id) REFERENCES users(user_id)
);

CREATE INDEX IF NOT EXISTS idx_event_logs_created_at
    ON event_logs(created_at);
