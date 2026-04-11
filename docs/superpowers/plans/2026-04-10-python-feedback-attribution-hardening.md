# Python Feedback Attribution Hardening Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build deduplicated, experiment-aware exposure, click, and conversion tracking for the Python recommendation flow so `/api/v1/metrics` and the A/B test engine reflect the real user funnel.

**Architecture:** Introduce a focused `RecommendationTracker` service that normalizes exposure and feedback events before writing them to `FeatureStore`, `MetricsCollector`, and `ABTestEngine`. Keep FastAPI handlers thin, add dedupe keys at the storage layer, and drive the work with endpoint-focused regression tests around recommendation exposure and post-recommendation participation.

**Tech Stack:** Python 3.11+, FastAPI, Pydantic v2, in-memory/Redis `FeatureStore`, pytest, httpx

---

## Scope Check

This plan intentionally covers only the Python implementation under `python/`. The Java and Go versions should get their own follow-up plans once the Python event taxonomy and analytics behavior are stable.

## File Structure

- Create: `python/services/recommendation_tracking.py` - normalize recommendation exposure and feedback events, assign dedupe keys, and fan out writes to `FeatureStore`, `MetricsCollector`, and `ABTestEngine`
- Create: `python/tests/test_feedback_tracking.py` - red/green tests for event validation, dedupe behavior, grouped funnel summaries, and tracker-to-AB metric wiring
- Modify: `python/models/schemas.py:104-123` - constrain `RecommendationFeedbackEvent.event_type` with an enum so the tracker only sees known values
- Modify: `python/services/feature_store.py:21-49` - add dedupe support for repeated event writes in both in-memory and Redis-backed modes
- Modify: `python/services/metrics.py:32-76` - compute grouped funnel summaries (`exposures`, `clicks`, `conversions`, `ctr`, `cvr`) on top of raw event counts
- Modify: `python/services/__init__.py:1-9` - export the new tracking module for consistent package discovery
- Modify: `python/main.py:111-380` - replace ad hoc exposure and feedback writes with the tracker, and keep experiment outcome recording focused on conversions
- Modify: `python/tests/test_big_market_integration.py:308-343` - extend the existing participation-flow regression to assert metrics and A/B attribution

## Task 1: Define the Event Taxonomy and Funnel Summary Shape

**Files:**
- Create: `python/tests/test_feedback_tracking.py`
- Modify: `python/models/schemas.py:104-123`
- Modify: `python/services/metrics.py:32-76`

- [ ] **Step 1: Write the failing tests for event validation and grouped funnel summaries**

```python
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pydantic import ValidationError

from models.schemas import RecommendationFeedbackEvent
from services.metrics import MetricsCollector


def test_feedback_event_type_rejects_unknown_values():
    try:
        RecommendationFeedbackEvent(user_id="u-1", event_type="mystery")
    except ValidationError as exc:
        assert "event_type" in str(exc)
    else:
        raise AssertionError("expected RecommendationFeedbackEvent validation to fail")


def test_metrics_collector_builds_grouped_funnel_summary():
    collector = MetricsCollector()
    collector.record_business_event(
        "recommendation_exposure",
        user_id="u-1",
        request_id="req-1",
        product_id="sku:101",
        experiment_group="control",
        dedupe_key="req-1:exposure:sku:101",
    )
    collector.record_business_event(
        "recommendation_click",
        user_id="u-1",
        request_id="req-1",
        product_id="sku:101",
        experiment_group="control",
        dedupe_key="req-1:click:sku:101",
    )
    collector.record_business_event(
        "recommendation_conversion",
        user_id="u-1",
        request_id="req-1",
        product_id="sku:101",
        experiment_group="control",
        dedupe_key="req-1:conversion:sku:101",
    )

    stats = collector.get_business_stats()

    assert stats["funnels"]["control"]["exposures"] == 1
    assert stats["funnels"]["control"]["clicks"] == 1
    assert stats["funnels"]["control"]["conversions"] == 1
    assert stats["funnels"]["control"]["ctr"] == 1.0
    assert stats["funnels"]["control"]["cvr"] == 1.0
```

- [ ] **Step 2: Run the tests to verify the current code fails**

