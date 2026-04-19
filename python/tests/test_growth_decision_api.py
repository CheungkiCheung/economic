import os
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import main as main_app
from models.schemas import Product, RecommendationResponse


def test_growth_decision_endpoint_returns_summary_without_tracking_side_effects(
    monkeypatch,
):
    client = TestClient(main_app.app)
    counters = {
        "recommend": 0,
        "collect_metrics": 0,
        "record_exposure": 0,
    }

    async def fake_recommend(_request):
        counters["recommend"] += 1
        response = RecommendationResponse(
            request_id="req-002",
            user_id="u1001",
            products=[
                Product(
                    product_id="sku:101",
                    name="活动商品 SKU-101",
                    category="活动商品",
                    price=99.0,
                    stock=20,
                    sku=101,
                    activity_id=100301,
                )
            ],
        )
        response.growth_decision = {
            "summary": {
                "positioning": "ai_commerce_growth_platform",
                "request_id": "req-002",
                "user_id": "u1001",
            },
            "recommended_items": [{"product_id": "sku:101"}],
            "incentive_offer": {"ready": True},
            "next_action": {"type": "exchange_and_draw"},
            "explanation": {},
        }
        return response

    def fake_collect_metrics(_response):
        counters["collect_metrics"] += 1

    async def fake_record_recommendation_exposure(_response):
        counters["record_exposure"] += 1

    monkeypatch.setattr(main_app.supervisor, "recommend", fake_recommend)
    monkeypatch.setattr(main_app, "_collect_metrics", fake_collect_metrics)
    monkeypatch.setattr(
        main_app,
        "_record_recommendation_exposure",
        fake_record_recommendation_exposure,
    )

    response = client.post(
        "/api/v1/growth/decision",
        json={
            "user_id": "u1001",
            "scene": "activity_page",
            "num_items": 3,
            "channel": "c01",
            "source": "s01",
            "activity_id": 100401,
            "context": {},
        },
    )

    assert response.status_code == 200
    assert response.json()["summary"]["positioning"] == "ai_commerce_growth_platform"
    assert response.json()["next_action"]["type"] == "exchange_and_draw"
    assert counters == {
        "recommend": 1,
        "collect_metrics": 0,
        "record_exposure": 0,
    }


def test_growth_evaluation_endpoint_returns_decision_and_eval_without_tracking(
    monkeypatch,
):
    client = TestClient(main_app.app)
    counters = {
        "recommend": 0,
        "collect_metrics": 0,
        "record_exposure": 0,
    }

    async def fake_recommend(_request):
        counters["recommend"] += 1
        response = RecommendationResponse(
            request_id="req-003",
            user_id="u1001",
            products=[
                Product(
                    product_id="sku:101",
                    name="活动商品 SKU-101",
                    category="活动商品",
                    price=99.0,
                    stock=20,
                    sku=101,
                    activity_id=100301,
                )
            ],
        )
        response.growth_decision = {
            "summary": {
                "positioning": "ai_commerce_growth_platform",
                "request_id": "req-003",
                "user_id": "u1001",
                "experiment_group": "growth_ai",
            },
            "recommended_items": [
                {
                    "product_id": "sku:101",
                    "stock": 20,
                    "metadata": {"credit_affordable": True},
                }
            ],
            "incentive_offer": {"ready": True, "remaining_quota": 2},
            "next_action": {"type": "exchange_and_draw"},
            "explanation": {},
        }
        return response

    def fake_collect_metrics(_response):
        counters["collect_metrics"] += 1

    async def fake_record_recommendation_exposure(_response):
        counters["record_exposure"] += 1

    monkeypatch.setattr(main_app.supervisor, "recommend", fake_recommend)
    monkeypatch.setattr(main_app, "_collect_metrics", fake_collect_metrics)
    monkeypatch.setattr(
        main_app,
        "_record_recommendation_exposure",
        fake_record_recommendation_exposure,
    )

    response = client.post(
        "/api/v1/growth/evaluate",
        json={
            "user_id": "u1001",
            "scene": "activity_page",
            "num_items": 3,
            "channel": "c01",
            "source": "s01",
            "activity_id": 100401,
            "context": {},
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["decision"]["summary"]["request_id"] == "req-003"
    assert payload["evaluation"]["passed"] is True
    assert payload["evaluation"]["score"] == 1.0
    assert counters == {
        "recommend": 1,
        "collect_metrics": 0,
        "record_exposure": 0,
    }
