# Homestay Slack Sandbox Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local demo-first homestay customer-service sandbox with a polished web experience, scenario-driven fake platform data, AI-powered reply generation, and a separate Slack testing flow.

**Architecture:** Use a single Python application with FastAPI for HTTP routes, Jinja templates for the demo UI, SQLite for structured local data, and Slack Bolt for inbound Slack events. Keep data access, scenario resolution, AI reply generation, and simulated action handling in separate modules so the bot can ground replies in visible facts instead of prompt-only memory.

**Tech Stack:** Python 3.11+, FastAPI, Uvicorn, Jinja2, Slack Bolt, OpenAI Python SDK, SQLite, pytest

---

## Project Rules

These documents are part of the implementation contract and must be written before feature work begins:

- `docs/architecture.md`
- `docs/database-schema.md`
- `docs/api-standards.md`

All implementation tasks in this plan must follow those documents once they exist.

TDD is mandatory for this project:

- write the failing test first
- run the test and confirm failure
- write the minimal implementation
- rerun tests and confirm pass
- refactor only after green tests

No feature work should skip the failing-test step unless the task is purely static documentation.

## File Structure

Planned files and responsibilities:

- Create: `docs/architecture.md`
- Create: `docs/database-schema.md`
- Create: `docs/api-standards.md`
- Create: `homestay_sandbox/__init__.py`
- Create: `homestay_sandbox/config.py`
- Create: `homestay_sandbox/app.py`
- Create: `homestay_sandbox/database.py`
- Create: `homestay_sandbox/models.py`
- Create: `homestay_sandbox/api_models.py`
- Create: `homestay_sandbox/repositories.py`
- Create: `homestay_sandbox/routers/html.py`
- Create: `homestay_sandbox/routers/api_v1.py`
- Create: `homestay_sandbox/services/scenario_service.py`
- Create: `homestay_sandbox/services/action_simulator.py`
- Create: `homestay_sandbox/services/reply_engine.py`
- Create: `homestay_sandbox/services/slack_service.py`
- Create: `homestay_sandbox/services/trace.py`
- Create: `homestay_sandbox/templates/base.html`
- Create: `homestay_sandbox/templates/discover.html`
- Create: `homestay_sandbox/templates/listing_detail.html`
- Create: `homestay_sandbox/templates/slack_lab.html`
- Create: `homestay_sandbox/static/styles.css`
- Create: `homestay_sandbox/migrations/0001_initial.sql`
- Create: `homestay_sandbox/data/seed_listings.json`
- Create: `homestay_sandbox/data/seed_guests.json`
- Create: `homestay_sandbox/data/seed_bookings.json`
- Create: `homestay_sandbox/data/seed_incidents.json`
- Create: `homestay_sandbox/data/seed_scenarios.json`
- Create: `tests/test_repository_seed.py`
- Create: `tests/test_web_routes.py`
- Create: `tests/test_reply_engine.py`
- Create: `tests/test_slack_service.py`
- Create: `tests/test_action_simulator.py`
- Create: `pyproject.toml`
- Create: `README.md`
- Modify: `.gitignore`

Keep responsibilities strict:

- `database.py` owns schema setup and SQLite connections only
- `api_models.py` owns public request and response contracts only
- `repositories.py` reads and writes structured data only
- `routers/html.py` owns HTML page routes only
- `routers/api_v1.py` owns `/api/v1` JSON routes only
- `scenario_service.py` resolves guest, booking, listing, and incident context
- `reply_engine.py` owns intent selection, fact assembly, and LLM calls
- `action_simulator.py` maps serious issues to simulated actions
- `slack_service.py` translates Slack payloads into orchestrated bot responses
- `trace.py` owns trace ID generation and propagation only
- `app.py` wires routes and startup only

### Task 0: Establish Project Engineering Standards

**Files:**
- Create: `docs/architecture.md`
- Create: `docs/database-schema.md`
- Create: `docs/api-standards.md`

- [ ] **Step 1: Write `docs/architecture.md`**

