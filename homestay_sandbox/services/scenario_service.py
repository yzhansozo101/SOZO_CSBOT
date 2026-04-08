from __future__ import annotations


class ScenarioService:
    def __init__(self, repository, action_simulator):
        self.repository = repository
        self.action_simulator = action_simulator

    def resolve_context(self, slack_identity):
        scenario = self.repository.get_active_scenario_by_slack_identity(slack_identity)
        if scenario is None:
            raise LookupError("No active scenario found for Slack identity")

        listing = self.repository.get_listing_detail(scenario["listing_id"])
        if listing is None:
            raise LookupError("Listing context could not be resolved")

        booking = self._find_by_id(listing.get("bookings", []), scenario["booking_id"])
        if booking is None:
            raise LookupError("Booking context could not be resolved")

        incident = self._find_by_booking_id(listing.get("incidents", []), scenario["booking_id"])
        scenario_type = self._classify_scenario_type(scenario, booking, incident)
        severity = self._resolve_severity(scenario, incident)
        planned_action = self.action_simulator.plan_action(
            scenario_type=scenario_type,
            severity=severity,
        )

        known_facts = list(scenario.get("known_facts", []))
        if booking.get("booking_status"):
            known_facts.append("Booking status: {0}".format(booking["booking_status"]))
        if booking.get("payment_status"):
            known_facts.append("Payment status: {0}".format(booking["payment_status"]))
        if booking.get("access_status"):
            known_facts.append("Access status: {0}".format(booking["access_status"]))
        if incident and incident.get("detail_summary"):
            known_facts.append(incident["detail_summary"])

        return {
            "scenario_id": scenario["id"],
            "scenario_title": scenario["title"],
            "scenario_stage": scenario["stage"],
            "scenario_type": scenario_type,
            "expected_behavior": scenario.get("expected_behavior"),
            "escalation_required": scenario.get("escalation_required", 0),
            "guest_id": scenario["guest_id"],
            "guest_name": scenario.get("guest_display_name"),
            "slack_identity": scenario.get("slack_identity"),
            "listing_id": scenario["listing_id"],
            "listing_title": listing["title"],
            "booking_id": booking["id"],
            "booking_stage": booking.get("stay_stage"),
            "booking_status": booking.get("booking_status"),
            "payment_status": booking.get("payment_status"),
            "access_status": booking.get("access_status"),
            "room_type_name": booking.get("room_type_name"),
            "prompt_examples": list(scenario.get("prompt_examples", [])),
            "known_facts": known_facts,
            "incident": incident,
            "policy": listing.get("policy"),
            "planned_action": planned_action,
            "severity": severity,
        }

    def _find_by_id(self, rows, row_id):
        for row in rows:
            if row.get("id") == row_id:
                return row
        return None

    def _find_by_booking_id(self, rows, booking_id):
        for row in rows:
            if row.get("booking_id") == booking_id:
                return row
        return None

    def _classify_scenario_type(self, scenario, booking, incident):
        title = " ".join(
            part
            for part in [
                scenario.get("title"),
                scenario.get("expected_behavior"),
                incident.get("detail_summary") if incident else None,
            ]
            if part
        ).lower()
        if "clean" in title:
            return "cleanliness-complaint"
        if "door code" in title or "code" in title or "entry" in title or "lock" in title:
            return "door-code-missing"
        if "noise" in title:
            return "noise-complaint"
        if "refund" in title or "deposit" in title or "invoice" in title:
            return "after-sales-billing"
        if "wifi" in title or "wi-fi" in title:
            return "wifi-issue"
        if "bedding" in title or "towel" in title or "housekeeping" in title:
            return "service-request"
        if booking.get("access_status") == "issued" and booking.get("stay_stage") == "in_stay":
            return "in-stay-support"
        return "general-support"

    def _resolve_severity(self, scenario, incident):
        if incident and incident.get("severity"):
            return incident["severity"]
        if scenario.get("escalation_required"):
            return "high"
        return "medium"
