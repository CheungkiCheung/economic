# AI Reward Orchestrator Design

## Summary

This project will shift from a recommendation-first demo into an AI-driven reward operations system. The primary goal is not to improve product recommendation quality, but to increase user stickiness by guiding users through reward-seeking behavior loops that increase interaction depth, session duration, and repeat participation.

The first version will focus on a narrow, testable loop:

`user enters -> system identifies current state -> AI recommends the next task -> user earns a reward chance -> user draws or claims -> system recommends the next step`

The AI will act as an orchestrator, not as a direct activity configuration engine. Activity rules, prize pools, exchange logic, and stock remain governed by backend business systems. AI decides how to guide each user through the most effective next action using those fixed business capabilities.

## Product Positioning

### Long-Term Position

The long-term product definition is:

`AI-driven user operations engine`

This means the system should continuously learn from user participation behavior and drive activation, interaction depth, retention, and conversion through reward-oriented operational flows.

### First-Phase Position

The first phase should be defined as:

`AI reward orchestrator`

This is a narrower and more realistic product slice. The first version proves that AI can guide users through reward-based activity loops better than a fixed activity flow.

## Business Goal

The first business goal is:

`increase interaction depth inside a single session by guiding users through 2-3 consecutive reward-motivated actions`

This is intentionally narrower than broad retention goals because:

- it matches the current project shape
- it can be validated with existing activity and raffle infrastructure
- it does not require a full reactivation or messaging system
- it creates the foundation for a second phase focused on session duration and revisit behavior

## Core Business Loop

The core loop of the first version contains five stages.

### 1. Identify User State

The system determines the user’s current operational state. In the first version, this state is used to decide what kind of next-step guidance the user should receive.

Examples:

- new arrival user
- currently participating user
- user at risk of dropping from the flow

### 2. Recommend the Next Task

The system no longer centers on recommending products. Instead, it recommends the next action that is most likely to keep the user engaged.

Examples:

- sign in
- open an activity page
- complete a light interaction
- consume an existing raffle chance
- complete one more step to gain an extra chance

### 3. Grant Reward Opportunity

When the user completes an action, the system grants a reward opportunity rather than always granting a final reward immediately.

Examples:

- one raffle chance
- one extra reward qualification

This intermediate layer is critical because continued engagement is often driven more by “one more chance” than by the reward itself.

### 4. Execute Draw or Claim

The user consumes the opportunity to draw or claim. The system must support both winning and non-winning outcomes without breaking the loop.

Winning should lead to a clear claim or continuation path.
Not winning should still lead to a clear “what to do next” path.

### 5. Feed Result Back Into Operations

The system records:

- task completion
- reward opportunity grant
- draw result
- continued participation
- drop-off signals

Those results update user state and influence the next operational decision.

## AI Responsibilities

AI is responsible for orchestration and decision support, not core activity configuration.

### AI Owns

- user state understanding
- next-task recommendation
- participation rhythm control
- operational guidance copy and next-step explanation

More concretely, AI should answer:

- what state is this user currently in
- what action should be shown next
- should this user be guided to task first or draw first
- what explanation should be shown to maximize continued participation

### AI Does Not Own

- prize pool configuration
- stock mutation
- exchange goods configuration
- direct activity rule mutation
- fully autonomous operational publishing

This boundary keeps the first version safe, realistic, and measurable.

## Core Domain Objects

To support the new direction, the center of the system should move away from `recommended products` and toward operational objects.

### UserState

Represents the user’s current participation stage for operational decisions.

First-phase states:

- `new_user`
- `engaged_user`
- `drop_risk_user`

### OperationTask

Represents the action currently recommended to the user.

Examples:

- sign in
- view activity
- complete interaction
- consume raffle chance
- complete one more step for an extra chance

This becomes the primary unit of recommendation instead of product cards.

### RewardOpportunity

Represents the user’s current ability to continue engaging.

Examples:

- raffle chance
- extra qualification

This is the main driver of continued participation.

### RewardResult

Represents the outcome of a draw or reward claim.

Examples:

- won reward
- did not win
- unlocked a follow-up reward path

### OperationDecision

Represents the system’s AI-guided output.

Examples:

- recommended next task
- whether to guide the user to draw now
- how many usable opportunities exist
- what message should explain the next action

## Minimum Viable Closed Loop

The first implementation must stay small and focused.

### Supported User States

- new entering user
- currently participating user
- user likely to leave after one action

### Supported Task Types

- light task
- participation task
- follow-up task

Examples:

- sign in
- open activity page
- click into the draw flow
- perform exchange
- complete one more action for an extra chance

