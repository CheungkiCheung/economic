import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from models.schemas import Product, RecommendationResponse, UserProfile, UserSegment
from services.growth_decision import build_growth_decision


def test_build_growth_decision_includes_incentive_and_next_action():
    response = RecommendationResponse(
        request_id="req-001",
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

    decision = build_growth_decision(
        response=response,
        user_profile=UserProfile(user_id="u1001", segments=[UserSegment.ACTIVE]),
    )

    assert decision["summary"]["positioning"] == "ai_commerce_growth_platform"
    assert decision["next_action"]["type"] == "exchange_and_draw"
    assert decision["incentive_offer"]["ready"] is True
    assert decision["recommended_items"][0]["product_id"] == "sku:101"


def test_build_growth_decision_handles_missing_quota_and_user_profile():
    response = RecommendationResponse(
        request_id="req-002",
        user_id="u1002",
        business_context={
            "activity_id": 100301,
            "remaining_quota": "not-a-number",
            "credit_balance": {"unexpected": True},
        },
    )

    decision = build_growth_decision(response=response, user_profile=None)

    assert decision["summary"]["user_segments"] == []
    assert decision["incentive_offer"]["ready"] is False
    assert decision["incentive_offer"]["remaining_quota"] == 0
    assert decision["incentive_offer"]["credit_balance"] == 0.0
    assert decision["next_action"]["type"] == "view_recommendations"


def test_build_growth_decision_treats_boolean_quota_as_not_ready():
    response = RecommendationResponse(
        request_id="req-003",
        user_id="u1003",
        products=[
            Product(
                product_id="sku:201",
                name="活动商品 SKU-201",
                category="活动商品",
                price=129.0,
                stock=10,
                sku=201,
                activity_id=100301,
            )
        ],
        business_context={
            "activity_id": 100301,
            "remaining_quota": True,
            "credit_balance": 188.0,
        },
    )

    decision = build_growth_decision(response=response)

    assert decision["incentive_offer"]["ready"] is False
    assert decision["incentive_offer"]["remaining_quota"] == 0
    assert decision["next_action"]["type"] == "view_recommendations"
