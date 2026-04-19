import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from services.growth_evaluation import evaluate_growth_decision


def _valid_exchange_decision():
    return {
        "summary": {
            "request_id": "req-001",
            "user_id": "u1001",
            "experiment_group": "growth_ai",
        },
        "recommended_items": [
            {
                "product_id": "sku:101",
                "name": "活动商品 SKU-101",
                "stock": 20,
                "sku": 101,
                "activity_id": 100301,
                "metadata": {"credit_affordable": True},
            }
        ],
        "incentive_offer": {
            "ready": True,
            "remaining_quota": 2,
            "credit_balance": 188.0,
        },
        "next_action": {"type": "exchange_and_draw", "label": "立即兑换并抽奖"},
    }


def test_evaluate_growth_decision_passes_valid_exchange_decision():
    result = evaluate_growth_decision(_valid_exchange_decision())

    assert result["passed"] is True
    assert result["grade"] == "pass"
    assert result["score"] == 1.0
    assert result["summary"]["failed_count"] == 0
    assert result["summary"]["warn_count"] == 0
    assert {check["id"] for check in result["checks"]} >= {
        "recommendations_present",
        "recommended_item_identity",
        "exchange_requires_ready_incentive",
        "experiment_group_present",
    }


def test_evaluate_growth_decision_flags_unavailable_incentive_for_exchange_action():
    decision = _valid_exchange_decision()
    decision["incentive_offer"] = {
        "ready": False,
        "remaining_quota": 0,
        "credit_balance": 188.0,
    }

    result = evaluate_growth_decision(decision)

    assert result["passed"] is False
    assert result["grade"] == "fail"
    exchange_check = next(
        check
        for check in result["checks"]
        if check["id"] == "exchange_requires_ready_incentive"
    )
    assert exchange_check["status"] == "fail"
    assert result["summary"]["failed_count"] >= 1
    assert result["score"] < 1.0


def test_evaluate_growth_decision_flags_invalid_recommended_items():
    decision = _valid_exchange_decision()
    decision["recommended_items"] = [
        {
            "name": "缺少商品 ID",
            "stock": 0,
            "metadata": {"credit_affordable": False},
        }
    ]
    decision["summary"]["experiment_group"] = ""

    result = evaluate_growth_decision(decision)

    checks_by_id = {check["id"]: check for check in result["checks"]}
    assert result["passed"] is False
    assert checks_by_id["recommended_item_identity"]["status"] == "fail"
    assert checks_by_id["recommended_item_stock"]["status"] == "fail"
    assert checks_by_id["recommended_item_affordability"]["status"] == "warn"
    assert checks_by_id["experiment_group_present"]["status"] == "warn"
    assert result["summary"]["failed_count"] == 2
    assert result["summary"]["warn_count"] == 2