### Supported Reward Opportunity Types

- direct raffle chances
- extra reward qualification

### Supported Result Types

- won
- not won

Both outcomes must always include a continuation path.

### Primary First-Phase Success Question

The first version should prove:

`can AI move users from action 1 to action 2 and then to action 3 more effectively than a fixed flow`

## System Architecture Direction

This project should evolve by shifting the center of gravity of the current system, not by rewriting everything.

### Keep

#### big-market Integration Layer

The current business execution layer for activity, exchange, and raffle should remain the backend execution foundation.

#### Event Feedback and Metrics

The current exposure, click, participate, and draw-result feedback path should remain, but the meaning should gradually shift from recommendation feedback to operational feedback.

#### Supervisor Orchestrator

The orchestration layer should remain, but its job should shift from product recommendation coordination to operational decision coordination.

### De-emphasize

#### Product Recommendation as the Primary Center

Product recommendation should no longer be the dominant object in the system. It may remain as an optional supporting capability, but should not define the architecture.

#### Marketing Copy as a Sales Copy Agent

This agent should shift from product-selling copy toward operational guidance copy.

Examples:

- why the user should do the next step
- what they gain from one more action
- how to continue after not winning

### Add or Refactor

#### User State Agent

Determines the user’s current operational stage instead of only profile preference information.

#### Task Decision Agent

Chooses the most suitable next action for the user.

This is the most important new first-phase capability.

#### Reward Orchestration Service

Owns the business logic for:

- opportunity grants
- continuation conditions
- next-step routing after outcomes

This should become the center of the business loop instead of scattering continuation logic across routes and UI code.

#### Operation Decision Model

The main output of the system should now include:

- current user state
- recommended next task
- available reward opportunities
- guidance copy
- whether to guide to draw now
- suggested next step after result

## API and UI Direction

The product experience should shift from “display a recommendation result” to “guide the user toward the next action”.

### Page Structure

The first-phase page should contain four main areas.

#### Current State Area

Explains the user’s current participation state.

Example:

`You have already participated once today. Complete one more step to unlock another chance.`

#### Next Task Area

This becomes the primary visual focus of the page.

It displays the current AI-recommended task rather than centering the page on product cards.

#### Reward Opportunity Area

Shows:

- current usable chances
- what action can earn more chances
- why it is worth continuing

This is the core retention driver in the first version.

#### Result Feedback Area

After a draw, the system must immediately tell the user what happened and what they can do next.

Winning should lead to claim or continuation.
Not winning should still lead to another opportunity path.

### Main API Shape

The primary response should evolve away from only returning products and copy.

The operational response should prioritize:

- current user state
- recommended task
- available reward opportunities
- guidance message
- whether to guide toward drawing now
- next suggested action

The key question becomes:

`what should the user do next`

instead of:

`what content should the user see next`

## Error Handling Principles

The system should optimize for loop continuity, not for perfect success on every call.

### Task Failures

Task failures should not dead-end the page.

If a task write fails, the user should see:

- what failed
- whether retry is possible
- whether another action is still available

### Draw Failure vs Non-Win Separation

These must be handled as different outcomes.

- `non-win` is a valid business result
- `draw failure` is a system exception

They must be separated in both UX and metrics.

### AI Decision Fallback

If AI does not produce a valid decision, the system must fall back to a fixed rule.

Example fallback:

- guide to the lightest available task
- guide to the current available activity

The user journey must continue even when AI is unavailable.

### Reward Opportunity Traceability

Every reward opportunity should be traceable:

- where it came from
- whether it has been used
- what outcome it led to

This is required for trust, correctness, and debugging.

## Metrics and Validation

The first version should focus on three metrics.

### Interaction Depth

How many consecutive actions the user completes within one session.

This is the primary metric.

### Continued Participation Rate

How many users continue from action 1 to action 2.

This measures whether the loop truly exists.

### Task-to-Draw Conversion

How many users move from task completion into draw execution.

This measures whether task orchestration is effective.

## First-Phase Success Criteria

The first version is successful if:

- users no longer stop after only one action
- the system can always provide a clear next step
- both win and non-win outcomes still lead to continued participation guidance
- AI failure does not break the loop because fixed-rule fallback can still carry the user forward

## Explicit Non-Goals

The first phase does not attempt to build:

- a fully autonomous activity operations platform
- AI-managed prize pool configuration
- AI-managed stock control
- complex reactivation messaging systems
- a full retention CRM platform

These are outside the first-phase scope. The first version only needs to prove that AI-guided reward orchestration increases in-session engagement depth.
