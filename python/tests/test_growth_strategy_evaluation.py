import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from services.growth_strategy_evaluation import compare_growth_strategies


def _base_decision(next_action_type="view_recommendations", ready=False, quota=0):
    return {
        "summary": {
            "request_id": "req-eval-001",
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
            "ready": ready,
            "remaining_quota": quota,
            "credit_balance": 188.0,
        },
        "next_action": {"type": next_action_type},
    }


def test_compare_growth_strategies_scores_growth_decision_above_fixed_rule():
    cases = [
        {
            "case_id": "ready_user_should_exchange",
            "expected_next_action": "exchange_and_draw",
            "strategies": {
                "fixed_rule": _base_decision(),
                "growth_decision": _base_decision(
                    next_action_type="exchange_and_draw",
                    ready=True,
                    quota=2,
                ),
            },
        }
    ]

    report = compare_growth_strategies(cases)

    assert report["winner"] == "growth_decision"
    assert report["summary"]["case_count"] == 1
    assert report["strategies"]["growth_decision"]["average_score"] == 1.0
    assert report["strategies"]["fixed_rule"]["average_score"] < 1.0
    assert report["improvements"]["growth_decision_vs_fixed_rule"]["score_lift"] > 0
    assert report["case_results"][0]["strategies"]["fixed_rule"]["action_matched"] is False
    assert report["case_results"][0]["strategies"]["growth_decision"]["action_matched"] is True
    assert any(
        issue["id"] == "next_action_mismatch"
        for issue in report["case_results"][0]["strategies"]["fixed_rule"]["issues"]
    )


def test_compare_growth_strategies_flags_attribution_and_constraint_issues():
    invalid_decision = _base_decision(next_action_type="exchange_and_draw", ready=False, quota=0)
    invalid_decision["recommended_items"][0]["product_id"] = ""
    invalid_decision["summary"]["experiment_group"] = ""

    cases = [
        {
            "case_id": "bad_growth_output",
            "expected_next_action": "exchange_and_draw",
            "strategies": {"growth_decision": invalid_decision},
        }
    ]

    report = compare_growth_strategies(cases)

    result = report["case_results"][0]["strategies"]["growth_decision"]
    assert result["passed"] is False
    assert result["action_matched"] is True
    assert result["attribution_ready"] is False
    assert result["conversion_ready"] is False
    assert {issue["id"] for issue in result["issues"]} >= {
        "recommended_item_identity",
        "experiment_group_present",
        "exchange_requires_ready_incentive",
    }