Document:

- module boundaries
- dependency direction
- configuration rules
- HTML route vs service layer separation
- Slack integration boundary
- AI integration boundary
- test layering
- mandatory TDD workflow

- [ ] **Step 2: Write `docs/database-schema.md`**

Document:

- SQLite schema shape
- required tables and key fields
- foreign key rules
- indexing rules
- status field rules
- audit field rules
- seed data rules
- migration strategy

- [ ] **Step 3: Write `docs/api-standards.md`**

Document:

- FastAPI route naming
- HTML route vs JSON route responsibilities
- request and response model conventions
- validation rules
- error response format
- Slack webhook handling rules
- AI service wrapper rules
- API-level test requirements
- mandatory TDD workflow

- [ ] **Step 4: Review the 3 docs against the implementation plan**

Check:

- file boundaries do not conflict with architecture
- planned schema matches database conventions
- route structure matches API standards
- migration strategy includes `migrations/` files and `PRAGMA user_version`
- JSON endpoints use a consistent error envelope and `X-Trace-Id`
- Slack event handling includes deduplication and replay-safe processing

- [ ] **Step 5: Commit**

```bash
git add docs/architecture.md docs/database-schema.md docs/api-standards.md docs/superpowers/plans/2026-04-08-homestay-slack-sandbox-implementation.md
git commit -m "docs: define sandbox engineering standards"
```

### Task 1: Bootstrap The App Skeleton

**Files:**
- Create: `pyproject.toml`
- Create: `homestay_sandbox/__init__.py`
- Create: `homestay_sandbox/config.py`
- Create: `homestay_sandbox/app.py`
- Modify: `.gitignore`
- Test: `tests/test_web_routes.py`

- [ ] **Step 1: Write the failing route smoke test**

```python
from fastapi.testclient import TestClient

from homestay_sandbox.app import create_app


def test_discover_route_returns_success():
    client = TestClient(create_app())

    response = client.get("/discover")

    assert response.status_code == 200
    assert "Homestay Support Sandbox" in response.text
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_web_routes.py::test_discover_route_returns_success -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'homestay_sandbox'`

- [ ] **Step 3: Write the minimal package and app bootstrap**

```toml
[project]
name = "homestay-slack-sandbox"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
  "fastapi>=0.115,<1.0",
  "uvicorn>=0.30,<1.0",
  "jinja2>=3.1,<4.0",
  "slack-bolt>=1.21,<2.0",
  "openai>=1.75,<2.0",
]

[project.optional-dependencies]
dev = [
  "pytest>=8.0,<9.0",
]
```

```python
# homestay_sandbox/config.py
from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    app_name: str = "Homestay Support Sandbox"
    database_path: str = os.getenv("SANDBOX_DB_PATH", "homestay_sandbox.db")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-5-mini")
    slack_bot_token: str = os.getenv("SLACK_BOT_TOKEN", "")
    slack_signing_secret: str = os.getenv("SLACK_SIGNING_SECRET", "")


def get_settings() -> Settings:
    return Settings()
```

```python
# homestay_sandbox/app.py
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from homestay_sandbox.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name)

    @app.get("/discover", response_class=HTMLResponse)
    def discover() -> str:
        return "<html><body><h1>Homestay Support Sandbox</h1></body></html>"

    return app
```

```gitignore
.worktrees/
.venv/
__pycache__/
.pytest_cache/
homestay_sandbox.db
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_web_routes.py::test_discover_route_returns_success -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml .gitignore homestay_sandbox/__init__.py homestay_sandbox/config.py homestay_sandbox/app.py tests/test_web_routes.py
git commit -m "feat: bootstrap homestay sandbox app"
```

### Task 2: Add Seeded Demo Data And Repository Layer