Run: `python -m pytest python/tests/test_feedback_tracking.py -q`

Expected: `2 failed` because `RecommendationFeedbackEvent` still accepts arbitrary strings and `MetricsCollector.get_business_stats()` only returns flat event counts.

- [ ] **Step 3: Implement the enum-backed event type and grouped funnel summary**

Update `python/models/schemas.py` so the feedback payload is constrained:

```python
class FeedbackEventType(str, Enum):
    EXPOSED = "exposed"
    EXPOSURE = "exposure"
    VIEW = "view"
    CLICK = "click"
    CLICKED = "clicked"
    PURCHASE = "purchase"
    EXCHANGE = "exchange"
    CONVERTED = "converted"
    DRAW = "draw"
    PARTICIPATE = "participate"


class RecommendationFeedbackEvent(BaseModel):
    user_id: str
    request_id: str | None = None
    product_id: str | None = None
    activity_id: int | None = None
    sku: int | None = None
    event_type: FeedbackEventType
    experiment_group: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
```

Replace the aggregation logic in `python/services/metrics.py` with grouped funnel math:

```python
FUNNEL_EVENT_TYPES = {
    "recommendation_exposure": "exposures",
    "recommendation_click": "clicks",
    "recommendation_conversion": "conversions",
}


def get_business_stats(self) -> dict[str, Any]:
    by_type: dict[str, list[dict[str, Any]]] = defaultdict(list)
    funnels: dict[str, dict[str, int]] = defaultdict(
        lambda: {"exposures": 0, "clicks": 0, "conversions": 0}
    )
    seen: dict[str, set[str]] = defaultdict(set)

    for event in self._business_events:
        by_type[event["type"]].append(event)

        stage = FUNNEL_EVENT_TYPES.get(event["type"])
        if not stage:
            continue

        group = event.get("experiment_group") or "unknown"
        dedupe_key = event.get("dedupe_key") or ":".join(
            [
                event.get("request_id") or "",
                event.get("product_id") or "",
                str(event.get("sku") or ""),
                str(event.get("activity_id") or ""),
            ]
        )
        stage_key = f"{stage}:{dedupe_key}"
        if stage_key in seen[group]:
            continue

        seen[group].add(stage_key)
        funnels[group][stage] += 1

    stats = {
        "by_type": {event_type: {"count": len(events)} for event_type, events in by_type.items()},
        "funnels": {},
    }
    for group, values in funnels.items():
        exposures = values["exposures"]
        clicks = values["clicks"]
        conversions = values["conversions"]
        stats["funnels"][group] = {
            "exposures": exposures,
            "clicks": clicks,
            "conversions": conversions,
            "ctr": round(clicks / exposures, 4) if exposures else 0.0,
            "cvr": round(conversions / clicks, 4) if clicks else 0.0,
            "conversion_per_exposure": round(conversions / exposures, 4) if exposures else 0.0,
        }
    return stats
```

- [ ] **Step 4: Run the tests to verify the new shape passes**

Run: `python -m pytest python/tests/test_feedback_tracking.py -q`

Expected: `2 passed`

- [ ] **Step 5: Commit the first vertical slice**

```bash
git add python/models/schemas.py python/services/metrics.py python/tests/test_feedback_tracking.py
git commit -m "feat: define recommendation funnel event taxonomy"
```

## Task 2: Add Dedupe-Aware Tracking and Centralize Event Recording

**Files:**
- Create: `python/services/recommendation_tracking.py`
- Modify: `python/services/feature_store.py:21-49`
- Modify: `python/services/__init__.py:1-9`
- Modify: `python/tests/test_feedback_tracking.py`

- [ ] **Step 1: Add failing tests for dedupe behavior and tracker-to-experiment writes**

Append these tests to `python/tests/test_feedback_tracking.py`:

```python
import asyncio

from models.schemas import FeedbackEventType, Product, RecommendationFeedbackEvent, RecommendationResponse
from services.ab_test import ABTestEngine
from services.feature_store import FeatureStore
from services.metrics import MetricsCollector
from services.recommendation_tracking import RecommendationTracker


def test_feature_store_skips_duplicate_dedupe_keys():
    store = FeatureStore(ttl=3600)

    first = asyncio.run(
        store.record_behavior(
            "u-2",
            "view",
            "sku:101",
            {"request_id": "req-2", "dedupe_key": "req-2:exposure:sku:101"},
        )
    )
    second = asyncio.run(
        store.record_behavior(
            "u-2",
            "view",
            "sku:101",
            {"request_id": "req-2", "dedupe_key": "req-2:exposure:sku:101"},
        )
    )
    views = asyncio.run(store.get_recent_behaviors("u-2", "view"))

    assert first is True
    assert second is False
    assert len(views) == 1


def test_tracker_records_exposure_and_click_for_every_experiment_group():
    store = FeatureStore(ttl=3600)
    metrics = MetricsCollector()
    ab_engine = ABTestEngine()
    tracker = RecommendationTracker(store, metrics, ab_engine)

    response = RecommendationResponse(
        request_id="req-3",
        user_id="u-3",
        experiment_group="control",
        products=[
            Product(
                product_id="sku:101",
                name="活动商品 SKU-101",
                category="活动商品",
                price=99.0,
            )
        ],
    )
    asyncio.run(tracker.record_recommendation_exposure(response))
    asyncio.run(
        tracker.record_feedback(
            RecommendationFeedbackEvent(
                user_id="u-3",
                request_id="req-3",
                product_id="sku:101",
                event_type=FeedbackEventType.CLICK,
                experiment_group="control",
            )
        )
    )

    experiment_stats = ab_engine.get_stats("rec_strategy")

    assert experiment_stats["control"]["exposure"]["count"] == 1
    assert experiment_stats["control"]["click"]["count"] == 1
```

- [ ] **Step 2: Run the tests to verify the tracker work is still red**

Run: `python -m pytest python/tests/test_feedback_tracking.py -q`

Expected: `2 passed, 2 failed` because dedupe support and `RecommendationTracker` do not exist yet.

- [ ] **Step 3: Implement storage-layer dedupe and the new tracker service**

Change `python/services/feature_store.py` so writes can be idempotent:

```python
class FeatureStore:
    def __init__(self, redis_client: Any = None, ttl: int = 86400):
        self.redis = redis_client
        self.ttl = ttl
        self._memory_events: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self._memory_profiles: dict[str, dict[str, Any]] = {}
        self._memory_dedupe: dict[str, float] = {}

    async def record_behavior(
        self, user_id: str, behavior_type: str, item_id: str, metadata: dict | None = None
    ) -> bool:
        payload = {"item_id": item_id, "ts": time.time(), **(metadata or {})}
        key = f"behavior:{user_id}:{behavior_type}"
        dedupe_key = payload.get("dedupe_key")
        if dedupe_key and not await self._claim_dedupe_key(key, dedupe_key):
            return False

        if not self.redis:
            self._memory_events[key].append(payload)
            cutoff = time.time() - self.ttl
            self._memory_events[key] = [
                event for event in self._memory_events[key] if event.get("ts", 0) >= cutoff
            ]
            return True

        payload_json = json.dumps(payload)
        await self.redis.zadd(key, {payload_json: time.time()})
        await self.redis.expire(key, self.ttl)
        return True

    async def _claim_dedupe_key(self, key: str, dedupe_key: str) -> bool:
        store_key = f"{key}:dedupe:{dedupe_key}"
        now = time.time()
        if not self.redis:
            cutoff = now - self.ttl
            self._memory_dedupe = {
                existing_key: ts for existing_key, ts in self._memory_dedupe.items() if ts >= cutoff
            }
            if store_key in self._memory_dedupe:
                return False
            self._memory_dedupe[store_key] = now
            return True

        inserted = await self.redis.set(store_key, "1", ex=self.ttl, nx=True)
        return bool(inserted)
```

Create `python/services/recommendation_tracking.py`:

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from models.schemas import FeedbackEventType, RecommendationFeedbackEvent, RecommendationResponse


@dataclass(frozen=True)
class NormalizedTrackingEvent:
    behavior_type: str
    metric_event_type: str
    metric_name: str
    item_id: str
    dedupe_key: str


