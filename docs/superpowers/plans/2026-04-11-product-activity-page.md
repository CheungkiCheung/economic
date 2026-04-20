# Product Activity Page Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the current demo-console UI with a product-style activity landing page that feels like a real consumer app and includes a direct draw modal launched from product cards.

**Architecture:** Keep the existing FastAPI endpoints and front-end asset structure, but reframe the UI around a single activity-page narrative: hero, recommendation shelves, account state, live timeline, draw modal, and result recap. Preserve the real `/api/v1/recommend` and `/api/v1/activity/participate` calls so the upgraded UI remains a true end-to-end product surface instead of a static mock.

**Tech Stack:** FastAPI static assets, vanilla JavaScript, HTML, CSS, pytest

---

### Task 1: Lock the new page shape with tests

**Files:**
- Modify: `python/tests/test_demo_console.py`
- Test: `python/tests/test_demo_console.py`

- [ ] Add assertions for the new product-page sections and draw modal container.
- [ ] Run: `pytest python/tests/test_demo_console.py -q`
- [ ] Expect: the new assertions fail before implementation.

### Task 2: Replace the HTML skeleton

**Files:**
- Modify: `python/ui/index.html`
- Test: `python/tests/test_demo_console.py`

- [ ] Rewrite the page structure around hero, account rail, recommendation shelves, activity story, timeline, result recap, and hidden draw modal.
- [ ] Keep existing asset loading and route compatibility.
- [ ] Run: `pytest python/tests/test_demo_console.py -q`
- [ ] Expect: the HTML-oriented assertions pass once the structure exists.

### Task 3: Rebuild front-end interaction for product flow

**Files:**
- Modify: `python/ui/app.js`
- Test: `python/tests/test_demo_console.py`

- [ ] Add UI state for selected product, draw modal visibility, loading states, and refreshed account/result rendering.
- [ ] Change card CTA flow from direct participate call to: open modal -> confirm draw -> execute real participate request -> refresh recommendation data -> close or update modal.
- [ ] Preserve real data rendering from the current endpoints.
- [ ] Run: `pytest python/tests/test_demo_console.py -q`
- [ ] Expect: modal hook assertions pass.

### Task 4: Replace console styling with product styling

**Files:**
- Modify: `python/ui/styles.css`

- [ ] Replace dashboard-like styling with a campaign-commerce activity page and a product-first draw modal.
- [ ] Ensure desktop and mobile both work without layout collapse.

### Task 5: Verify the real flow

**Files:**
- Verify only

- [ ] Run: `pytest python/tests/test_demo_console.py python/tests/test_big_market_integration.py -q`
- [ ] Run the local UI and trigger `/api/v1/recommend` and `/api/v1/activity/participate`.
- [ ] Confirm the UI now supports product-card entry into a draw modal and still shows real BigMarket-backed results.