**Files:**
- Create: `homestay_sandbox/database.py`
- Create: `homestay_sandbox/models.py`
- Create: `homestay_sandbox/repositories.py`
- Create: `homestay_sandbox/data/seed_listings.json`
- Create: `homestay_sandbox/data/seed_guests.json`
- Create: `homestay_sandbox/data/seed_bookings.json`
- Create: `homestay_sandbox/data/seed_incidents.json`
- Create: `homestay_sandbox/data/seed_scenarios.json`
- Test: `tests/test_repository_seed.py`

- [ ] **Step 1: Write the failing repository test**

```python
from homestay_sandbox.database import initialize_database
from homestay_sandbox.repositories import SandboxRepository


def test_seeded_repository_returns_mixed_style_listings(tmp_path):
    db_path = tmp_path / "sandbox.db"
    initialize_database(db_path)
    repository = SandboxRepository(db_path)

    listings = repository.list_listings()

    assert len(listings) >= 6
    assert any(listing["category"] == "city-short-stay" for listing in listings)
    assert any(listing["category"] == "scenic-retreat" for listing in listings)
    assert any(listing["category"] == "family-suite" for listing in listings)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_repository_seed.py::test_seeded_repository_returns_mixed_style_listings -v`
Expected: FAIL with `ImportError` or `AttributeError` for missing database and repository functions

- [ ] **Step 3: Create schema, seed loader, and repository**

```python
# homestay_sandbox/database.py
from __future__ import annotations

import json
import sqlite3
from pathlib import Path


def connect(db_path: Path | str) -> sqlite3.Connection:
    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database(db_path: Path | str) -> None:
    connection = connect(db_path)
    cursor = connection.cursor()
    cursor.executescript(
        """
        CREATE TABLE IF NOT EXISTS listings (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            city TEXT NOT NULL,
            district TEXT NOT NULL,
            summary TEXT NOT NULL,
            cover_image TEXT NOT NULL,
            tags_json TEXT NOT NULL
        );
        """
    )
    connection.commit()
    seed_listings(connection)
    connection.close()


def seed_listings(connection: sqlite3.Connection) -> None:
    seed_path = Path(__file__).parent / "data" / "seed_listings.json"
    records = json.loads(seed_path.read_text())
    connection.executemany(
        """
        INSERT OR REPLACE INTO listings
        (id, title, category, city, district, summary, cover_image, tags_json)
        VALUES (:id, :title, :category, :city, :district, :summary, :cover_image, json(:tags_json))
        """,
        [{**record, "tags_json": json.dumps(record["tags"])} for record in records],
    )
    connection.commit()
```

```python
# homestay_sandbox/repositories.py
from __future__ import annotations

import json
from pathlib import Path

from homestay_sandbox.database import connect


class SandboxRepository:
    def __init__(self, db_path: Path | str):
        self.db_path = db_path

    def list_listings(self) -> list[dict]:
        with connect(self.db_path) as connection:
            rows = connection.execute(
                "SELECT id, title, category, city, district, summary, cover_image, tags_json FROM listings ORDER BY title"
            ).fetchall()
        return [
            {
                "id": row["id"],
                "title": row["title"],
                "category": row["category"],
                "city": row["city"],
                "district": row["district"],
                "summary": row["summary"],
                "cover_image": row["cover_image"],
                "tags": json.loads(row["tags_json"]),
            }
            for row in rows
        ]
```

```json
[
  {
    "id": "listing-city-001",
    "title": "Central Line Studio Loft",
    "category": "city-short-stay",
    "city": "Shanghai",
    "district": "Jing'an",
    "summary": "Compact city apartment near metro and business districts.",
    "cover_image": "/static/city-loft.jpg",
    "tags": ["City Stay", "Metro Access", "Business Trip"]
  },
  {
    "id": "listing-scenic-001",
    "title": "Lakeview Pine Retreat",
    "category": "scenic-retreat",
    "city": "Hangzhou",
    "district": "Xihu",
    "summary": "Quiet retreat near the lake with mountain-view rooms.",
    "cover_image": "/static/lake-retreat.jpg",
    "tags": ["Scenic Retreat", "Quiet Hours", "Lake View"]
  },
  {
    "id": "listing-family-001",
    "title": "Sunny Family Garden Suite",
    "category": "family-suite",
    "city": "Suzhou",
    "district": "Gusu",
    "summary": "Family-ready suite with extra bedding and child-friendly setup.",
    "cover_image": "/static/family-suite.jpg",
    "tags": ["Family Friendly", "Extra Bedding", "Parking"]
  }
]
```

