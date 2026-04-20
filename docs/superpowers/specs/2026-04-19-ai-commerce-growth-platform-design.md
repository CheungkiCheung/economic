# AI Commerce Growth Platform Design

## Summary

This project should stop presenting itself as two adjacent demos and instead become one resume-grade system:

`an AI-driven commerce growth platform that coordinates recommendation, campaign eligibility, inventory constraints, incentive execution, and user feedback in one closed loop`

The current repository already has the right raw ingredients:

- `python/` has an AI orchestration layer, recommendation agents, copy generation, exposure/feedback tracking, and a runnable demo UI
- `big-market/` has real business execution capabilities for activity staging, quota, credit exchange, inventory armory, and raffle draw

The redesign should not rewrite both systems. It should reframe and tighten them into a single product story, with a smaller but sharper feature slice that is easy to explain in interviews, easy to demo locally, and easy to verify with tests.

The first target audience is not a production operator. It is an autumn recruiting interviewer who needs to understand, in a few minutes, why this is a serious engineering project instead of a stitched-together showcase.

## Product Positioning

### Recommended Positioning

The project should be positioned as:

`AI multi-agent commerce growth decision platform`

In plain language:

- Python is the AI decision layer
- Java big-market is the growth execution layer
- the system decides what to recommend, what incentive to pair with it, whether the user can participate, and how the result feeds back into the next decision

This framing is stronger than:

- a pure recommendation-system demo
- a pure raffle/activity backend
- a vague "full AI e-commerce platform"

It is narrow enough to defend in an interview and broad enough to show real system design.

### Resume-Friendly One-Line Definition

Recommended one-line project description:

`Built an AI-driven commerce growth platform that combines user profiling, product recommendation, campaign eligibility, credit exchange, raffle execution, and feedback attribution into a closed-loop decision system.`

## Target Job Framing

The system should be optimized for:

`backend development roles (Java/Python), with AI application and agent orchestration as a differentiator`

This means the project should visibly demonstrate:

- Java layered business architecture
- Python AI orchestration and API integration
- clear upstream/downstream contracts
- measurable business loop and feedback tracking
- automated testing

It should not depend on claiming deep algorithm research or large-scale online learning that the repository cannot convincingly support.

## Approaches Considered

### Approach A: Recommendation-First AI Demo

Make the Python recommendation system primary and treat big-market as a side integration.

Pros:

- fast to polish
- clear AI story
- easy to keep all logic in one runtime

Cons:

- interviewers may ask for stronger recommendation depth, data volume, or model evaluation
- the Java system becomes decorative instead of essential
- the business story feels thin

### Approach B: Marketing Activity Platform with an AI Assistant

Make big-market primary and treat Python as a recommendation or copywriting helper.

Pros:

- strong Java engineering story
- easy to map to traditional backend roles
- business domain is concrete

Cons:

- AI value becomes secondary
- harder to justify the current multi-agent architecture
- loses the most interesting part of the project

### Approach C: Unified Growth Decision Platform

Use Python as the AI decision layer and big-market as the business execution layer, with one end-to-end user journey.

Pros:

- strongest overall interview story
- both existing systems become necessary
- easier to explain "AI in real business workflow"
- naturally supports a closed loop and measurable testing

Cons:

- requires clearer contracts between Python and Java
- requires tighter naming and a unified demo experience

### Recommendation

Choose **Approach C**.

This is the best balance of:

- technical depth
- business realism
- resume readability
- demo clarity

## Core Business Problem

Traditional recommendation demos usually answer only:

`what products should we show?`

This project should answer a more realistic commerce growth question:

`what should we show, what incentive should we pair it with, can the user actually participate, and what should happen after the outcome?`

That makes the system a growth decision engine rather than a simple recommendation endpoint.

## Core Closed Loop

The first version should center on one interview-friendly loop:

`user enters activity scene -> system profiles user -> system recommends incentive-bearing products -> system checks campaign/quota/inventory -> user exchanges or participates -> system executes draw -> result is recorded -> feedback influences future recommendation and experiment metrics`

This is the most important product decision in the design.

The project should be judged by whether this loop is complete, testable, and easy to explain.

## End-to-End User Journey

### 1. Enter Growth Scene

The user enters a scene such as:

- activity landing page
- points mall
- campaign channel/source pair

The request carries:

- `user_id`
- `scene`
- `channel`
- `source`
- optional `activity_id`

### 2. Build User and Business Context

Python loads:

- user behavior features
- recent views and purchases
- experiment group
- big-market activity snapshot

The big-market snapshot contributes:

- active campaign/activity
- exchangeable SKU list
- user quota and remaining participation count
- credit balance
- stock and availability constraints

### 3. Make AI Decision

The AI orchestration layer decides:

- which candidate items to show
- which items are realistic under business constraints
- what copy or explanation to use
- what the best next action is

The system should recommend not just products, but also a participation path.

### 4. Execute Business Action

When the user clicks into participation:

- the system records exposure and click
- if needed, it exchanges credit for participation eligibility
- it warms the activity armory
- it performs the raffle or campaign participation action

This execution remains a Java business capability, not an AI capability.

### 5. Feed Back Outcome

The system records:

- exposure
- click
- exchange success/failure
- draw success/failure
- award outcome
- experiment group

Those events feed:

- feature updates
- metrics
- attribution
- future optimization

## System Responsibilities

### Python AI Decision Layer Owns

- user profiling
- recommendation recall and rerank orchestration
- marketing copy generation
- business-context-aware filtering
- response composition for the growth scene
- feedback attribution and lightweight experimentation
- interview/demo-oriented unified API and UI

