from __future__ import annotations

from homestay_sandbox.database import connect, initialize_database
from homestay_sandbox.repositories import SandboxRepository


def test_seeded_repository_loads_expected_demo_counts(tmp_path):
    db_path = tmp_path / "sandbox.db"
    initialize_database(db_path)
    repository = SandboxRepository(db_path)

    listings = repository.list_listings()
    guests = repository.list_guests()
    bookings = repository.list_bookings()
    incidents = repository.list_incidents()
    scenarios = repository.list_scenarios()

    assert len(listings) == 7
    assert sum(1 for listing in listings if listing["category"] == "city-short-stay") == 3
    assert sum(1 for listing in listings if listing["category"] == "scenic-retreat") == 2
    assert sum(1 for listing in listings if listing["category"] == "family-suite") == 2

    assert len(guests) == 7
    assert len(bookings) == 7
    assert len({booking["guest_id"] for booking in bookings}) == 7
    assert {"pre_booking", "pre_check_in", "in_stay", "after_sales"}.issubset(
        {booking["stay_stage"] for booking in bookings}
    )

    assert len(incidents) == 10
    assert any(incident["severity"] in {"high", "urgent"} for incident in incidents)

    assert len(scenarios) == 15
    per_listing = {}
    for scenario in scenarios:
      per_listing.setdefault(scenario["listing_id"], 0)
      per_listing[scenario["listing_id"]] += 1
    assert all(count >= 2 for count in per_listing.values())

    with connect(db_path) as connection:
        user_version = connection.execute("PRAGMA user_version").fetchone()[0]
        foreign_keys = connection.execute("PRAGMA foreign_keys").fetchone()[0]
        processed_events_exists = connection.execute(
            """
            SELECT 1
            FROM sqlite_master
            WHERE type = 'table' AND name = 'processed_events'
            """
        ).fetchone()

    assert user_version == 1
    assert foreign_keys == 1
    assert processed_events_exists is not None


def test_repository_listing_detail_matches_seed_graph(tmp_path):
    db_path = tmp_path / "sandbox.db"
    initialize_database(db_path)
    repository = SandboxRepository(db_path)

    listing = repository.get_listing_detail("listing-city-001")

    assert listing["id"] == "listing-city-001"
    assert len(listing["room_types"]) == 2
    assert listing["policy"]["listing_id"] == "listing-city-001"
    assert len(listing["scenarios"]) >= 2
    assert len(listing["bookings"]) >= 1
