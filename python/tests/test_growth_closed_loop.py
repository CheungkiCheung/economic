import os
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import main as main_app
from models.schemas import Product, RecommendationResponse
from services.ab_test import ABTestEngine
from services.big_market import DrawResult
from services.feature_store import FeatureStore
from services.metrics import MetricsCollector


def test_api_closed_loop_records_feedback_metrics_and_evaluation(monkeypatch):
    client = TestClient(main_app.app)

    class FakeBigMarket:
        async def armory(self, activity_id: int) -> bool:
            return True

        async def exchange_sku(self, user_id: str, sku: int) -> bool:
            return True

        async def draw(self, user_id: str, activity_id: int) -> DrawResult:
            return DrawResult(award_id=201, award_title="满减券", award_index=1)

    async def fake_recommend(request):
        response = RecommendationResponse(
            request_id="req-closed-loop",
            user_id=request.user_id,
            products=[
                Product(
                    product_id="sku:101",
                    name="活动商品 SKU-101",
                    category="活动商品",
                    price=99.0,
                    stock=20,
                    sku=101,
                    activity_id=100301,
                    metadata={"credit_affordable": True, "quota_available": 2},
                )
            ],
            marketing_copies=[{"product_id": "sku:101", "title": "积分兑换后可立即抽奖"}],
            experiment_group="growth_ai",
            business_context={
                "activity_id": 100301,
                "credit_balance": 188.0,
                "remaining_quota": 2,
                "sku_count": 1,
            },
        )
        response.growth_decision = {
            "summary": {
                "positioning": "ai_commerce_growth_platform",
                "request_id": response.request_id,
                "user_id": response.user_id,
                "experiment_group": response.experiment_group,
                "user_segments": ["active"],
            },
            "recommended_items": [product.model_dump() for product in response.products],
            "incentive_offer": {
                "activity_id": 100301,
                "ready": True,
                "remaining_quota": 2,
                "credit_balance": 188.0,
            },
            "next_action": {"type": "exchange_and_draw", "label": "立即兑换并抽奖"},
            "explanation": {
                "marketing_copies": response.marketing_copies,
                "business_context": response.business_context,
            },
        }
        return response

    previous_feature_store = main_app.feature_store
    previous_metrics_collector = main_app.metrics_collector
    previous_ab_engine = main_app.ab_engine
    previous_tracking_service = main_app.tracking_service

    main_app.feature_store = FeatureStore(ttl=3600)
    main_app.metrics_collector = MetricsCollector()
    main_app.ab_engine = ABTestEngine()
    main_app._refresh_tracking_service()

    monkeypatch.setattr(main_app, "big_market_service", FakeBigMarket())
    monkeypatch.setattr(main_app.supervisor, "recommend", fake_recommend)

    try:
        decision_response = client.post(
            "/api/v1/growth/decision",
            json={
                "user_id": "u-closed-loop",
                "scene": "activity_page",
                "num_items": 1,
                "channel": "c01",
                "source": "s01",
                "context": {},
            },
        )
        assert decision_response.status_code == 200
        decision = decision_response.json()
        assert decision["next_action"]["type"] == "exchange_and_draw"
        assert main_app.metrics_collector.get_business_stats()["funnels"] == {}

        exposure_response = client.post(
            "/api/v1/recommend/feedback",
            json={
                "user_id": "u-closed-loop",
                "request_id": "req-closed-loop",
                "product_id": "sku:101",
                "activity_id": 100301,
                "sku": 101,
                "event_type": "exposure",
                "experiment_group": "growth_ai",
            },
        )
        assert exposure_response.status_code == 200

        participate_response = client.post(
            "/api/v1/activity/participate",
            json={
                "user_id": "u-closed-loop",
                "activity_id": 100301,
                "sku": 101,
                "product_id": "sku:101",
                "request_id": "req-closed-loop",
                "experiment_group": "growth_ai",
                "auto_draw": True,
                "metadata": {"product_amount": 99, "product_name": "活动商品 SKU-101"},
            },
        )
        assert participate_response.status_code == 200
        assert participate_response.json()["success"] is True
        assert participate_response.json()["exchange_success"] is True
        assert participate_response.json()["draw_success"] is True

        metrics_response = client.get("/api/v1/metrics")
        assert metrics_response.status_code == 200
        funnel = metrics_response.json()["business"]["funnels"]["growth_ai"]
        assert funnel["exposures"] == 1
        assert funnel["clicks"] == 1
        assert funnel["conversions"] == 1
        assert funnel["ctr"] == 1.0
        assert funnel["cvr"] == 1.0

        evaluation_response = client.post(
            "/api/v1/growth/evaluate",
            json={
                "user_id": "u-closed-loop",
                "scene": "activity_page",
                "num_items": 1,
                "channel": "c01",
                "source": "s01",
                "context": {},
            },
        )
        assert evaluation_response.status_code == 200
        evaluation = evaluation_response.json()["evaluation"]
        assert evaluation["passed"] is True
        assert evaluation["score"] == 1.0
    finally:
        main_app.feature_store = previous_feature_store
        main_app.metrics_collector = previous_metrics_collector
        main_app.ab_engine = previous_ab_engine
        main_app.tracking_service = previous_tracking_service
