from __future__ import annotations

from typing import Any

PASS = "pass"
WARN = "warn"
FAIL = "fail"


def _as_list(value: Any) -> list[dict]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _coerce_positive_number(value: Any) -> float:
    if isinstance(value, bool):
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _check(check_id: str, status: str, message: str, details: dict | None = None) -> dict:
    return {
        "id": check_id,
        "status": status,
        "message": message,
        "details": dict(details or {}),
    }


def _evaluate_recommendations(recommended_items: list[dict]) -> list[dict]:
    if not recommended_items:
        return [
            _check(
                "recommendations_present",
                FAIL,
                "增长决策没有返回推荐商品，无法形成推荐到激励的闭环。",
            ),
            _check(
                "recommended_item_identity",
                FAIL,
                "推荐商品缺少可归因的 product_id。",
            ),
            _check(
                "recommended_item_stock",
                FAIL,
                "推荐商品没有可售库存。",
            ),
            _check(
                "recommended_item_affordability",
                PASS,
                "未发现积分余额不可承受的推荐商品。",
            ),
        ]

    missing_identity = [
        index
        for index, item in enumerate(recommended_items)
        if not str(item.get("product_id") or "").strip()
    ]
    unavailable_stock = [
        index
        for index, item in enumerate(recommended_items)
        if _coerce_positive_number(item.get("stock")) <= 0
    ]
    unaffordable_items = [
        index
        for index, item in enumerate(recommended_items)
        if isinstance(item.get("metadata"), dict)
        and item["metadata"].get("credit_affordable") is False
    ]

    return [
        _check(
            "recommendations_present",
            PASS,
            "增长决策返回了可展示的推荐商品。",
            {"item_count": len(recommended_items)},
        ),
        _check(
            "recommended_item_identity",
            FAIL if missing_identity else PASS,
            "存在缺少 product_id 的推荐商品。"
            if missing_identity
            else "推荐商品具备 product_id，可用于曝光、点击、转化归因。",
            {"invalid_indexes": missing_identity},
        ),
        _check(
            "recommended_item_stock",
            FAIL if unavailable_stock else PASS,
            "存在库存不可用的推荐商品。"
            if unavailable_stock
            else "推荐商品库存可用。",
            {"invalid_indexes": unavailable_stock},
        ),
        _check(
            "recommended_item_affordability",
            WARN if unaffordable_items else PASS,
            "存在积分余额不可承受的推荐商品，建议降级为浏览推荐或更换 SKU。"
            if unaffordable_items
            else "未发现积分余额不可承受的推荐商品。",
            {"warn_indexes": unaffordable_items},
        ),
    ]


def _evaluate_exchange_action(decision: dict) -> dict:
    next_action = decision.get("next_action") if isinstance(decision.get("next_action"), dict) else {}
    incentive = (
        decision.get("incentive_offer")
        if isinstance(decision.get("incentive_offer"), dict)
        else {}
    )
    action_type = next_action.get("type")
    ready = incentive.get("ready") is True
    remaining_quota = _coerce_positive_number(incentive.get("remaining_quota"))

    if action_type != "exchange_and_draw":
        return _check(
            "exchange_requires_ready_incentive",
            PASS,
            "当前动作不是兑换抽奖，不需要强制校验激励可用性。",
            {"action_type": action_type},
        )

    is_valid = ready and remaining_quota > 0
    return _check(
        "exchange_requires_ready_incentive",
        PASS if is_valid else FAIL,
        "兑换抽奖动作具备可用激励和剩余额度。"
        if is_valid
        else "兑换抽奖动作要求 incentive_offer.ready=true 且 remaining_quota>0。",
        {"ready": ready, "remaining_quota": remaining_quota},
    )


def _evaluate_experiment_group(decision: dict) -> dict:
    summary = decision.get("summary") if isinstance(decision.get("summary"), dict) else {}
    experiment_group = str(summary.get("experiment_group") or "").strip()

    return _check(
        "experiment_group_present",
        PASS if experiment_group else WARN,
        "增长决策携带实验分组，可用于 AB 归因。"
        if experiment_group
        else "增长决策缺少实验分组，线上效果只能做整体归因。",
        {"experiment_group": experiment_group},
    )


def _summarize_checks(checks: list[dict]) -> dict:
    failed_count = sum(1 for check in checks if check["status"] == FAIL)
    warn_count = sum(1 for check in checks if check["status"] == WARN)
    passed_count = sum(1 for check in checks if check["status"] == PASS)
    weighted_points = passed_count + warn_count * 0.5
    score = round(weighted_points / len(checks), 4) if checks else 0.0

    return {
        "checked_count": len(checks),
        "passed_count": passed_count,
        "failed_count": failed_count,
        "warn_count": warn_count,
        "score": score,
    }


def evaluate_growth_decision(decision: dict) -> dict:
    """Evaluate a growth decision with deterministic, interview-friendly checks."""
    if not isinstance(decision, dict):
        checks = [
            _check(
                "decision_shape",
                FAIL,
                "增长决策必须是 dict 结构，才能进行规则评测。",
            )
        ]
    else:
        recommended_items = _as_list(decision.get("recommended_items"))
        checks = [
            *_evaluate_recommendations(recommended_items),
            _evaluate_exchange_action(decision),
            _evaluate_experiment_group(decision),
        ]

    summary = _summarize_checks(checks)
    passed = summary["failed_count"] == 0 and summary["score"] >= 0.8
    grade = FAIL if summary["failed_count"] else WARN if summary["warn_count"] else PASS

    return {
        "passed": passed,
        "grade": grade,
        "score": summary["score"],
        "summary": summary,
        "checks": checks,
    }
