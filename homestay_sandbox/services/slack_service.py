from __future__ import annotations

from threading import Lock
from typing import Optional

from homestay_sandbox.services.reply_engine import build_reply_input


class SlackMessageHandler:
    fallback_message = (
        "Sorry, I couldn't process that Slack message right now. Please try again later."
    )

    def __init__(self, scenario_service, reply_engine, dedupe_store=None, fallback_message=None):
        self.scenario_service = scenario_service
        self.reply_engine = reply_engine
        self._dedupe_store = dedupe_store if dedupe_store is not None else set()
        self._dedupe_lock = Lock()
        if fallback_message:
            self.fallback_message = fallback_message

    def handle_message(self, slack_identity: str, text: str) -> str:
        context = self.scenario_service.resolve_context(slack_identity)
        prompt = build_reply_input(
            guest_name=context["guest_name"],
            listing_title=context["listing_title"],
            scenario_title=context["scenario_title"],
            known_facts=list(context.get("known_facts", [])) + [f"Guest message: {text}"],
            planned_action=context.get("planned_action"),
            incident_summary=self._incident_summary(context.get("incident")),
        )
        return self.reply_engine.generate_reply(prompt)

    def handle_event(self, slack_identity: str, text: str, event_key: Optional[str] = None):
        if self._is_duplicate(event_key):
            return None

        try:
            return self.handle_message(slack_identity=slack_identity, text=text)
        except Exception:
            return self.fallback_message

    def _is_duplicate(self, event_key):
        if not event_key:
            return False

        normalized_key = str(event_key).strip()
        if not normalized_key:
            return False

        with self._dedupe_lock:
            if normalized_key in self._dedupe_store:
                return True
            self._dedupe_store.add(normalized_key)
            return False

    def _incident_summary(self, incident):
        if not incident:
            return None
        return incident.get("detail_summary") or incident.get("summary")