Complete the seed set to exactly 7 listings total:

- 3 `city-short-stay`
- 2 `scenic-retreat`
- 2 `family-suite`

Also create:

- 7 guest records in `seed_guests.json`
- 7 booking records in `seed_bookings.json`
- 10 incident records in `seed_incidents.json`
- 15 scenario records in `seed_scenarios.json`

Ensure every listing has at least 2 scenarios and every Slack test identity maps to exactly 1 active booking.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_repository_seed.py::test_seeded_repository_returns_mixed_style_listings -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add homestay_sandbox/database.py homestay_sandbox/models.py homestay_sandbox/repositories.py homestay_sandbox/data/seed_listings.json homestay_sandbox/data/seed_guests.json homestay_sandbox/data/seed_bookings.json homestay_sandbox/data/seed_incidents.json homestay_sandbox/data/seed_scenarios.json tests/test_repository_seed.py
git commit -m "feat: add seeded homestay sandbox data"
```

### Task 3: Build The Demo Web Experience

**Files:**
- Modify: `homestay_sandbox/app.py`
- Create: `homestay_sandbox/templates/base.html`
- Create: `homestay_sandbox/templates/discover.html`
- Create: `homestay_sandbox/templates/listing_detail.html`
- Create: `homestay_sandbox/templates/slack_lab.html`
- Create: `homestay_sandbox/static/styles.css`
- Test: `tests/test_web_routes.py`

- [ ] **Step 1: Extend the failing route tests**

```python
from fastapi.testclient import TestClient

from homestay_sandbox.app import create_app


def test_listing_detail_shows_scenario_scripts():
    client = TestClient(create_app())

    response = client.get("/listing/listing-city-001")

    assert response.status_code == 200
    assert "Scenario Scripts" in response.text
    assert "Door code not issued before arrival" in response.text


def test_slack_lab_is_available_on_separate_route():
    client = TestClient(create_app())

    response = client.get("/slack-lab")

    assert response.status_code == 200
    assert "Slack Testing Guide" in response.text
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_web_routes.py -v`
Expected: FAIL with `404 != 200` for `/listing/listing-city-001` and `/slack-lab`

- [ ] **Step 3: Implement templated discover, listing, and Slack Lab pages**

```python
# homestay_sandbox/app.py
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from homestay_sandbox.config import get_settings
from homestay_sandbox.database import initialize_database
from homestay_sandbox.repositories import SandboxRepository


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name)
    templates = Jinja2Templates(directory="homestay_sandbox/templates")
    repository = SandboxRepository(settings.database_path)

    initialize_database(settings.database_path)
    app.mount("/static", StaticFiles(directory="homestay_sandbox/static"), name="static")

    @app.get("/discover", response_class=HTMLResponse)
    def discover(request: Request):
        return templates.TemplateResponse(
            request,
            "discover.html",
            {"app_name": settings.app_name, "listings": repository.list_listings()},
        )

    @app.get("/listing/{listing_id}", response_class=HTMLResponse)
    def listing_detail(request: Request, listing_id: str):
        listing = repository.get_listing_detail(listing_id)
        if listing is None:
            raise HTTPException(status_code=404, detail="Listing not found")
        return templates.TemplateResponse(request, "listing_detail.html", listing)

    @app.get("/slack-lab", response_class=HTMLResponse)
    def slack_lab(request: Request):
        return templates.TemplateResponse(
            request,
            "slack_lab.html",
            {"request": request, "guest_scenarios": repository.list_slack_lab_rows()},
        )

    return app