class RecommendationTracker:
    def __init__(self, feature_store: Any, metrics_collector: Any, ab_engine: Any):
        self.feature_store = feature_store
        self.metrics_collector = metrics_collector
        self.ab_engine = ab_engine

    async def record_recommendation_exposure(self, response: RecommendationResponse) -> None:
        for product in response.products:
            event = NormalizedTrackingEvent(
                behavior_type="view",
                metric_event_type="recommendation_exposure",
                metric_name="exposure",
                item_id=product.product_id,
                dedupe_key=f"{response.request_id}:exposure:{product.product_id}",
            )
            await self._write(
                normalized=event,
                user_id=response.user_id,
                request_id=response.request_id,
                product_id=product.product_id,
                activity_id=product.activity_id,
                sku=product.sku,
                experiment_group=response.experiment_group,
                metadata={"price": product.price},
            )

    async def record_feedback(self, event: RecommendationFeedbackEvent) -> None:
        normalized = self._normalize_feedback_event(event)
        item_id = event.product_id or (f"sku:{event.sku}" if event.sku else f"activity:{event.activity_id}")
        await self._write(
            normalized=NormalizedTrackingEvent(
                behavior_type=normalized.behavior_type,
                metric_event_type=normalized.metric_event_type,
                metric_name=normalized.metric_name,
                item_id=item_id,
                dedupe_key=f"{event.request_id}:{normalized.metric_name}:{item_id}",
            ),
            user_id=event.user_id,
            request_id=event.request_id,
            product_id=event.product_id,
            activity_id=event.activity_id,
            sku=event.sku,
            experiment_group=event.experiment_group,
            metadata=event.metadata,
        )

    async def _write(
        self,
        *,
        normalized: NormalizedTrackingEvent,
        user_id: str,
        request_id: str | None,
        product_id: str | None,
        activity_id: int | None,
        sku: int | None,
        experiment_group: str | None,
        metadata: dict[str, Any] | None,
    ) -> None:
        inserted = await self.feature_store.record_behavior(
            user_id,
            normalized.behavior_type,
            normalized.item_id,
            {
                "request_id": request_id,
                "activity_id": activity_id,
                "sku": sku,
                "experiment_group": experiment_group,
                "dedupe_key": normalized.dedupe_key,
                **(metadata or {}),
            },
        )
        if not inserted:
            return

        self.metrics_collector.record_business_event(
            normalized.metric_event_type,
            user_id=user_id,
            request_id=request_id,
            product_id=product_id or normalized.item_id,
            activity_id=activity_id,
            sku=sku,
            experiment_group=experiment_group,
            dedupe_key=normalized.dedupe_key,
        )
        if experiment_group:
            self.ab_engine.record_metric(
                "rec_strategy",
                experiment_group,
                normalized.metric_name,
                1.0,
                user_id,
            )

    def _normalize_feedback_event(self, event: RecommendationFeedbackEvent) -> NormalizedTrackingEvent:
        event_type = event.event_type
        if event_type in {FeedbackEventType.EXPOSED, FeedbackEventType.EXPOSURE, FeedbackEventType.VIEW}:
            return NormalizedTrackingEvent("view", "recommendation_exposure", "exposure", "", "")
        if event_type in {FeedbackEventType.CLICK, FeedbackEventType.CLICKED}:
            return NormalizedTrackingEvent("click", "recommendation_click", "click", "", "")
        return NormalizedTrackingEvent("purchase", "recommendation_conversion", "conversion", "", "")
```

Export the module from `python/services/__init__.py`:

```python
__all__ = [
    "ab_test",
    "big_market",
    "feature_store",
    "metrics",
    "recommendation_tracking",
]
```

- [ ] **Step 4: Run the tracker tests until the whole file passes**

Run: `python -m pytest python/tests/test_feedback_tracking.py -q`

Expected: `4 passed`

- [ ] **Step 5: Commit the dedupe and tracker slice**

```bash
git add python/services/feature_store.py python/services/recommendation_tracking.py python/services/__init__.py python/tests/test_feedback_tracking.py
git commit -m "feat: add deduplicated recommendation tracking"
```

## Task 3: Wire the Tracker into FastAPI and Lock It Down with Flow Tests

**Files:**
- Modify: `python/main.py:111-380`
- Modify: `python/tests/test_big_market_integration.py:308-343`

- [ ] **Step 1: Strengthen the existing integration test so the app-level flow fails first**

Extend `test_participate_flow_records_feedback()` in `python/tests/test_big_market_integration.py`:

```python
    metrics = main_app.metrics_collector.get_business_stats()
    experiment_stats = main_app.ab_engine.get_stats("rec_strategy")

    assert metrics["funnels"]["treatment_llm"]["clicks"] == 1
    assert metrics["funnels"]["treatment_llm"]["conversions"] == 1
    assert experiment_stats["treatment_llm"]["click"]["count"] == 1
    assert experiment_stats["treatment_llm"]["conversion"]["count"] == 1
