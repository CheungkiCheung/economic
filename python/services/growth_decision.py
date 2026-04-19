from __future__ import annotations

from models.schemas import RecommendationResponse, UserProfile


def _coerce_int(value: object) -> int:
    if isinstance(value, bool):
        return 0
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _coerce_float(value: object) -> float:
    if isinstance(value, bool):
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def build_growth_decision(
    response: RecommendationResponse,
    user_profile: UserProfile | None = None,
) -> dict:
    business_context = response.business_context or {}
    remaining_quota = _coerce_int(business_context.get("remaining_quota"))
    credit_balance = _coerce_float(business_context.get("credit_balance"))
    recommended_items = [product.model_dump() for product in response.products]
    has_recommendations = bool(recommended_items)
    ready = has_recommendations and remaining_quota > 0

    return {
        "summary": {
            "positioning": "ai_commerce_growth_platform",
            "request_id": response.request_id,
            "user_id": response.user_id,
            "experiment_group": response.experiment_group,
            "user_segments": [
                segment.value for segment in (user_profile.segments if user_profile else [])
            ],
        },
        "recommended_items": recommended_items,
        "incentive_offer": {
            "activity_id": business_context.get("activity_id"),
            "ready": ready,
            "remaining_quota": remaining_quota,
            "credit_balance": credit_balance,
        },
        "next_action": {
            "type": "exchange_and_draw" if ready else "view_recommendations",
            "label": "立即兑换并抽奖" if ready else "查看推荐详情",
        },
        "explanation": {
            "marketing_copies": response.marketing_copies,
            "business_context": business_context,
        },
    }