```

```html
<!-- homestay_sandbox/templates/listing_detail.html -->
{% extends "base.html" %}
{% block content %}
<section class="listing-hero">
  <h1>{{ title }}</h1>
  <p>{{ summary }}</p>
</section>
<nav class="detail-tabs">
  <a>Overview</a>
  <a>Rooms & Pricing</a>
  <a>Policies</a>
  <a>Test Bookings</a>
  <a>Scenario Scripts</a>
</nav>
<section id="scenario-scripts">
  <h2>Scenario Scripts</h2>
  {% for scenario in scenarios %}
  <article class="scenario-card">
    <h3>{{ scenario.title }}</h3>
    <p>{{ scenario.stage }}</p>
    <ul>
      {% for prompt in scenario.prompt_examples %}
      <li>{{ prompt }}</li>
      {% endfor %}
    </ul>
  </article>
  {% endfor %}
</section>
{% endblock %}
```

```html
<!-- homestay_sandbox/templates/slack_lab.html -->
{% extends "base.html" %}
{% block content %}
<section class="slack-lab">
  <h1>Slack Testing Guide</h1>
  {% for row in guest_scenarios %}
  <article class="lab-card">
    <h2>{{ row.guest_name }}</h2>
    <p>{{ row.listing_title }} / {{ row.scenario_title }}</p>
  </article>
  {% endfor %}
</section>
{% endblock %}
```

Write `styles.css` with a demo-first visual direction: warm neutrals, editorial typography, card-based listing gallery, and a visibly distinct Slack Lab layout.

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_web_routes.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add homestay_sandbox/app.py homestay_sandbox/templates/base.html homestay_sandbox/templates/discover.html homestay_sandbox/templates/listing_detail.html homestay_sandbox/templates/slack_lab.html homestay_sandbox/static/styles.css tests/test_web_routes.py
git commit -m "feat: add homestay demo web routes"
```

### Task 4: Implement Scenario Resolution, Action Simulation, And AI Reply Generation

**Files:**
- Create: `homestay_sandbox/services/scenario_service.py`
- Create: `homestay_sandbox/services/action_simulator.py`
- Create: `homestay_sandbox/services/reply_engine.py`
- Test: `tests/test_action_simulator.py`
- Test: `tests/test_reply_engine.py`

- [ ] **Step 1: Write the failing action and reply tests**

```python
from homestay_sandbox.services.action_simulator import ActionSimulator
from homestay_sandbox.services.reply_engine import build_reply_input


def test_cleanliness_incident_creates_housekeeping_action():
    simulator = ActionSimulator()

    action = simulator.plan_action(
        scenario_type="cleanliness-complaint",
        severity="high",
    )

    assert action["action_type"] == "housekeeping_followup"
    assert action["sla_minutes"] == 15


def test_reply_input_contains_visible_operational_facts():
    payload = build_reply_input(
        guest_name="Zhang Lin",
        listing_title="Central Line Studio Loft",
        scenario_title="Door code not issued before arrival",
        known_facts=["Booking is paid", "Door code has not been generated"],
    )

    assert "Zhang Lin" in payload
    assert "Door code has not been generated" in payload
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_action_simulator.py tests/test_reply_engine.py -v`
Expected: FAIL with missing modules or functions

- [ ] **Step 3: Implement scenario service, simulator, and reply engine**

```python
# homestay_sandbox/services/action_simulator.py
class ActionSimulator:
    def plan_action(self, scenario_type: str, severity: str) -> dict:
        if scenario_type == "cleanliness-complaint":
            return {
                "action_type": "housekeeping_followup",
                "sla_minutes": 15,
                "human_escalation": False,
            }
        if scenario_type in {"door-code-missing", "unable-to-enter-property"}:
            return {
                "action_type": "urgent_checkin_support",
                "sla_minutes": 5,
                "human_escalation": True,
            }
        return {
            "action_type": "manual_review",
            "sla_minutes": 30,
            "human_escalation": True,
        }
```

