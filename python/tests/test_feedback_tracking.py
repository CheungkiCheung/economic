import os
import sys
import asyncio

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pydantic import ValidationError

from models.schemas import (
    FeedbackEventType,
    Product,
    RecommendationFeedbackEvent,
    RecommendationResponse,
)
from services.ab_test import ABTestEngine
from services.feature_store import FeatureStore
from services.metrics import MetricsCollector
from services.recommendation_tracking import RecommendationTracker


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

    assert stats["by_type"]["recommendation_exposure"]["count"] == 1
    assert stats["by_type"]["recommendation_click"]["count"] == 1
    assert stats["by_type"]["recommendation_conversion"]["count"] == 1
    assert stats["funnels"]["control"]["exposures"] == 1
    assert stats["funnels"]["control"]["clicks"] == 1
    assert stats["funnels"]["control"]["conversions"] == 1
    assert stats["funnels"]["control"]["ctr"] == 1.0
    assert stats["funnels"]["control"]["cvr"] == 1.0
    assert stats["funnels"]["control"]["conversion_per_exposure"] == 1.0


def test_metrics_collector_dedupes_funnel_events_when_dedupe_key_is_present():
    collector = MetricsCollector()
    collector.record_business_event(
        "recommendation_exposure",
        experiment_group="control",
        dedupe_key="req-1:exposure:sku:101",
    )
    collector.record_business_event(
        "recommendation_exposure",
        experiment_group="control",
        dedupe_key="req-1:exposure:sku:101",
    )

    stats = collector.get_business_stats()

    assert stats["by_type"]["recommendation_exposure"]["count"] == 2
    assert stats["funnels"]["control"]["exposures"] == 1
    assert stats["funnels"]["control"]["ctr"] == 0.0
    assert stats["funnels"]["control"]["conversion_per_exposure"] == 0.0


def test_metrics_collector_keeps_sparse_identifier_events_distinct():
    collector = MetricsCollector()
    collector.record_business_event(
        "recommendation_exposure",
        experiment_group="control",
    )
    collector.record_business_event(
        "recommendation_exposure",
        experiment_group="control",
    )

    stats = collector.get_business_stats()

    assert stats["by_type"]["recommendation_exposure"]["count"] == 2
    assert stats["funnels"]["control"]["exposures"] == 2
    assert stats["funnels"]["control"]["ctr"] == 0.0


def test_metrics_collector_returns_empty_summary_without_events():
    collector = MetricsCollector()

    assert collector.get_business_stats() == {"by_type": {}, "funnels": {}}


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
