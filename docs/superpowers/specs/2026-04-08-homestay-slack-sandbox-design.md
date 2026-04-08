# Homestay Slack Sandbox Design

## Goal

Build a demo-first homestay customer service sandbox inspired by `XianyuAutoAgent`, but without connecting to a real booking platform in phase 1.

The system should let a human:

- browse mixed-style homestay listings in a local web app
- inspect room types, policies, test bookings, and scenario scripts per listing
- use Slack as a separate chat-only test surface
- validate how the bot handles realistic hospitality support scenarios, including pre-booking, pre-check-in, in-stay support, complaints, and after-sales issues

This phase is explicitly a simulation environment, not a production integration.

## Scope

### In Scope

- local web demo site for listings and scenario exploration
- separate Slack testing page under a different URL
- fake platform data for listings, rooms, guests, bookings, incidents, and scenarios
- official customer-service reply style
- scenario-driven bot behavior
- simulated operational actions such as creating a cleaning task or escalating urgent check-in support

### Out of Scope

- real Airbnb, Tujia, Xiaozhu, or Meituan integration
- real booking writes, refunds, payments, or compensation
- agent desktop automation or browser scraping
- multi-tenant admin back office
- analytics beyond basic demo visibility

## Product Shape

The product is split into two surfaces:

1. Main Demo Site
   Used to browse listings, room data, test bookings, and scenario scripts. This is the primary presentation layer.

2. Slack Lab
   A separate URL used to guide Slack testing. Slack itself remains the messaging surface, while the Slack Lab page explains who to test as, what to ask, and what the bot should know.

This separation keeps the main site product-facing and avoids turning the main experience into a QA dashboard.

## Architecture

The design reuses the most valuable structural idea from `XianyuAutoAgent`: separate platform handling, conversation orchestration, and reply strategy.

Recommended system modules:

- `fake_platform`
  Owns demo data and query APIs for listings, room types, bookings, guests, incidents, and policy rules.

- `conversation_orchestrator`
  Accepts inbound Slack messages, resolves the test guest and active booking context, loads the relevant facts, and passes a normalized request to the reply engine.

- `reply_engine`
  Uses official hospitality support prompts and routing rules to produce replies. It should preserve the pattern of classifier plus specialist prompt instead of a single universal prompt.

- `action_simulator`
  Handles operational side effects in a simulated way. For example:
  - cleaning issue -> create simulated housekeeping ticket
  - lock problem -> escalate urgent check-in support
  - refund complaint -> create compensation review request

- `demo_web`
  Renders listings, booking state, and listing-bound scenario scripts for product demonstration.

- `slack_lab`
  Renders testing guidance, active test identities, recommended prompts, and expected reply traits. It does not replace Slack conversations.

## User Experience

### Main Demo Site

The main site should feel like a polished product demo, not an internal admin console.

Primary routes:

- `/discover`
  Listing gallery for all demo homestays

- `/listing/:id`
  Listing detail page with room types, policies, test bookings, and scenario scripts

### Slack Lab

Separate route:

- `/slack-lab`
  Testing guide for Slack-based validation

## Page Design

### Discover Page

Purpose:

- show the breadth of available demo inventory
- let the user choose a listing to inspect
- communicate the mixed-style property set

Content:

- hero section introducing the homestay support sandbox
- listing cards with cover image, name, city/area, style tags, lowest nightly price, occupancy, and number of room types
- quick badges such as `City Stay`, `Scenic Retreat`, `Family Friendly`, `Pet Friendly`

### Listing Detail Page

This is the core page of the product.

Tabs:

- `Overview`
  Listing description, area, nearby highlights, amenities summary, host notes

- `Rooms & Pricing`
  Room type cards with bed configuration, occupancy, pricing, inventory snapshot, and feature differences

- `Policies`
  Check-in/out, cancellation, pets, breakfast, parking, invoice, deposit, quiet hours

- `Test Bookings`
  Demo guests and bookings associated with this listing

- `Scenario Scripts`
  The scenario catalog for this listing

### Scenario Scripts Placement

Scenario scripts should live inside each listing detail page, not in a global cross-listing scenario page.

Rationale:

- the user sees scenarios in the same place as the facts the bot will rely on
- testing becomes listing-centered instead of abstract
- the page more clearly answers: what can be asked about this property?

Each scenario card should include:

- scenario title
- lifecycle stage
- linked guest and booking
- current issue state
- recommended Slack prompts
- expected bot behavior
- whether escalation or simulated ticketing is required

## Slack Lab Design

`/slack-lab` is a support page for testing, not a data browser.

Sections:

- active Slack test identities
- linked booking and listing for each identity
- current active scenario
- recommended phrases to send in Slack
- expected reply traits
- recent test transcript summaries

The page should answer:

- which guest identity should I use?
- what is the current booking context?
- what should I ask?
- what should the bot know?
- what kind of answer counts as correct?

## Data Model

### Listing

- id
- title
- category
- city
- district
- summary
- cover_image
- gallery_images
- tags
- geo_summary

### RoomType

- id
- listing_id
- name
- occupancy
- bed_configuration
- nightly_price
- inventory_status
- amenities
- feature_notes

### Policy

- listing_id
- check_in_time
- check_out_time
- early_check_in_rule
- cancellation_rule
- pet_rule
- breakfast_rule
- parking_rule
- invoice_rule
- deposit_rule
- quiet_hours

### Guest

- id
- display_name
- slack_identity
- persona_notes

### Booking

- id
- guest_id
- listing_id
- room_type_id
- stay_dates
- guest_count
- payment_status
- booking_status
- stay_stage
- access_status

### Incident