### Java Growth Execution Layer Owns

- activity stage lookup
- SKU activity data
- credit account and quota
- credit exchange
- armory/preheat
- raffle draw execution
- domain rules for activity and award behavior

### Explicit Boundary

AI does **not** mutate:

- activity rule configuration
- quota strategy
- award inventory
- campaign staging state

AI decides **how to guide the user** within the constraints of the Java business system.

## Architecture Direction

### Target Shape

The target architecture should be described as three layers:

#### 1. Experience Layer

Current candidate:

- `python/main.py`
- `python/ui/index.html`
- `python/ui/app.js`
- `python/ui/styles.css`

Responsibility:

- expose a unified demo and API surface
- show recommendation + incentive + execution results in one page

#### 2. AI Decision Layer

Current candidate:

- `python/orchestrator/supervisor.py`
- `python/orchestrator/graph.py`
- `python/agents/*.py`
- `python/services/ab_test.py`
- `python/services/feature_store.py`
- `python/services/recommendation_tracking.py`
- `python/services/metrics.py`

Responsibility:

- turn user input plus business snapshot into a growth decision

#### 3. Growth Execution Layer

Current candidate:

- `big-market/big-market-trigger/src/main/java/cn/bugstack/trigger/http/RaffleActivityController.java`
- `big-market/big-market-trigger/src/main/java/cn/bugstack/trigger/http/ErpOperateController.java`
- `big-market/big-market-domain/`
- `big-market/big-market-infrastructure/`

Responsibility:

- provide reliable business execution and operational state

### Recommended Integration Direction

Keep the current Python-side `BigMarketService` adapter, but strengthen the contract so Python consumes one higher-level business summary instead of composing too much meaning from many low-level calls.

That means the long-term clean direction is:

- big-market exposes one aggregated "growth scene snapshot" endpoint
- Python still supports its current multi-call fallback during transition

This minimizes rewrite risk while improving explainability.

## Domain Model Changes

The current project language still leans too heavily toward "recommendation demo" or "raffle system". The fused system needs a more unified vocabulary.

### Core Request

Current:

- `RecommendationRequest`

Target interpretation:

- a growth-scene decision request

Recommended compatibility strategy:

- keep the existing request model for now
- add a higher-level wrapper/response language in the API and docs

### Core Response

The response should no longer read like "products + copies" only.

It should include:

- recommended products or activity SKUs
- incentive summary
- next action recommendation
- business context summary
- participation readiness
- experiment group

### New Conceptual Objects

#### GrowthDecision

Represents the AI output for the user’s current scene.

Suggested fields:

- request metadata
- user segment summary
- recommended items
- incentive offer summary
- next action
- explanation
- business constraints

#### IncentiveOffer

Represents what the user can obtain by participating.

Examples:

- direct draw opportunity
- points exchange + draw
- coupon or activity reward path

#### ParticipationOutcome

Represents the result of execution.

Suggested fields:

- exchange success
- draw success
- awarded item
- remaining quota
- updated balance
- tracking metadata

## Demo Scope

The first polished version should demonstrate one coherent scene only:

`activity-driven personalized recommendation and participation`

It should not attempt to demo:

- full search
- cart and checkout
- multi-page account systems
- multiple unrelated AI workflows

The single-page demo should show:

- current user and campaign context
- recommended items
- why these items were chosen
- what incentive path is available
- whether the user can participate
- what happened after participation

## Testing Strategy

This project must be interview-safe, so testing is not optional.

### Python Tests Must Cover

- big-market adapter parsing and fallback behavior
- supervisor orchestration with mocked business snapshots
- feedback tracking and metrics updates
- unified decision response contract
- demo status/demo contract behavior

### Java Tests Must Cover

- controller-level activity and ERP endpoints
- activity/quota/credit domain logic
- any new aggregated growth-scene endpoint

### Closed-Loop Tests

At least one integration-style Python test should prove:

`recommendation request -> business snapshot -> decision response -> participation call -> feedback tracking`

This matters more than adding many isolated unit tests with weak business meaning.

## Success Criteria

The redesign is successful when all of these are true:

1. The project can be described in one sentence without mentioning "two repos".
2. The demo tells one coherent business story in under five minutes.
3. The role of AI and the role of Java business services are both obvious.
4. The system has a real closed loop, not just recommendation output.
5. Python and Java both have runnable, credible automated tests.
6. The README and demo language align with the same project identity.

## Non-Goals

The first polished recruiting version should not include:

- training a heavy custom ranking model
- distributed MQ/event-bus redesign
- many independent activity types
- full admin/ops console buildout
- replacing the existing Java domain model

The right move is not "more features". It is "fewer, sharper capabilities with clearer proof".

## Implementation Phases

### Phase 1: Reframe the Story

- unify naming in docs, demo, and response language
- make the project read as one growth platform

### Phase 2: Tighten the Closed Loop

- make recommendation and participation feel like one workflow
- enrich outcome and attribution signals

### Phase 3: Clean the Cross-Service Contract

- add a higher-level big-market snapshot endpoint
- reduce Python-side business inference

### Phase 4: Harden Tests and Demo

- focused Python integration tests
- focused Java controller/domain tests
- one clean local demo runbook

## Final Recommendation

The project should be executed as:

`a unified AI commerce growth platform with Python as the decision engine, Java big-market as the execution engine, and one polished closed-loop demo path backed by tests`

That is the strongest version of this repository for autumn recruiting.
