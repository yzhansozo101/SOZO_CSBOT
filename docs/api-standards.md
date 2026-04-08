# Homestay Slack Sandbox API Standards

## 1. Scope

These standards apply to:

- FastAPI HTML page routes
- FastAPI JSON API routes
- Slack event and command handling
- AI service boundaries exposed through HTTP or internal service calls

They do not cover presentation styling, which belongs in templates and static assets.

## 2. Route Partitioning

Keep web pages and JSON APIs separate.

### HTML Routes

Use HTML routes for server-rendered pages:

- `GET /`
- `GET /discover`
- `GET /listing/{listing_id}`
- `GET /slack-lab`

Rules:

- HTML routes render Jinja2 templates
- HTML routes may redirect or return `404`/`500` pages, but they must not return ad hoc JSON
- HTML routes should be the only place where templates are rendered

### JSON API Routes

Use a dedicated `/api/v1` prefix for JSON contracts.

Recommended patterns:

- `GET /api/v1/listings`
- `GET /api/v1/listings/{listing_id}`
- `GET /api/v1/listings/{listing_id}/rooms`
- `GET /api/v1/listings/{listing_id}/scenarios`
- `GET /api/v1/bookings/{booking_id}`
- `GET /api/v1/incidents/{incident_id}`

Rules:

- JSON routes return typed models, not raw dicts
- JSON routes must not render templates
- JSON routes must not share path names with HTML routes without an explicit prefix distinction

### Slack Routes

Use dedicated Slack endpoints:

- `POST /slack/events`
- `POST /slack/commands` if commands are added later

Slack routes are integration endpoints, not public APIs.

## 3. Request and Response Model Naming

Use explicit model names that describe direction and payload shape.

Conventions:

- request models end with `Request`
- response models end with `Response`
- list item models end with `Item`
- detail models end with `Detail`
- shared cross-layer contexts end with `Context` or `Envelope`

Examples:

- `ListListingsResponse`
- `ListingDetailResponse`
- `CreateScenarioRequest`
- `SlackEventEnvelope`
- `ConversationContext`

Rules:

- use Pydantic models for all public API payloads
- do not expose bare database rows outside the repository layer
- do not return anonymous nested dicts from route handlers when a named model is possible
- keep Python field names in `snake_case`

If an external contract requires a different field shape, use explicit aliases at the boundary only.

## 4. Validation Rules

Validation happens in two places:

- request parsing at the route boundary
- business validation in the service layer

Route-level validation:

- required fields must be declared in the Pydantic model
- string fields must be stripped and rejected if empty when emptiness is invalid
- IDs must be URL-safe strings
- dates must use ISO `YYYY-MM-DD`
- money fields must be integers in minor units
- enum-like values must be constrained to the allowed vocabulary

Service-level validation:

- booking date ranges must be consistent
- a scenario booking, guest, and listing must refer to compatible rows
- idempotent operations must reject conflicting payloads for the same key

Invalid input should fail with a deterministic error code and trace id.

## 5. Error Response Format

All JSON API errors must use the same envelope:

```json
{
  "error": {
    "code": "validation_error",
    "message": "stay_end_date must be after stay_start_date",
    "details": {
      "field": "stay_end_date"
    },
    "trace_id": "01J..."
  }
}
```

Rules:

- `code` is stable, lowercase snake_case
- `message` is human-readable and safe to expose
- `details` is optional and must stay machine-readable
- `trace_id` is always present

Recommended error codes:

- `validation_error`
- `not_found`
- `conflict`
- `unauthorized`
- `forbidden`
- `rate_limited`
- `upstream_unavailable`
- `slack_signature_invalid`
- `ai_unavailable`

HTML routes should render a user-friendly error page and still log the same `trace_id`.

## 6. Idempotency

Side-effecting operations must be idempotent by design.

Rules:

- Slack event processing must dedupe on `event_id` or a stronger source key
- any POST that creates a simulated record must accept an idempotency key if the operation can be retried
- repeated webhook deliveries must not create duplicate tickets, incidents, or transcript rows
- GET routes must never mutate state

Implementation guidance:

- store the source event key in a unique column
- reject conflicting reuse of the same idempotency key with a `409 Conflict`
- return the original result for a safe replay when the payload matches

## 7. Logging and Trace Fields

Every request must carry a trace identifier.

Rules:

- generate a `trace_id` at ingress if one is not provided
- return the trace id in the `X-Trace-Id` response header
- include the trace id in structured logs
- propagate the trace id through services and integrations

Minimum structured log fields:

- `trace_id`
- `route_name`
- `method`
- `path`
- `status_code`
- `duration_ms`
- `listing_id`
- `booking_id`
- `guest_id`
- `scenario_id`
- `slack_team_id`
- `slack_channel_id`
- `slack_user_id`
- `ai_model`
- `operation`

Rules:

- log one request summary per request
- avoid logging secrets, full Slack signatures, or raw API keys
- log enough business identifiers to reconstruct a demo flow

## 8. Slack Event Handling Constraints

Slack handling must be strict and predictable.

Required behavior:

- verify Slack request signatures with the configured signing secret
- reject requests with stale timestamps outside the allowed replay window
- acknowledge the request before long-running processing
- process `url_verification` challenges immediately
- deduplicate by Slack event identity
- normalize Slack payloads into internal models before orchestration

Operational rules:

- never call the AI SDK before authenticity checks pass
- never call the database inside a blocking ack path if that can cause the Slack timeout to be exceeded
- never expose stack traces to Slack users
- use sandbox-specific channel and user mappings so the demo stays deterministic

If event processing fails after acknowledgment, log the failure with the trace id and return a generic fallback message in Slack.

## 9. AI Interface Constraints

The OpenAI SDK must remain behind a small service boundary.

Rules:

- routes and Slack handlers pass structured context objects to the AI service
- the AI service is the only layer allowed to import the SDK
- prompt assembly and SDK invocation must be separate steps
- the response must be parsed into a typed result object
- fallbacks must be deterministic and testable

AI request payloads must include only the facts needed for the reply:

- listing facts
- room facts
- policy facts
- booking state
- guest context
- active incident context
- scenario hints

AI results should expose a small stable shape, such as:

- `reply_text`
- `intent`
- `confidence`
- `requires_escalation`
- `simulated_actions`
- `debug_notes` only for internal tests or logs, not for user-facing output

Rules:

- never send secrets, tokens, or unrelated raw logs to the model
- do not let the model directly decide database writes
- do not accept arbitrary tool calls from the model in phase 1

## 10. Test Requirements

Testing is part of the API contract.

Required tests:

- HTML route smoke tests with `TestClient`
- JSON API contract tests for status codes and payload shape
- validation failure tests for each public create/update endpoint
- Slack signature and replay protection tests
- Slack event deduplication tests
- AI adapter tests with mocked SDK behavior
- idempotency tests for any side-effecting endpoint

Test rules:

- write the failing test before implementation
- use temporary SQLite databases in tests
- mock external SDKs and network calls
- assert both payload shape and business effect, not just status code
- keep assertions specific to the contract, not implementation details

If a new endpoint cannot be described by a test, the endpoint is too underspecified to ship.