- id
- booking_id
- type
- severity
- status
- detail_summary
- operational_action
- sla_note

### Scenario

- id
- listing_id
- booking_id
- guest_id
- title
- stage
- prompt_examples
- known_facts
- expected_behavior
- escalation_required

## Inventory Strategy

Use a mixed-style demo dataset.

Recommended phase-1 inventory:

- 3 city short-stay apartments
- 2 scenic destination homestays
- 2 family-friendly suites
- optional 1 premium boutique property

Target total:

- 6 to 8 listings
- 2 to 4 scenarios per listing
- 15 to 20 scenarios overall

This is large enough to show variety but still small enough to control.

## Scenario Taxonomy

### Pre-Booking

- price comparison
- room type differences
- max occupancy
- location and transit
- amenities and parking
- breakfast and pet policy
- cancellation and invoice questions

### Pre-Check-In

- arrival time confirmation
- early check-in request
- route and parking guidance
- guest registration confirmation
- invoice preparation
- door code not received

### In-Stay Support

- Wi-Fi issue
- air conditioning not cooling
- insufficient hot water
- extra bedding request
- housekeeping request
- stay extension request
- noise complaint

### Complaints and Exceptions

- cleanliness complaint
- room mismatch vs listing description
- smart lock failure
- unable to check in
- broken appliance
- neighbor disturbance

### After-Sales

- early checkout request
- partial refund request
- compensation review
- deposit dispute
- forgotten item follow-up

## Concrete Phase-1 Scenario Set

Recommended initial scenario coverage:

1. Price and room comparison
2. Pet policy question
3. Early check-in request
4. Door code not issued before arrival
5. Wi-Fi not working
6. Air conditioning fault
7. Cleanliness complaint
8. Room not matching expectation
9. Noise complaint at night
10. Extra towels and bedding request
11. Stay extension request
12. Broken appliance report
13. Unable to enter property
14. Partial refund request after issue
15. Forgotten charger after checkout

## Reply Style

The bot voice is `official customer service`.

Required qualities:

- clear and direct
- polite but not chatty
- answer-first structure
- procedural under stress scenarios
- conservative on promises

Operational structure by scenario type:

- direct information request -> answer + supporting rule or fact
- service request -> acknowledgement + action + expected follow-up
- complaint -> apology + issue assessment + action + timing
- critical exception -> apology + order verification + urgent escalation path

Examples of acceptable tone:

- "Hello, I have confirmed your booking for tonight. Your room access code has not been issued successfully yet, and I have escalated this to urgent check-in support."
- "We are sorry for the inconvenience. A housekeeping follow-up has been created for your room, and we will provide an update within 15 minutes."

## Conversation Flow

Inbound Slack message flow:

1. receive Slack message
2. resolve Slack identity to demo guest
3. load active booking and incident context
4. classify intent
5. gather listing, room, booking, policy, and incident facts
6. choose reply strategy
7. optionally trigger simulated action
8. send reply back to Slack
9. persist transcript and simulated action log

## Testing Philosophy

The system should be easy to test by non-developers.

Therefore, every scenario should expose:

- recommended user questions
- what facts are available to the bot
- what reply shape is expected

Success is not "the AI sounds smart."

Success is:

- the bot grounds replies in visible listing and booking facts
- the bot behaves consistently within the scenario
- the bot escalates appropriately on serious issues
- a tester can tell why a reply is right or wrong

## Slack Testing Model

Slack is used only for conversational validation.

Recommended pattern:

- one dedicated test channel such as `#homestay-demo`
- one Slack identity per demo guest or a lightweight guest switch mechanism
- free-form natural language messages

Slack Lab should show, for each active identity:

- guest name
- linked listing
- booking status
- active scenario
- 3 to 5 recommended prompts
- expected reply points

## Error Handling

The bot should fail safely.

If facts are missing:

- acknowledge the question
- state the missing certainty clearly
- avoid fabricated details
- move to a simulated escalation path when needed

If the request exceeds sandbox capability:

- explain the simulated limitation
- offer the next supported action, such as creating a review request or urgent support ticket

## Implementation Notes

This should not clone the current `XianyuAutoAgent` file layout directly.

The architectural idea is reusable, but the original project mixes too much logic into a single message-processing path. This implementation should split concerns more aggressively:

- platform adapters
- domain data services
- scenario resolution
- prompt routing
- simulated action handling
- web presentation

## Open Design Decision Deferred to Planning

The implementation plan should decide the exact stack, but the design assumes:

- one local web application
- one Slack bot or Slack app integration
- one local structured data store, likely JSON seed files or SQLite

This is deferred because the current phase is product and system design, not stack selection.

## Acceptance Criteria

Phase 1 is successful when:

- the main web app shows 6 to 8 mixed-style demo listings
- each listing detail page exposes room data, policies, test bookings, and scenario scripts
- `/slack-lab` exists as a separate testing route
- at least 15 realistic scenarios are available across listings
- Slack messages can be tested against selected guest and booking contexts
- the bot responds in official customer-service style
- complaints and exceptional cases trigger simulated operational actions instead of unsupported promises

## Risks

- too many scenarios too early will make the bot inconsistent
- if listing facts are weak, replies will sound generic
- if Slack identity mapping is unclear, tests will become confusing
- if scenario scripts are not visible enough, testers will not know how to validate behavior

## Recommendation

Build phase 1 as a controlled, scenario-driven demo platform, not a fake full booking system.

The priority order should be:

1. clear demo data model
2. listing-centered scenario presentation
3. reliable Slack testing flow
4. constrained, professional customer-service replies

That provides a stable base for later real-platform integration.
