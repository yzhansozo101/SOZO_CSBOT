from homestay_sandbox.services.action_simulator import ActionSimulator


def test_cleanliness_incident_creates_housekeeping_followup():
    simulator = ActionSimulator()

    action = simulator.plan_action(
        scenario_type="cleanliness-complaint",
        severity="high",
    )

    assert action["action_type"] == "housekeeping_followup"
    assert action["sla_minutes"] == 15
    assert action["human_escalation"] is False
