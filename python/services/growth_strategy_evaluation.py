from __future__ import annotations

from typing import Any

from services.growth_evaluation import FAIL, WARN, evaluate_growth_decision


def _next_action_type(decision: dict) -> str:
    next_action = decision.get("next_action")
    if not isinstance(next_action, dict):
        return ""
    return str(next_action.get("type") or "")


def _recommended_items(decision: dict) -> list[dict]:
    items = decision.get("recommended_items")
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict)]


def _attribution_ready(decision: dict) -> bool:
    summary = decision.get("summary") if isinstance(decision.get("summary"), dict) else {}
    experiment_group = str(summary.get("experiment_group") or "").strip()
    items = _recommended_items(decision)
    return bool(experiment_group) and bool(items) and all(
        str(item.get("product_id") or "").strip() for item in items
    )


def _conversion_ready(decision: dict, expected_next_action: str) -> bool:
    if expected_next_action != "exchange_and_draw":
        return _next_action_type(decision) == expected_next_action

    incentive = (
        decision.get("incentive_offer")
        if isinstance(decision.get("incentive_offer"), dict)
        else {}
    )
    if incentive.get("ready") is not True:
        return False
    try:
        return float(incentive.get("remaining_quota") or 0) > 0
    except (TypeError, ValueError):
        return False


def _collect_issues(
    evaluation: dict,
    *,
    action_matched: bool,
    attribution_ready: bool,
    conversion_ready: bool,
) -> list[dict]:
    issues = [
        {
            "id": check["id"],
            "status": check["status"],
            "message": check["message"],
        }
        for check in evaluation.get("checks", [])
        if check.get("status") in {FAIL, WARN}
    ]
    if not action_matched:
        issues.append({
            "id": "next_action_mismatch",
            "status": FAIL,
            "message": "策略输出的下一步动作没有命中当前业务目标。",
        })
    if not attribution_ready:
        issues.append({
            "id": "attribution_not_ready",
            "status": WARN,
            "message": "策略输出缺少实验分组或商品归因字段，线上效果难以解释。",
        })
    if not conversion_ready:
        issues.append({
            "id": "conversion_not_ready",
            "status": WARN,
            "message": "策略输出不满足当前样例的转化前置条件。",
        })
    return issues


def _score_strategy_case(decision: dict, expected_next_action: str) -> dict:
    evaluation = evaluate_growth_decision(decision)
    action_matched = _next_action_type(decision) == expected_next_action
    attribution_ready = _attribution_ready(decision)
    conversion_ready = _conversion_ready(decision, expected_next_action)

    score = round(
        evaluation["score"] * 0.45
        + (1.0 if action_matched else 0.0) * 0.25
        + (1.0 if conversion_ready else 0.0) * 0.20
        + (1.0 if attribution_ready else 0.0) * 0.10,
        4,
    )
    issues = _collect_issues(
        evaluation,
        action_matched=action_matched,
        attribution_ready=attribution_ready,
        conversion_ready=conversion_ready,
    )

    return {
        "score": score,
        "passed": evaluation["passed"] and action_matched and conversion_ready,
        "evaluation_score": evaluation["score"],
        "action_matched": action_matched,
        "attribution_ready": attribution_ready,
        "conversion_ready": conversion_ready,
        "issues": issues,
    }


def _average(values: list[float]) -> float:
    return round(sum(values) / len(values), 4) if values else 0.0


def compare_growth_strategies(cases: list[dict[str, Any]]) -> dict:
    """Compare fixed-rule and growth-decision variants on deterministic samples."""
    case_results = []
    strategy_scores: dict[str, list[float]] = {}

    for case in cases:
        expected_next_action = str(case.get("expected_next_action") or "")
        strategies = case.get("strategies") if isinstance(case.get("strategies"), dict) else {}
        evaluated_strategies = {}

        for strategy_name, decision in strategies.items():
            result = _score_strategy_case(decision, expected_next_action)
            evaluated_strategies[strategy_name] = result
            strategy_scores.setdefault(strategy_name, []).append(result["score"])

        case_results.append({
            "case_id": case.get("case_id"),
            "expected_next_action": expected_next_action,
            "strategies": evaluated_strategies,
        })

    strategy_summary = {
        strategy_name: {
            "average_score": _average(scores),
            "case_count": len(scores),
        }
        for strategy_name, scores in strategy_scores.items()
    }
    winner = ""
    if strategy_summary:
        winner = max(
            strategy_summary.items(),
            key=lambda item: (item[1]["average_score"], item[0]),
        )[0]

    improvements = {}
    if "fixed_rule" in strategy_summary:
        baseline_score = strategy_summary["fixed_rule"]["average_score"]
        for strategy_name, summary in strategy_summary.items():
            if strategy_name == "fixed_rule":
                continue
            improvements[f"{strategy_name}_vs_fixed_rule"] = {
                "score_lift": round(summary["average_score"] - baseline_score, 4),
                "relative_lift": round(
                    (summary["average_score"] - baseline_score) / baseline_score,
                    4,
                )
                if baseline_score
                else 0.0,
            }

    return {
        "summary": {
            "case_count": len(cases),
            "strategy_count": len(strategy_summary),
        },
        "winner": winner,
        "strategies": strategy_summary,
        "improvements": improvements,
        "case_results": case_results,
    }
