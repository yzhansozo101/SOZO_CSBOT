from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Iterable, List, Tuple, Union

SCHEMA_VERSION = 1
PACKAGE_DIR = Path(__file__).resolve().parent
MIGRATIONS_DIR = PACKAGE_DIR / "migrations"
SEED_DIR = PACKAGE_DIR / "data"


def _db_path_value(db_path):
    return str(db_path) if db_path != ":memory:" else db_path


def connect(db_path):
    connection = sqlite3.connect(_db_path_value(db_path))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    connection.execute("PRAGMA busy_timeout=2000")
    try:
        connection.execute("PRAGMA journal_mode=WAL")
    except sqlite3.DatabaseError:
        pass
    return connection


def initialize_database(db_path):
    path = Path(db_path) if db_path != ":memory:" else db_path
    if path != ":memory__":
        Path(path).parent.mkdir(parents=True, exist_ok=True)

    with connect(path) as connection:
        _apply_migrations(connection)
        _seed_database(connection)


def _apply_migrations(connection):
    current_version = connection.execute("PRAGMA user_version").fetchone()[0]
    if current_version > SCHEMA_VERSION:
        raise RuntimeError("database schema version is newer than the application supports")

    for migration_path in sorted(MIGRATIONS_DIR.glob("[0-9][0-9][0-9][0-9]_*.sql")):
        version = int(migration_path.stem.split("_", 1)[0])
        if version <= current_version:
            continue
        connection.executescript(migration_path.read_text(encoding="utf-8"))
        connection.execute("PRAGMA user_version = {}".format(version))
        current_version = version


def _seed_database(connection):
    _clear_seed_data(connection)
    _seed_listings(connection)
    _seed_guests(connection)
    _seed_bookings(connection)
    _seed_incidents(connection)
    _seed_scenarios(connection)


def _clear_seed_data(connection):
    connection.executescript(
        """
        DELETE FROM scenarios;
        DELETE FROM incidents;
        DELETE FROM bookings;
        DELETE FROM room_types;
        DELETE FROM listing_policies;
        DELETE FROM guests;
        DELETE FROM listings;
        """
    )


def _read_json_records(filename):
    return json.loads((SEED_DIR / filename).read_text(encoding="utf-8"))


def _json_text(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _seed_listings(connection):
    listing_records = _read_json_records("seed_listings.json")
    listing_rows = []
    policy_rows = []
    room_type_rows = []

    for record in listing_records:
        listing_rows.append(
            (
                record["id"],
                record["title"],
                record["category"],
                record["city"],
                record.get("district"),
                record["summary"],
                record.get("cover_image"),
                _json_text(record.get("gallery_images", [])),
                _json_text(record.get("tags", [])),
                record.get("geo_summary"),
                record.get("is_active", 1),
                record["created_at"],
                record["updated_at"],
            )
        )

        policy = record["policy"]
        policy_rows.append(
            (
                record["id"],
                policy["check_in_time"],
                policy["check_out_time"],
                policy["early_check_in_rule"],
                policy["cancellation_rule"],
                policy["pet_rule"],
                policy["breakfast_rule"],
                policy["parking_rule"],
                policy["invoice_rule"],
                policy["deposit_rule"],
                policy["quiet_hours"],
                policy["created_at"],
                policy["updated_at"],
            )
        )

        for room_type in record.get("room_types", []):
            room_type_rows.append(
                (
                    room_type["id"],
                    record["id"],
                    room_type["name"],
                    room_type["occupancy"],
                    room_type["bed_configuration"],
                    room_type["nightly_price_cents"],
                    room_type["inventory_status"],
                    _json_text(room_type.get("amenities", [])),
                    room_type.get("feature_notes"),
                    room_type["created_at"],
                    room_type["updated_at"],
                )
            )

    connection.executemany(
        """
        INSERT INTO listings (
            id, title, category, city, district, summary, cover_image,
            gallery_images_json, tags_json, geo_summary, is_active, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        listing_rows,
    )
    connection.executemany(
        """
        INSERT INTO listing_policies (
            listing_id, check_in_time, check_out_time, early_check_in_rule, cancellation_rule,
            pet_rule, breakfast_rule, parking_rule, invoice_rule, deposit_rule, quiet_hours,
            created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        policy_rows,
    )
    connection.executemany(
        """
        INSERT INTO room_types (
            id, listing_id, name, occupancy, bed_configuration, nightly_price_cents,
            inventory_status, amenities_json, feature_notes, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        room_type_rows,
    )


def _seed_guests(connection):
    guest_records = _read_json_records("seed_guests.json")
    guest_rows = [
        (
            record["id"],
            record["display_name"],
            record["slack_identity"],
            record.get("persona_notes"),
            record.get("is_active", 1),
            record["created_at"],
            record["updated_at"],
        )
        for record in guest_records
    ]
    connection.executemany(
        """
        INSERT INTO guests (
            id, display_name, slack_identity, persona_notes, is_active, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        guest_rows,
    )


def _seed_bookings(connection):
    booking_records = _read_json_records("seed_bookings.json")
    booking_rows = [
        (
            record["id"],
            record["guest_id"],
            record["listing_id"],
            record["room_type_id"],
            record["stay_start_date"],
            record["stay_end_date"],
            record["guest_count"],
            record["payment_status"],
            record["booking_status"],
            record["stay_stage"],
            record["access_status"],
            record["created_at"],
            record["updated_at"],
        )
        for record in booking_records
    ]
    connection.executemany(
        """
        INSERT INTO bookings (
            id, guest_id, listing_id, room_type_id, stay_start_date, stay_end_date,
            guest_count, payment_status, booking_status, stay_stage, access_status,
            created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        booking_rows,
    )


def _seed_incidents(connection):
    incident_records = _read_json_records("seed_incidents.json")
    incident_rows = [
        (
            record["id"],
            record["booking_id"],
            record["type"],
            record["severity"],
            record["status"],
            record["detail_summary"],
            record.get("operational_action"),
            record.get("sla_note"),
            record["created_at"],
            record["updated_at"],
            record.get("resolved_at"),
        )
        for record in incident_records
    ]
    connection.executemany(
        """
        INSERT INTO incidents (
            id, booking_id, type, severity, status, detail_summary, operational_action,
            sla_note, created_at, updated_at, resolved_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        incident_rows,
    )


def _seed_scenarios(connection):
    scenario_records = _read_json_records("seed_scenarios.json")
    scenario_rows = [
        (
            record["id"],
            record["listing_id"],
            record["booking_id"],
            record["guest_id"],
            record["title"],
            record["stage"],
            _json_text(record.get("prompt_examples_json", [])),
            _json_text(record.get("known_facts_json", [])),
            record["expected_behavior"],
            record.get("escalation_required", 0),
            record["created_at"],
            record["updated_at"],
        )
        for record in scenario_records
    ]
    connection.executemany(
        """
        INSERT INTO scenarios (
            id, listing_id, booking_id, guest_id, title, stage,
            prompt_examples_json, known_facts_json, expected_behavior,
            escalation_required, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        scenario_rows,
    )