```

- [ ] **Step 2: Run the focused integration test to confirm the current wiring is insufficient**

Run: `python -m pytest python/tests/test_big_market_integration.py::test_participate_flow_records_feedback -q`

Expected: `1 failed` because `main.py` still records exposure and feedback with inline helpers instead of the new tracker.

- [ ] **Step 3: Replace the ad hoc event helpers in `python/main.py` with the tracker**

Update imports and globals near the top of `python/main.py`:

```python
from models.schemas import (
    ActivityParticipateRequest,
    ActivityParticipateResponse,
    RecommendationFeedbackEvent,
    RecommendationRequest,
    RecommendationResponse,
)
from services.recommendation_tracking import RecommendationTracker


ab_engine = ABTestEngine()
metrics_collector = MetricsCollector()
feature_store = FeatureStore(ttl=settings.feature_ttl_seconds)
tracking_service = RecommendationTracker(feature_store, metrics_collector, ab_engine)
```

Refresh the tracker whenever globals are rewired:

```python
def _refresh_tracking_service():
    global tracking_service
    tracking_service = RecommendationTracker(feature_store, metrics_collector, ab_engine)


def _wire_feature_store():
    supervisor.user_profile_agent.feature_store = feature_store
    graph_module.user_profile_agent.feature_store = feature_store
    _refresh_tracking_service()
```

Delegate the helpers instead of duplicating logic:

```python
def _collect_metrics(response: RecommendationResponse):
    for name, result in response.agent_results.items():
        metrics_collector.record_agent_call(
            agent_name=name,
            success=result.success,
            latency_ms=result.latency_ms,
            error=result.error or "",
        )


async def _record_recommendation_exposure(response: RecommendationResponse):
    await tracking_service.record_recommendation_exposure(response)


async def _record_feedback_event(event: RecommendationFeedbackEvent):
    await tracking_service.record_feedback(event)
```

Keep `_record_experiment_outcome()` focused on posterior updates plus conversion metrics only:

```python
def _record_experiment_outcome(group: str | None, success: bool, user_id: str):
    if not group:
        return
    ab_engine.record_outcome("rec_strategy", group, success)
    ab_engine.record_metric(
        "rec_strategy",
        group,
        "conversion",
        1.0 if success else 0.0,
        user_id,
    )
```

- [ ] **Step 4: Run the focused regression, then the full Python test set**

Run: `python -m pytest python/tests/test_big_market_integration.py::test_participate_flow_records_feedback -q`

Expected: `1 passed`

Run: `python -m pytest python/tests -q`

Expected: all tests under `python/tests/` pass, including the new feedback tracking suite.

- [ ] **Step 5: Commit the app wiring and regression coverage**

```bash
git add python/main.py python/tests/test_big_market_integration.py
git commit -m "feat: wire recommendation tracker into python app"
```

## Self-Review

**Spec coverage:** This plan covers event validation, deduplicated writes, grouped funnel metrics, A/B metric recording, FastAPI wiring, and regression tests around the activity participation flow. Java/Go parity and dashboard/UI rendering are intentionally out of scope.

**Placeholder scan:** No `TODO`, `TBD`, or "implement later" steps remain. Every task names exact files, commands, test snippets, and commit messages.

**Type consistency:** The plan uses one event enum (`FeedbackEventType`), one tracking entry point (`RecommendationTracker`), and one funnel vocabulary (`exposure`, `click`, `conversion`) across schemas, metrics, tests, and app wiring.

Plan complete and saved to `docs/superpowers/plans/2026-04-10-python-feedback-attribution-hardening.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

Which approach?
