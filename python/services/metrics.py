"""
监控指标收集
- Agent调用成功率 / 延迟
- 推荐CTR / CVR / GMV
- A/B测试实验指标
"""

from __future__ import annotations

import time
from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class FunnelEventType(str, Enum):
    RECOMMENDATION_EXPOSURE = "recommendation_exposure"
    RECOMMENDATION_CLICK = "recommendation_click"
    RECOMMENDATION_CONVERSION = "recommendation_conversion"


FUNNEL_EVENT_STAGES = {
    FunnelEventType.RECOMMENDATION_EXPOSURE: "exposures",
    FunnelEventType.RECOMMENDATION_CLICK: "clicks",
    FunnelEventType.RECOMMENDATION_CONVERSION: "conversions",
}


@dataclass
class AgentMetric:
    call_count: int = 0
    success_count: int = 0
    total_latency_ms: float = 0.0
    errors: list[str] = field(default_factory=list)

    @property
    def success_rate(self) -> float:
        return self.success_count / self.call_count if self.call_count else 0.0

    @property
    def avg_latency_ms(self) -> float:
        return self.total_latency_ms / self.call_count if self.call_count else 0.0


class MetricsCollector:
    """In-memory metrics collector; swap to Prometheus in production."""

    def __init__(self):
        self._agent_metrics: dict[str, AgentMetric] = defaultdict(AgentMetric)
        self._business_events: list[dict[str, Any]] = []

    def record_agent_call(self, agent_name: str, success: bool, latency_ms: float, error: str = ""):
        m = self._agent_metrics[agent_name]
        m.call_count += 1
        if success:
            m.success_count += 1
        m.total_latency_ms += latency_ms
        if error:
            m.errors.append(error)

    def record_business_event(self, event_type: str, **kwargs: Any):
        """Record CTR/CVR/GMV events for analytics."""
        self._business_events.append({
            "type": event_type,
            "timestamp": time.time(),
            **kwargs,
        })

    def get_agent_stats(self) -> dict[str, dict[str, Any]]:
        result = {}
        for name, m in self._agent_metrics.items():
            result[name] = {
                "call_count": m.call_count,
                "success_rate": round(m.success_rate, 4),
                "avg_latency_ms": round(m.avg_latency_ms, 1),
                "recent_errors": m.errors[-5:],
            }
        return result

    def _build_funnel_dedupe_key(self, event: dict[str, Any], event_index: int) -> str:
        explicit_key = event.get("dedupe_key")
        if explicit_key:
            return str(explicit_key)

        identity_parts = [
            event.get("request_id"),
            event.get("product_id"),
            event.get("sku"),
            event.get("activity_id"),
        ]
        populated_parts = [str(part) for part in identity_parts if part not in (None, "")]
        if populated_parts:
            return ":".join(populated_parts)

        return f"event_index:{event_index}"

    def get_business_stats(self) -> dict[str, Any]:
        by_type: dict[str, list[dict[str, Any]]] = defaultdict(list)
        funnels: dict[str, dict[str, int]] = defaultdict(
            lambda: {"exposures": 0, "clicks": 0, "conversions": 0}
        )
        seen: dict[str, set[str]] = defaultdict(set)

        for event_index, event in enumerate(self._business_events):
            by_type[event["type"]].append(event)

            try:
                event_type = FunnelEventType(event["type"])
            except ValueError:
                continue

            stage = FUNNEL_EVENT_STAGES[event_type]

            group = event.get("experiment_group") or "unknown"
            dedupe_key = self._build_funnel_dedupe_key(event, event_index)
            stage_key = f"{stage}:{dedupe_key}"
            if stage_key in seen[group]:
                continue

            seen[group].add(stage_key)
            funnels[group][stage] += 1

        stats = {
            "by_type": {
                event_type: {"count": len(events)}
                for event_type, events in by_type.items()
            },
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
                "conversion_per_exposure": round(conversions / exposures, 4)
                if exposures
                else 0.0,
            }
        return stats