```python
# homestay_sandbox/services/reply_engine.py
from __future__ import annotations

from openai import OpenAI


def build_reply_input(
    guest_name: str,
    listing_title: str,
    scenario_title: str,
    known_facts: list[str],
) -> str:
    facts = "\n".join(f"- {fact}" for fact in known_facts)
    return (
        f"Guest: {guest_name}\n"
        f"Listing: {listing_title}\n"
        f"Scenario: {scenario_title}\n"
        f"Known facts:\n{facts}\n"
    )


class ReplyEngine:
    def __init__(self, api_key: str, model: str):
        self.client = OpenAI(api_key=api_key)
        self.model = model

    def generate_reply(self, prompt: str) -> str:
        response = self.client.responses.create(
            model=self.model,
            input=[
                {
                    "role": "system",
                    "content": "You are an official hospitality customer-service agent. Ground every reply in provided facts, apologize when needed, and do not invent unsupported actions.",
                },
                {"role": "user", "content": prompt},
            ],
        )
        return response.output_text.strip()
```

```python
# homestay_sandbox/services/scenario_service.py
class ScenarioService:
    def __init__(self, repository, action_simulator):
        self.repository = repository
        self.action_simulator = action_simulator

    def resolve_context(self, slack_identity: str) -> dict:
        scenario = self.repository.get_active_scenario_by_slack_identity(slack_identity)
        action = self.action_simulator.plan_action(
            scenario["scenario_type"], scenario["severity"]
        )
        return {**scenario, "planned_action": action}
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_action_simulator.py tests/test_reply_engine.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add homestay_sandbox/services/scenario_service.py homestay_sandbox/services/action_simulator.py homestay_sandbox/services/reply_engine.py tests/test_action_simulator.py tests/test_reply_engine.py
git commit -m "feat: add scenario resolution and ai reply engine"
```

### Task 5: Wire Slack Events Into The Sandbox Flow

**Files:**
- Create: `homestay_sandbox/services/slack_service.py`
- Modify: `homestay_sandbox/app.py`
- Test: `tests/test_slack_service.py`

- [ ] **Step 1: Write the failing Slack service test**

```python
from homestay_sandbox.services.slack_service import SlackMessageHandler


class FakeReplyEngine:
    def generate_reply(self, prompt: str) -> str:
        return "Hello, I have confirmed your booking and escalated urgent check-in support."


class FakeScenarioService:
    def resolve_context(self, slack_identity: str) -> dict:
        return {
            "guest_name": "Zhang Lin",
            "listing_title": "Central Line Studio Loft",
            "scenario_title": "Door code not issued before arrival",
            "known_facts": ["Booking is paid", "Door code has not been generated"],
        }


def test_slack_message_handler_returns_grounded_reply():
    handler = SlackMessageHandler(
        scenario_service=FakeScenarioService(),
        reply_engine=FakeReplyEngine(),
    )

    reply = handler.handle_message(slack_identity="guest-zhanglin", text="I still have no code")

    assert "booking" in reply.lower()
    assert "urgent" in reply.lower()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_slack_service.py::test_slack_message_handler_returns_grounded_reply -v`
Expected: FAIL with missing module or class

- [ ] **Step 3: Implement Slack message handling and route wiring**

```python
# homestay_sandbox/services/slack_service.py
from homestay_sandbox.services.reply_engine import build_reply_input


class SlackMessageHandler:
    def __init__(self, scenario_service, reply_engine):
        self.scenario_service = scenario_service
        self.reply_engine = reply_engine

    def handle_message(self, slack_identity: str, text: str) -> str:
        context = self.scenario_service.resolve_context(slack_identity)
        prompt = build_reply_input(
            guest_name=context["guest_name"],
            listing_title=context["listing_title"],
            scenario_title=context["scenario_title"],
            known_facts=context["known_facts"] + [f"Guest message: {text}"],
        )
        return self.reply_engine.generate_reply(prompt)
```

