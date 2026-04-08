from __future__ import annotations

from typing import Dict


class ActionSimulator:
    _ACTION_RULES = {
        "cleanliness-complaint": {
            "action_type": "housekeeping_followup",
            "sla_minutes": 15,
            "human_escalation": False,
        },
        "cleaning": {
            "action_type": "housekeeping_followup",
            "sla_minutes": 15,
            "human_escalation": False,
        },
        "door-code-missing": {
            "action_type": "urgent_checkin_support",
            "sla_minutes": 5,
            "human_escalation": True,
        },
        "unable-to-enter-property": {
            "action_type": "urgent_checkin_support",
            "sla_minutes": 5,
            "human_escalation": True,
        },
        "lockout": {
            "action_type": "urgent_checkin_support",
            "sla_minutes": 5,
            "human_escalation": True,
        },
    }

    def plan_action(self, scenario_type, severity):
        normalized_type = self._normalize(scenario_type)
        normalized_severity = self._normalize(severity)

        action = dict(
            self._ACTION_RULES.get(
                normalized_type,
                {
                    "action_type": "manual_review",
                    "sla_minutes": 30,
                    "human_escalation": True,
                },
            )
        )

        if normalized_severity == "urgent" and action["sla_minutes"] > 5:
            action["sla_minutes"] = 5
        elif normalized_severity == "high" and action["sla_minutes"] > 15:
            action["sla_minutes"] = 15

        action["scenario_type"] = normalized_type
        action["severity"] = normalized_severity
        return action

    def _normalize(self, value):
        if value is None:
            return ""
        return str(value).strip().lower().replace("_", "-")
