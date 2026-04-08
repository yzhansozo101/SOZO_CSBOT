# Homestay Slack Sandbox Database Schema

## 1. Schema Goals

The database exists to support a local demo-first simulation.

Schema requirements:

- SQLite only
- stable, human-readable primary keys for demo objects
- foreign keys enforced on every connection
- deterministic seed data
- no reliance on ORM magic for correctness

All mutable tables must include audit fields and explicit state fields.

## 2. Schema Conventions

### Primary Key Strategy

Use `TEXT PRIMARY KEY` for all core demo entities.

Reasons:

- IDs can be stable across seed refreshes
- URLs such as `/listing/{id}` remain readable
- fixtures are easier to author and review

### Common Field Conventions

- timestamps use UTC ISO-8601 text with a trailing `Z`
- money uses integer minor units, not floating point values
- JSON arrays and objects are stored as `TEXT` and validated before write
- boolean flags use `INTEGER NOT NULL CHECK (value IN (0, 1))`
- status fields use `TEXT NOT NULL CHECK (...)`

### Audit Fields

Every mutable table must have:

- `created_at TEXT NOT NULL`
- `updated_at TEXT NOT NULL`

If a row can be marked inactive or resolved, add the relevant state field explicitly instead of inferring it from timestamps.

## 3. Core Tables

### `listings`

Purpose: core demo homestay inventory.

Fields:

- `id TEXT PRIMARY KEY`
- `title TEXT NOT NULL`
- `category TEXT NOT NULL`
- `city TEXT NOT NULL`
- `district TEXT`
- `summary TEXT NOT NULL`
- `cover_image TEXT`
- `gallery_images_json TEXT NOT NULL DEFAULT '[]'`
- `tags_json TEXT NOT NULL DEFAULT '[]'`
- `geo_summary TEXT`
- `is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))`
- `created_at TEXT NOT NULL`
- `updated_at TEXT NOT NULL`

Constraints:

- `category` must be constrained to the demo categories used by the product spec, such as `city-short-stay`, `scenic-retreat`, `family-suite`, and `pet-friendly`
- `title` should be unique within the seed dataset to keep demo pages clear, but the schema does not require global uniqueness unless the product later needs it

### `room_types`

Purpose: listing-specific room inventory and pricing.

Fields:

- `id TEXT PRIMARY KEY`
- `listing_id TEXT NOT NULL REFERENCES listings(id) ON DELETE CASCADE`
- `name TEXT NOT NULL`
- `occupancy INTEGER NOT NULL CHECK (occupancy > 0)`
- `bed_configuration TEXT NOT NULL`
- `nightly_price_cents INTEGER NOT NULL CHECK (nightly_price_cents >= 0)`
- `inventory_status TEXT NOT NULL`
- `amenities_json TEXT NOT NULL DEFAULT '[]'`
- `feature_notes TEXT`
- `created_at TEXT NOT NULL`
- `updated_at TEXT NOT NULL`

Constraints:

- `inventory_status` must be one of `available`, `limited`, `sold_out`, or `inactive`
- each listing should have at least one room type in seed data

### `listing_policies`

Purpose: one policy row per listing.

Fields:

- `listing_id TEXT PRIMARY KEY REFERENCES listings(id) ON DELETE CASCADE`
- `check_in_time TEXT NOT NULL`
- `check_out_time TEXT NOT NULL`
- `early_check_in_rule TEXT NOT NULL`
- `cancellation_rule TEXT NOT NULL`
- `pet_rule TEXT NOT NULL`
- `breakfast_rule TEXT NOT NULL`
- `parking_rule TEXT NOT NULL`
- `invoice_rule TEXT NOT NULL`
- `deposit_rule TEXT NOT NULL`
- `quiet_hours TEXT NOT NULL`
- `created_at TEXT NOT NULL`
- `updated_at TEXT NOT NULL`

Constraints:

- one listing, one policy record
- time fields are stored as `HH:MM` text

### `guests`

Purpose: demo guest identities and Slack mappings.

Fields:

- `id TEXT PRIMARY KEY`
- `display_name TEXT NOT NULL`
- `slack_identity TEXT NOT NULL UNIQUE`
- `persona_notes TEXT`
- `is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))`
- `created_at TEXT NOT NULL`
- `updated_at TEXT NOT NULL`

Constraints:

- `slack_identity` must be stable and unique
- seed guests must map cleanly to test Slack identities

### `bookings`

Purpose: local demo bookings tying guests, listings, and room types together.

Fields:

- `id TEXT PRIMARY KEY`
- `guest_id TEXT NOT NULL REFERENCES guests(id) ON DELETE RESTRICT`
- `listing_id TEXT NOT NULL REFERENCES listings(id) ON DELETE RESTRICT`
- `room_type_id TEXT NOT NULL REFERENCES room_types(id) ON DELETE RESTRICT`
- `stay_start_date TEXT NOT NULL`
- `stay_end_date TEXT NOT NULL`
- `guest_count INTEGER NOT NULL CHECK (guest_count > 0)`
- `payment_status TEXT NOT NULL`
- `booking_status TEXT NOT NULL`
- `stay_stage TEXT NOT NULL`
- `access_status TEXT NOT NULL`
- `created_at TEXT NOT NULL`
- `updated_at TEXT NOT NULL`

Constraints:

- `stay_end_date` must be later than `stay_start_date`
- `payment_status` should be one of `unpaid`, `deposit_paid`, `paid`, `refunded`, `comped`
- `booking_status` should be one of `reserved`, `confirmed`, `checked_in`, `completed`, `cancelled`
- `stay_stage` should be one of `pre_booking`, `pre_check_in`, `in_stay`, `check_out`, `after_sales`
- `access_status` should be one of `not_shared`, `shared`, `issued`, `revoked`

Recommended indexes:

- `idx_bookings_guest_id` on `(guest_id)`
- `idx_bookings_listing_id` on `(listing_id)`
- `idx_bookings_room_type_id` on `(room_type_id)`
- `idx_bookings_status` on `(booking_status, stay_stage)`

### `incidents`

Purpose: simulated operational issues and support actions.

Fields:

- `id TEXT PRIMARY KEY`
- `booking_id TEXT NOT NULL REFERENCES bookings(id) ON DELETE CASCADE`
- `type TEXT NOT NULL`
- `severity TEXT NOT NULL`
- `status TEXT NOT NULL`
- `detail_summary TEXT NOT NULL`
- `operational_action TEXT`
- `sla_note TEXT`
- `created_at TEXT NOT NULL`
- `updated_at TEXT NOT NULL`
- `resolved_at TEXT`

Constraints:

- `severity` should be one of `low`, `medium`, `high`, `urgent`
- `status` should be one of `open`, `triaged`, `in_progress`, `resolved`, `closed`
- `type` should be a controlled vocabulary such as `cleaning`, `lock`, `noise`, `refund`, `check_in`, `amenity`, `other`

Recommended indexes:

- `idx_incidents_booking_id` on `(booking_id)`
- `idx_incidents_status_severity` on `(status, severity)`

### `scenarios`

Purpose: listing-scoped demo scripts that drive support testing.

Fields:

- `id TEXT PRIMARY KEY`
- `listing_id TEXT NOT NULL REFERENCES listings(id) ON DELETE CASCADE`
- `booking_id TEXT NOT NULL REFERENCES bookings(id) ON DELETE CASCADE`
- `guest_id TEXT NOT NULL REFERENCES guests(id) ON DELETE CASCADE`
- `title TEXT NOT NULL`
- `stage TEXT NOT NULL`
- `prompt_examples_json TEXT NOT NULL DEFAULT '[]'`
- `known_facts_json TEXT NOT NULL DEFAULT '[]'`
- `expected_behavior TEXT NOT NULL`
- `escalation_required INTEGER NOT NULL DEFAULT 0 CHECK (escalation_required IN (0, 1))`
- `created_at TEXT NOT NULL`
- `updated_at TEXT NOT NULL`

Constraints:

- `stage` must align with the booking stage vocabulary used in `bookings`
- each scenario must point to a real booking and guest
- prompt examples and known facts must be grounded in the linked booking and listing

Recommended indexes:

- `idx_scenarios_listing_id` on `(listing_id)`
- `idx_scenarios_booking_id` on `(booking_id)`
- `idx_scenarios_guest_id` on `(guest_id)`
- `idx_scenarios_stage` on `(stage)`

## 4. Index Strategy

Add indexes for the query paths the app actually uses:

- listing discovery by category and city
- room lookup by listing
- booking lookup by guest, listing, and room type
- incident lookup by booking and status
- scenario lookup by listing and active booking context

Useful extra indexes:

- `idx_listings_category_city` on `(category, city)`
- `idx_guests_slack_identity` on `(slack_identity)`

Do not add indexes speculatively. Every index must map to a real query or constraint.

## 5. Seed Data Constraints

Seed data is part of the product contract.

Seed rules:

- seed IDs must be deterministic and never auto-generated differently across runs
- seed loading must be idempotent
- seed rows must be inserted in dependency order: listings, policies, room types, guests, bookings, incidents, scenarios
- every foreign key must resolve
- no orphan rows are allowed

Minimum demo coverage:

- at least 6 listings
- at least one listing in each major category used by the demo
- at least 2 room types per listing for the showcase listings
- at least one booking in each major lifecycle stage: pre-booking, pre-check-in, in-stay, after-sales
- at least one urgent or high-severity incident to exercise escalation behavior
- at least one scenario that requires simulated operational action

Seed data must remain realistic:

- prices should look plausible for the city and listing style
- policies should not contradict the booking facts
- the Slack identity shown in the Slack Lab must map to the same guest row used by the scenario

## 6. SQLite Usage Constraints

SQLite is the only persistent store in phase 1.

Required operational rules:

- enable foreign keys on every connection
- use WAL mode where the runtime environment allows it
- use a short busy timeout to avoid noisy lock errors during local demo usage
- keep write transactions short
- do not assume multiple concurrent writers
- use temporary files or isolated database paths in tests

Data representation rules:

- store timestamps in UTC text
- store money as integer minor units
- store JSON fields as text and validate them before writes

Do not rely on SQLite-specific quirks that would make the schema hard to port later, such as implicit type coercion for validation.

## 7. Migration Strategy

Use explicit, versioned migrations.

Rules:

- keep migrations in numbered files such as `0001_initial.sql`
- apply migrations in order
- record the schema version with `PRAGMA user_version`
- make startup migration logic deterministic and idempotent
- do not auto-rewrite historical rows outside a migration

For breaking changes:

- create a new migration that transforms the schema
- if a table must be rebuilt, use the standard SQLite shadow-table pattern
- update seed data and tests together with the migration

The app must never require the developer to manually edit the SQLite file.