```python
# homestay_sandbox/app.py
from slack_bolt import App as SlackApp
from slack_bolt.adapter.fastapi import SlackRequestHandler


def mount_slack(app: FastAPI, settings, scenario_service, reply_engine) -> None:
    if not settings.slack_bot_token or not settings.slack_signing_secret:
        return

    slack_app = SlackApp(
        token=settings.slack_bot_token,
        signing_secret=settings.slack_signing_secret,
    )
    handler = SlackMessageHandler(scenario_service=scenario_service, reply_engine=reply_engine)
    slack_handler = SlackRequestHandler(slack_app)

    @slack_app.event("message")
    def handle_message_events(body, say):
        event = body["event"]
        reply = handler.handle_message(
            slack_identity=event.get("user", ""),
            text=event.get("text", ""),
        )
        say(reply)

    @app.post("/slack/events")
    async def slack_events(request: Request):
        return await slack_handler.handle(request)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_slack_service.py::test_slack_message_handler_returns_grounded_reply -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add homestay_sandbox/services/slack_service.py homestay_sandbox/app.py tests/test_slack_service.py
git commit -m "feat: connect slack messages to sandbox flow"
```

### Task 6: Finish Integration, Docs, And Verification

**Files:**
- Modify: `README.md`
- Modify: `homestay_sandbox/app.py`
- Modify: `tests/test_web_routes.py`
- Modify: `tests/test_reply_engine.py`
- Test: full suite

- [ ] **Step 1: Write the missing integration tests**

```python
def test_listing_detail_contains_test_bookings_and_policies():
    client = TestClient(create_app())

    response = client.get("/listing/listing-family-001")

    assert response.status_code == 200
    assert "Test Bookings" in response.text
    assert "Policies" in response.text


def test_slack_lab_shows_recommended_prompts():
    client = TestClient(create_app())

    response = client.get("/slack-lab")

    assert response.status_code == 200
    assert "Recommended prompts" in response.text
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_web_routes.py -v`
Expected: FAIL until templates surface policy, booking, and prompt guidance sections

- [ ] **Step 3: Complete polish and usage docs**

```markdown
# README.md

## Run locally

1. `python -m venv .venv`
2. `source .venv/bin/activate`
3. `pip install -e .[dev]`
4. `uvicorn homestay_sandbox.app:create_app --factory --reload`

## Routes

- `/discover` for the main demo experience
- `/listing/<id>` for listing details and scenario scripts
- `/slack-lab` for Slack testing guidance

## Environment

- `OPENAI_API_KEY`
- `OPENAI_MODEL`
- `SLACK_BOT_TOKEN`
- `SLACK_SIGNING_SECRET`
```

Add a startup path in `app.py` that initializes the database once and ensures `/discover` is the documented landing page.

- [ ] **Step 4: Run the full test suite**

Run: `pytest -v`
Expected: PASS for repository, web, action, reply, and Slack service tests

- [ ] **Step 5: Smoke-test the app manually**

Run: `uvicorn homestay_sandbox.app:create_app --factory --reload`
Expected:
- `/discover` renders the mixed-style listing gallery
- `/listing/listing-city-001` shows scenario scripts inside the listing detail page
- `/slack-lab` renders as a separate testing URL

- [ ] **Step 6: Commit**

```bash
git add README.md homestay_sandbox/app.py tests/test_web_routes.py tests/test_reply_engine.py
git commit -m "feat: finish homestay slack sandbox integration"
```

## Self-Review

Spec coverage check:

- mixed-style listing inventory -> Task 2
- listing-centered scenario scripts -> Task 3
- separate `/slack-lab` route -> Task 3
- official customer-service AI replies -> Task 4
- simulated operational actions -> Task 4
- Slack conversational testing flow -> Task 5
- docs and final verification -> Task 6

Placeholder scan:

- no `TODO`, `TBD`, or deferred implementation text remains in task steps
- all commands name exact files and exact test targets

Type consistency check:

- `SandboxRepository` is the only data access entry point
- `ScenarioService.resolve_context()` feeds `SlackMessageHandler.handle_message()`
- `build_reply_input()` is shared by tests and Slack flow
