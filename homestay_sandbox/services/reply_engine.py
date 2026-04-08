from __future__ import annotations

from typing import Iterable, List, Optional

try:
    from openai import OpenAI
except Exception:  # pragma: no cover - import failure should not crash fallback paths
    OpenAI = None


def build_reply_input(
    guest_name,
    listing_title,
    scenario_title,
    known_facts,
    planned_action=None,
    incident_summary=None,
):
    lines = [
        "Guest: {0}".format(guest_name),
        "Listing: {0}".format(listing_title),
        "Scenario: {0}".format(scenario_title),
        "Known facts:",
    ]
    for fact in known_facts or []:
        lines.append("- {0}".format(fact))
    if incident_summary:
        lines.append("Incident: {0}".format(incident_summary))
    if planned_action:
        lines.extend(
            [
                "Planned action:",
                "- action_type: {0}".format(planned_action.get("action_type")),
                "- sla_minutes: {0}".format(planned_action.get("sla_minutes")),
                "- human_escalation: {0}".format(
                    "yes" if planned_action.get("human_escalation") else "no"
                ),
            ]
        )
    lines.extend(
        [
            "Reply requirements:",
            "- Answer first.",
            "- Ground every statement in the facts above.",
            "- Do not invent unsupported actions.",
        ]
    )
    return "\n".join(lines)


class ReplyEngine:
    def __init__(self, api_key=None, model=None, client=None):
        self.model = model or "gpt-5-mini"
        if client is not None:
            self.client = client
        elif api_key and OpenAI is not None:
            self.client = OpenAI(api_key=api_key)
        else:
            self.client = None

    def generate_reply(self, prompt):
        if self.client is not None:
            try:
                response = self.client.responses.create(
                    model=self.model,
                    input=[
                        {
                            "role": "system",
                            "content": (
                                "You are an official hospitality customer-service agent. "
                                "Ground every reply in provided facts, apologize when needed, "
                                "and do not invent unsupported actions."
                            ),
                        },
                        {"role": "user", "content": prompt},
                    ],
                )
                output_text = getattr(response, "output_text", None)
                if output_text:
                    return output_text.strip()
            except Exception:
                pass
        return self._build_fallback_reply(prompt)

    def _build_fallback_reply(self, prompt):
        parsed = self._parse_prompt(prompt)
        guest_name = parsed.get("guest_name") or "Guest"
        listing_title = parsed.get("listing_title") or "your listing"
        scenario_title = parsed.get("scenario_title") or "the current issue"
        facts = parsed.get("known_facts", [])
        action = parsed.get("planned_action", {})

        reply_parts = [
            "Hello {0}, I have checked the context for {1}.".format(guest_name, listing_title),
            "The current issue is {0}.".format(scenario_title),
        ]
        if parsed.get("incident_summary"):
            reply_parts.append("Incident details: {0}.".format(parsed["incident_summary"]))
        if action.get("action_type") == "urgent_checkin_support":
            reply_parts.append(
                "I have escalated this to urgent check-in support and will keep you updated within 5 minutes."
            )
        elif action.get("action_type") == "housekeeping_followup":
            reply_parts.append(
                "I have created a housekeeping follow-up and will share an update within 15 minutes."
            )
        elif action.get("action_type"):
            reply_parts.append("I have started {0}.".format(action["action_type"].replace("_", " ")))

        if facts:
            reply_parts.append("Visible facts: {0}.".format("; ".join(facts)))

        return " ".join(reply_parts)

    def _parse_prompt(self, prompt):
        guest_name = None
        listing_title = None
        scenario_title = None
        known_facts = []
        planned_action = {}
        incident_summary = None
        in_known_facts = False
        in_planned_action = False

        for raw_line in str(prompt).splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith("Guest: "):
                guest_name = line[len("Guest: ") :]
                in_known_facts = False
                in_planned_action = False
                continue
            if line.startswith("Listing: "):
                listing_title = line[len("Listing: ") :]
                in_known_facts = False
                in_planned_action = False
                continue
            if line.startswith("Scenario: "):
                scenario_title = line[len("Scenario: ") :]
                in_known_facts = False
                in_planned_action = False
                continue
            if line == "Known facts:":
                in_known_facts = True
                in_planned_action = False
                continue
            if line == "Planned action:":
                in_known_facts = False
                in_planned_action = True
                continue
            if line.startswith("Incident: "):
                incident_summary = line[len("Incident: ") :]
                in_known_facts = False
                in_planned_action = False
                continue
            if line == "Reply requirements:":
                in_known_facts = False
                in_planned_action = False
                continue

            if in_known_facts and line.startswith("- "):
                known_facts.append(line[2:])
                continue
            if in_planned_action and line.startswith("- "):
                key, value = self._split_action_line(line[2:])
                planned_action[key] = value

        if "human_escalation" in planned_action:
            planned_action["human_escalation"] = planned_action["human_escalation"].lower() == "yes"
        if "sla_minutes" in planned_action:
            try:
                planned_action["sla_minutes"] = int(planned_action["sla_minutes"])
            except ValueError:
                pass

        return {
            "guest_name": guest_name,
            "listing_title": listing_title,
            "scenario_title": scenario_title,
            "known_facts": known_facts,
            "planned_action": planned_action,
            "incident_summary": incident_summary,
        }

    def _split_action_line(self, text):
        if ": " not in text:
            return text, ""
        key, value = text.split(": ", 1)
        return key.strip(), value.strip()
