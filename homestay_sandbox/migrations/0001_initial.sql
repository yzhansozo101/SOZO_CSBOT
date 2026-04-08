CREATE TABLE IF NOT EXISTS listings (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('city-short-stay', 'scenic-retreat', 'family-suite', 'pet-friendly')),
    city TEXT NOT NULL,
    district TEXT,
    summary TEXT NOT NULL,
    cover_image TEXT,
    gallery_images_json TEXT NOT NULL DEFAULT '[]',
    tags_json TEXT NOT NULL DEFAULT '[]',
    geo_summary TEXT,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS listing_policies (
    listing_id TEXT PRIMARY KEY REFERENCES listings(id) ON DELETE CASCADE,
    check_in_time TEXT NOT NULL,
    check_out_time TEXT NOT NULL,
    early_check_in_rule TEXT NOT NULL,
    cancellation_rule TEXT NOT NULL,
    pet_rule TEXT NOT NULL,
    breakfast_rule TEXT NOT NULL,
    parking_rule TEXT NOT NULL,
    invoice_rule TEXT NOT NULL,
    deposit_rule TEXT NOT NULL,
    quiet_hours TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS room_types (
    id TEXT PRIMARY KEY,
    listing_id TEXT NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    occupancy INTEGER NOT NULL CHECK (occupancy > 0),
    bed_configuration TEXT NOT NULL,
    nightly_price_cents INTEGER NOT NULL CHECK (nightly_price_cents >= 0),
    inventory_status TEXT NOT NULL CHECK (inventory_status IN ('available', 'limited', 'sold_out', 'inactive')),
    amenities_json TEXT NOT NULL DEFAULT '[]',
    feature_notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS guests (
    id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    slack_identity TEXT NOT NULL UNIQUE,
    persona_notes TEXT,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS bookings (
    id TEXT PRIMARY KEY,
    guest_id TEXT NOT NULL REFERENCES guests(id) ON DELETE RESTRICT,
    listing_id TEXT NOT NULL REFERENCES listings(id) ON DELETE RESTRICT,
    room_type_id TEXT NOT NULL REFERENCES room_types(id) ON DELETE RESTRICT,
    stay_start_date TEXT NOT NULL,
    stay_end_date TEXT NOT NULL,
    guest_count INTEGER NOT NULL CHECK (guest_count > 0),
    payment_status TEXT NOT NULL CHECK (payment_status IN ('unpaid', 'deposit_paid', 'paid', 'refunded', 'comped')),
    booking_status TEXT NOT NULL CHECK (booking_status IN ('reserved', 'confirmed', 'checked_in', 'completed', 'cancelled')),
    stay_stage TEXT NOT NULL CHECK (stay_stage IN ('pre_booking', 'pre_check_in', 'in_stay', 'check_out', 'after_sales')),
    access_status TEXT NOT NULL CHECK (access_status IN ('not_shared', 'shared', 'issued', 'revoked')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK (stay_end_date > stay_start_date)
);

CREATE TABLE IF NOT EXISTS incidents (
    id TEXT PRIMARY KEY,
    booking_id TEXT NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
    type TEXT NOT NULL CHECK (type IN ('cleaning', 'lock', 'noise', 'refund', 'check_in', 'amenity', 'other')),
    severity TEXT NOT NULL CHECK (severity IN ('low', 'medium', 'high', 'urgent')),
    status TEXT NOT NULL CHECK (status IN ('open', 'triaged', 'in_progress', 'resolved', 'closed')),
    detail_summary TEXT NOT NULL,
    operational_action TEXT,
    sla_note TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    resolved_at TEXT
);

CREATE TABLE IF NOT EXISTS scenarios (
    id TEXT PRIMARY KEY,
    listing_id TEXT NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
    booking_id TEXT NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
    guest_id TEXT NOT NULL REFERENCES guests(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    stage TEXT NOT NULL CHECK (stage IN ('pre_booking', 'pre_check_in', 'in_stay', 'check_out', 'after_sales')),
    prompt_examples_json TEXT NOT NULL DEFAULT '[]',
    known_facts_json TEXT NOT NULL DEFAULT '[]',
    expected_behavior TEXT NOT NULL,
    escalation_required INTEGER NOT NULL DEFAULT 0 CHECK (escalation_required IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS processed_events (
    event_id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    event_type TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('received', 'processed', 'failed')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    processed_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_listings_category_city ON listings(category, city);
CREATE INDEX IF NOT EXISTS idx_bookings_guest_id ON bookings(guest_id);
CREATE INDEX IF NOT EXISTS idx_bookings_listing_id ON bookings(listing_id);
CREATE INDEX IF NOT EXISTS idx_bookings_room_type_id ON bookings(room_type_id);
CREATE INDEX IF NOT EXISTS idx_bookings_status ON bookings(booking_status, stay_stage);
CREATE INDEX IF NOT EXISTS idx_incidents_booking_id ON incidents(booking_id);
CREATE INDEX IF NOT EXISTS idx_incidents_status_severity ON incidents(status, severity);
CREATE INDEX IF NOT EXISTS idx_scenarios_listing_id ON scenarios(listing_id);
CREATE INDEX IF NOT EXISTS idx_scenarios_booking_id ON scenarios(booking_id);
CREATE INDEX IF NOT EXISTS idx_scenarios_guest_id ON scenarios(guest_id);
CREATE INDEX IF NOT EXISTS idx_scenarios_stage ON scenarios(stage);
CREATE INDEX IF NOT EXISTS idx_guests_slack_identity ON guests(slack_identity);

