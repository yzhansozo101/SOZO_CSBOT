from homestay_sandbox.services.reply_engine import ReplyEngine, build_reply_input
from homestay_sandbox.services.scenario_service import ScenarioService
from homestay_sandbox.database import initialize_database
from homestay_sandbox.repositories import SandboxRepository


class FakeReplyClient:
    class _Responses:
        def create(self, **_kwargs):
            raise RuntimeError("OpenAI unavailable")

    def __init__(self):
        self.responses = self._Responses()


class FakeActionSimulator:
    def plan_action(self, scenario_type: str, severity: str):
        return {
            "action_type": "urgent_checkin_support",
            "sla_minutes": 5,
            "human_escalation": True,
            "scenario_type": scenario_type,
            "severity": severity,
        }


class FakeRepository:
    def get_active_scenario_by_slack_identity(self, slack_identity: str):
        assert slack_identity == "U-GUEST-ZHANGLIN"
        return {
            "id": "scenario-001",
            "listing_id": "listing-city-001",
            "booking_id": "booking-001",
            "guest_id": "guest-zhanglin",
            "guest_display_name": "Zhang Lin",
            "slack_identity": slack_identity,
            "listing_title": "Central Line Studio Loft",
            "booking_stage": "pre_check_in",
            "title": "Door code not issued before arrival",
            "stage": "pre_check_in",
            "prompt_examples": ["Can I get the door code now?"],
            "known_facts": ["Booking is paid", "Door code has not been generated"],
            "expected_behavior": "Escalate the access issue immediately.",
            "escalation_required": 1,
        }

    def get_listing_detail(self, listing_id: str):
        assert listing_id == "listing-city-001"
        return {
            "id": listing_id,
            "title": "Central Line Studio Loft",
            "bookings": [
                {
                    "id": "booking-001",
                    "guest_id": "guest-zhanglin",
                    "guest_display_name": "Zhang Lin",
                    "listing_id": listing_id,
                    "room_type_id": "room-city-001-a",
                    "stay_stage": "pre_check_in",
                    "booking_status": "confirmed",
                    "payment_status": "paid",
                    "access_status": "not_shared",
                    "room_type_name": "Studio Queen",
                }
            ],
            "incidents": [
                {
                    "id": "incident-002",
                    "booking_id": "booking-001",
                    "type": "check_in",
                    "severity": "high",
                    "status": "triaged",
                    "detail_summary": "Door code has not been shared before arrival.",
                    "operational_action": "Escalate to support and send the code after verification.",
                    "sla_note": "Immediate handling required.",
                }
            ],
            "room_types": [],
            "policy": {
                "check_in_time": "15:00",
                "check_out_time": "11:00",
                "early_check_in_rule": "Early check-in is available after 13:00 when the room is ready.",
                "cancellation_rule": "Free cancellation until 3 days before arrival.",
                "pet_rule": "Pets are not allowed in this city loft.",
                "breakfast_rule": "Breakfast is not included.",
                "parking_rule": "Street parking is limited and not guaranteed.",
                "invoice_rule": "Invoice can be issued after check-out on request.",
                "deposit_rule": "A 500 RMB deposit is authorized before check-in.",
                "quiet_hours": "22:00-08:00",
            },
        }


def test_scenario_service_resolves_listing_booking_and_action_context():
    service = ScenarioService(
        repository=FakeRepository(),
        action_simulator=FakeActionSimulator(),
    )

    context = service.resolve_context("U-GUEST-ZHANGLIN")

    assert context["guest_name"] == "Zhang Lin"
    assert context["listing_title"] == "Central Line Studio Loft"
    assert context["scenario_title"] == "Door code not issued before arrival"
    assert context["scenario_type"] == "door-code-missing"
    assert context["planned_action"]["action_type"] == "urgent_checkin_support"
    assert "Door code has not been generated" in context["known_facts"]


def test_reply_input_contains_visible_operational_facts():
    payload = build_reply_input(
        guest_name="Zhang Lin",
        listing_title="Central Line Studio Loft",
        scenario_title="Door code not issued before arrival",
        known_facts=["Booking is paid", "Door code has not been generated"],
        planned_action={
            "action_type": "urgent_checkin_support",
            "sla_minutes": 5,
            "human_escalation": True,
        },
    )

    assert "Zhang Lin" in payload
    assert "Central Line Studio Loft" in payload
    assert "Door code has not been generated" in payload
    assert "urgent_checkin_support" in payload


def test_reply_input_includes_incident_summary_when_present():
    payload = build_reply_input(
        guest_name="Zhang Lin",
        listing_title="Central Line Studio Loft",
        scenario_title="Door code not issued before arrival",
        known_facts=["Booking is paid"],
        incident_summary="Guest has arrived and still has no access code.",
    )

    assert "Incident: Guest has arrived and still has no access code." in payload


def test_reply_engine_falls_back_when_openai_call_fails():
    engine = ReplyEngine(
        api_key="test-api-key",
        model="gpt-test",
        client=FakeReplyClient(),
    )
    prompt = build_reply_input(
        guest_name="Zhang Lin",
        listing_title="Central Line Studio Loft",
        scenario_title="Door code not issued before arrival",
        known_facts=["Booking is paid", "Door code has not been generated"],
        planned_action={
            "action_type": "urgent_checkin_support",
            "sla_minutes": 5,
            "human_escalation": True,
        },
    )

    reply = engine.generate_reply(prompt)

    assert "Zhang Lin" in reply
    assert "Central Line Studio Loft" in reply
    assert "urgent check-in support" in reply.lower()
    assert "Door code has not been generated" in reply


def test_repository_returns_scenario_matching_booking_stage(tmp_path):
    db_path = tmp_path / "sandbox.db"
    initialize_database(db_path)
    repository = SandboxRepository(db_path)

    scenario = repository.get_active_scenario_by_slack_identity("U-GUEST-LIHAO")

    assert scenario is not None
    assert scenario["booking_stage"] == "in_stay"
    assert scenario["stage"] == "in_stay"
    assert scenario["title"] == "Guest reports weak Wi-Fi in the work area"


def test_slack_lab_rows_use_the_booking_stage_aligned_scenario(tmp_path):
    db_path = tmp_path / "sandbox.db"
    initialize_database(db_path)
    repository = SandboxRepository(db_path)

    rows = repository.list_slack_lab_rows()
    row = next(item for item in rows if item["slack_identity"] == "U-GUEST-LIHAO")

    assert row["stay_stage"] == "in_stay"
    assert row["scenario_title"] == "Guest reports weak Wi-Fi in the work area"


def test_reply_engine_fallback_preserves_incident_summary():
    engine = ReplyEngine(
        api_key="test-api-key",
        model="gpt-test",
        client=FakeReplyClient(),
    )
    prompt = build_reply_input(
        guest_name="Zhang Lin",
        listing_title="Central Line Studio Loft",
        scenario_title="Door code not issued before arrival",
        known_facts=["Booking is paid"],
        incident_summary="Guest has arrived and still has no access code.",
    )

    reply = engine.generate_reply(prompt)

    assert "Guest has arrived and still has no access code." in reply
