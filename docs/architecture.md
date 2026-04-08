# Homestay Slack Sandbox Architecture

## 1. System Boundary

This project is a demo-first, local-only homestay customer-service sandbox.

It must:

- run as a single Python 3.11 application
- use FastAPI for HTTP routing
- use Jinja2 for server-rendered demo pages
- persist all demo state in SQLite
- use Slack Bolt only for Slack ingress/egress handling
- use the OpenAI Python SDK only behind a dedicated AI service boundary
- simulate operational side effects instead of calling real booking, refund, or compensation systems

It must not:

- connect to real booking platforms
- automate browsers against third-party sites
- write to payment, refund, or settlement systems
- let route handlers call external SDKs directly

Every external integration is therefore an adapter around a local simulation.

## 2. Layering and Dependency Direction

Use a one-way dependency graph:

`routes` -> `services` -> `repositories` -> `database`

and

`routes` -> `services` -> `integrations`

Rules:

- route handlers may assemble view models and return responses
- route handlers must not contain SQL
- repositories must not know about FastAPI, Jinja2, or Slack Bolt
- services must contain business rules, orchestration, and validation that spans tables or integrations
- integrations must be thin wrappers around third-party SDKs
- templates must render data only; they must not fetch data or call services

Circular imports are not allowed. If a feature creates one, the module boundary is wrong.

## 3. Module Responsibilities

`homestay_sandbox/app.py`

- create the FastAPI app
- register middleware, exception handlers, routers, static files, and templates
- perform startup wiring only
- avoid business logic

`homestay_sandbox/config.py`

- load environment variables once
- validate required settings at startup
- expose immutable settings objects
- keep runtime config out of request handlers

`homestay_sandbox/database.py`

- open SQLite connections
- enable `PRAGMA foreign_keys=ON`
- configure WAL mode and busy timeout when possible
- apply migrations and seed loading
- own transaction helpers

`homestay_sandbox/models.py`

- define typed data contracts used across layers
- keep domain shapes separate from database rows where that improves clarity

`homestay_sandbox/repositories.py`

- own all SQL queries and writes
- translate rows to typed objects
- enforce repository-level constraints such as uniqueness lookups and idempotent inserts

`homestay_sandbox/services/scenario_service.py`

- resolve listing, room, guest, booking, incident, and scenario context
- prepare normalized context objects for the UI and AI layers
- keep scenario selection deterministic

`homestay_sandbox/services/reply_engine.py`

- classify the user intent
- gather facts and policies
- call the AI client
- post-process the model output into a stable reply contract
- provide deterministic fallback behavior when AI is unavailable

`homestay_sandbox/services/action_simulator.py`

- convert operational requests into simulated records or state transitions
- never call real external systems
- keep action effects explicit and testable

`homestay_sandbox/services/slack_service.py`

- verify Slack request authenticity
- deduplicate events
- normalize Slack payloads into internal conversation requests
- hand work off to the orchestrator and reply engine

`homestay_sandbox/templates/`

- contain Jinja2 templates for `discover`, `listing_detail`, and `slack_lab`
- consume prepared view models only
- never query the database or call services

`homestay_sandbox/static/`

- contain CSS and minimal client-side helpers only

`tests/`

- contain all behavior tests
- split by layer, not by file type alone

## 4. Directory Structure Constraints

Keep the package shallow and explicit:

- `homestay_sandbox/`
- `homestay_sandbox/services/`
- `homestay_sandbox/templates/`
- `homestay_sandbox/static/`
- `homestay_sandbox/data/`
- `tests/unit/`
- `tests/integration/`
- `tests/e2e/`

Do not introduce additional top-level runtime packages unless a new boundary is justified in writing.

Do not place production code in `tests/`, `docs/`, or ad hoc scripts.

## 5. Configuration Management

All runtime configuration comes from environment variables.

Required settings:

- `SANDBOX_DB_PATH`
- `OPENAI_API_KEY` for AI-enabled flows
- `OPENAI_MODEL`
- `SLACK_BOT_TOKEN` for Slack-enabled flows
- `SLACK_SIGNING_SECRET`
- `LOG_LEVEL`

Rules:

- configuration must be read once, normalized, and validated at startup
- code must not call `os.getenv()` outside the config layer
- missing Slack or OpenAI credentials must fail fast only when the relevant feature is used, not via silent fallback
- secrets must never be written to logs, HTML, or database rows

Feature flags should be expressed as explicit settings, not as implicit behavior based on missing secrets.

## 6. AI Call Boundary

Only `reply_engine` may invoke the OpenAI SDK, and it must do so through a small adapter object or function.

The AI layer must:

- accept structured conversation context, not raw route payloads
- receive listing, booking, guest, policy, and incident facts as explicit fields
- separate prompt assembly from model invocation
- parse model output into a typed response object
- apply timeouts and bounded retries
- emit deterministic fallback output when the SDK call fails

The AI layer must not:

- read the database directly
- inspect Slack payloads directly
- render HTML
- decide on persistence

Model prompts and tool instructions must be versioned in code or files so they can be tested and reviewed.

## 7. Slack Integration Boundary

Slack handling is an ingress/egress boundary, not a business layer.

Slack-specific rules:

- verify Slack signatures and timestamps before doing work
- acknowledge events quickly, then process long-running work asynchronously
- deduplicate by Slack `event_id` or another stable event key
- translate Slack payloads into internal request objects immediately
- keep Slack channel/user IDs out of business logic unless they are part of a mapping table

Slack handlers must not:

- call the AI SDK directly
- render Jinja templates
- contain SQL
- block on slow calls before acknowledging the event

## 8. Template and UI Organization

The product has two UI surfaces:

- the main demo site for listing exploration and scenario inspection
- the Slack Lab page for Slack testing guidance

Template rules:

- `base.html` contains shared shell, metadata, and styling hooks
- `discover.html` focuses on listing discovery and inventory breadth
- `listing_detail.html` is the primary product page and includes overview, rooms, policies, bookings, and scenarios
- `slack_lab.html` explains how to test, what identity to use, and what good output looks like

UI rules:

- scenarios live inside the listing detail page, not on a separate global scenario page
- templates receive precomputed view models only
- templates may use macros and partials, but they must remain presentation-only
- any page that depends on a listing must use the same underlying listing and booking facts as Slack

## 9. Testing Layers

Testing is part of the architecture, not an afterthought.

Use these layers:

- unit tests for pure services, validators, and repository helpers
- repository tests against a temporary SQLite file
- route tests with `fastapi.testclient.TestClient`
- Slack handler tests with signed payload fixtures
- AI adapter tests with mocked SDK responses
- integration tests for end-to-end data flow through the app factory

Test rules:

- tests must use temporary databases or fixtures, never the developer's local demo database
- no default test may reach the network
- every route, service, and integration boundary must have a failing test before implementation
- regression fixes require a test that fails before the fix and passes after the fix

## 10. TDD Rules

TDD is the default development mode for this project.

Required cycle:

1. write the failing test first
2. implement the smallest change that makes the test pass
3. refactor only after the test suite is green

Additional rules:

- keep each test focused on one behavior
- prefer contract tests for route and integration boundaries
- do not add production code without a corresponding test unless the change is purely documentation or formatting
- if a refactor changes behavior, add or update tests before the refactor lands
- do not replace failing tests with looser assertions just to make progress

If a change cannot be described by a test, the change is probably too vague to implement safely.
