from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from homestay_sandbox.database import connect


class SandboxRepository:
    def __init__(self, db_path):
        self.db_path = db_path

    def list_listings(self):
        with connect(self.db_path) as connection:
            rows = connection.execute(
                """
                SELECT
                    l.*,
                    COUNT(rt.id) AS room_type_count,
                    MIN(rt.nightly_price_cents) AS lowest_nightly_price_cents
                FROM listings AS l
                LEFT JOIN room_types AS rt ON rt.listing_id = l.id
                GROUP BY l.id
                ORDER BY l.title
                """
            ).fetchall()
        return [self._listing_row_to_dict(row) for row in rows]

    def list_guests(self):
        with connect(self.db_path) as connection:
            rows = connection.execute(
                "SELECT * FROM guests ORDER BY display_name"
            ).fetchall()
        return [self._row_to_dict(row) for row in rows]

    def list_bookings(self):
        with connect(self.db_path) as connection:
            rows = connection.execute(
                """
                SELECT
                    b.*,
                    g.display_name AS guest_display_name,
                    l.title AS listing_title,
                    rt.name AS room_type_name
                FROM bookings AS b
                JOIN guests AS g ON g.id = b.guest_id
                JOIN listings AS l ON l.id = b.listing_id
                JOIN room_types AS rt ON rt.id = b.room_type_id
                ORDER BY b.created_at, b.id
                """
            ).fetchall()
        return [self._row_to_dict(row) for row in rows]

    def list_incidents(self):
        with connect(self.db_path) as connection:
            rows = connection.execute(
                """
                SELECT
                    i.*,
                    b.guest_id,
                    b.listing_id,
                    b.stay_stage
                FROM incidents AS i
                JOIN bookings AS b ON b.id = i.booking_id
                ORDER BY i.created_at, i.id
                """
            ).fetchall()
        return [self._row_to_dict(row) for row in rows]

    def list_scenarios(self):
        with connect(self.db_path) as connection:
            rows = connection.execute(
                """
                SELECT
                    s.*,
                    g.display_name AS guest_display_name,
                    l.title AS listing_title,
                    b.stay_stage AS booking_stage
                FROM scenarios AS s
                JOIN guests AS g ON g.id = s.guest_id
                JOIN listings AS l ON l.id = s.listing_id
                JOIN bookings AS b ON b.id = s.booking_id
                ORDER BY s.listing_id, s.stage, s.id
                """
            ).fetchall()
        return [self._scenario_row_to_dict(row) for row in rows]

    def get_listing_detail(self, listing_id):
        with connect(self.db_path) as connection:
            listing_row = connection.execute(
                "SELECT * FROM listings WHERE id = ?",
                (listing_id,),
            ).fetchone()
            if listing_row is None:
                return None

            policy_row = connection.execute(
                "SELECT * FROM listing_policies WHERE listing_id = ?",
                (listing_id,),
            ).fetchone()
            room_rows = connection.execute(
                "SELECT * FROM room_types WHERE listing_id = ? ORDER BY nightly_price_cents, id",
                (listing_id,),
            ).fetchall()
            booking_rows = connection.execute(
                """
                SELECT
                    b.*,
                    g.display_name AS guest_display_name,
                    rt.name AS room_type_name
                FROM bookings AS b
                JOIN guests AS g ON g.id = b.guest_id
                JOIN room_types AS rt ON rt.id = b.room_type_id
                WHERE b.listing_id = ?
                ORDER BY b.stay_start_date, b.id
                """,
                (listing_id,),
            ).fetchall()
            incident_rows = connection.execute(
                """
                SELECT
                    i.*,
                    b.guest_id,
                    b.stay_stage
                FROM incidents AS i
                JOIN bookings AS b ON b.id = i.booking_id
                WHERE b.listing_id = ?
                ORDER BY i.created_at, i.id
                """,
                (listing_id,),
            ).fetchall()
            scenario_rows = connection.execute(
                """
                SELECT
                    s.*,
                    g.display_name AS guest_display_name
                FROM scenarios AS s
                JOIN guests AS g ON g.id = s.guest_id
                WHERE s.listing_id = ?
                ORDER BY s.stage, s.id
                """,
                (listing_id,),
            ).fetchall()

        listing = self._listing_row_to_dict(listing_row)
        listing["policy"] = self._policy_row_to_dict(policy_row) if policy_row else None
        listing["room_types"] = [self._room_type_row_to_dict(row) for row in room_rows]
        listing["bookings"] = [self._row_to_dict(row) for row in booking_rows]
        listing["incidents"] = [self._row_to_dict(row) for row in incident_rows]
        listing["scenarios"] = [self._scenario_row_to_dict(row) for row in scenario_rows]
        return listing

    def list_slack_lab_rows(self):
        with connect(self.db_path) as connection:
            rows = connection.execute(
                """
                SELECT
                    g.id AS guest_id,
                    g.display_name AS guest_name,
                    g.slack_identity,
                    b.id AS booking_id,
                    l.id AS listing_id,
                    l.title AS listing_title,
                    b.stay_stage,
                    b.booking_status
                FROM guests AS g
                JOIN bookings AS b ON b.guest_id = g.id
                JOIN listings AS l ON l.id = b.listing_id
                WHERE g.is_active = 1
                ORDER BY g.display_name
                """
            ).fetchall()
            scenarios = connection.execute(
                """
                SELECT
                    s.guest_id,
                    s.title
                FROM scenarios AS s
                ORDER BY s.stage, s.id
                """
            ).fetchall()

        primary_scenario_by_guest = {}
        for scenario in scenarios:
            primary_scenario_by_guest.setdefault(scenario["guest_id"], scenario["title"])

        result = []
        for row in rows:
            result.append(
                {
                    "guest_id": row["guest_id"],
                    "guest_name": row["guest_name"],
                    "slack_identity": row["slack_identity"],
                    "booking_id": row["booking_id"],
                    "listing_id": row["listing_id"],
                    "listing_title": row["listing_title"],
                    "stay_stage": row["stay_stage"],
                    "booking_status": row["booking_status"],
                    "scenario_title": primary_scenario_by_guest.get(row["guest_id"]),
                }
            )
        return result

    def get_active_scenario_by_slack_identity(self, slack_identity):
        with connect(self.db_path) as connection:
            row = connection.execute(
                """
                SELECT
                    s.*,
                    g.display_name AS guest_display_name,
                    g.slack_identity,
                    l.title AS listing_title,
                    b.stay_stage AS booking_stage
                FROM scenarios AS s
                JOIN guests AS g ON g.id = s.guest_id
                JOIN bookings AS b ON b.id = s.booking_id
                JOIN listings AS l ON l.id = s.listing_id
                WHERE g.slack_identity = ?
                ORDER BY s.stage, s.id
                LIMIT 1
                """,
                (slack_identity,),
            ).fetchone()
        return self._scenario_row_to_dict(row) if row else None

    def _listing_row_to_dict(self, row):
        data = self._row_to_dict(row)
        data["gallery_images"] = json.loads(data.pop("gallery_images_json"))
        data["tags"] = json.loads(data.pop("tags_json"))
        return data

    def _room_type_row_to_dict(self, row):
        data = self._row_to_dict(row)
        data["amenities"] = json.loads(data.pop("amenities_json"))
        return data

    def _policy_row_to_dict(self, row):
        return self._row_to_dict(row)

    def _scenario_row_to_dict(self, row):
        data = self._row_to_dict(row)
        data["prompt_examples"] = json.loads(data.pop("prompt_examples_json"))
        data["known_facts"] = json.loads(data.pop("known_facts_json"))
        return data

    def _row_to_dict(self, row):
        return dict(row)

