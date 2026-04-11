from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from models.schemas import FeedbackEventType, RecommendationFeedbackEvent, RecommendationResponse


@dataclass(frozen=True)
class NormalizedTrackingEvent:
    behavior_type: str
    metric_event_type: str
    metric_name: str
    item_id: str
    dedupe_key: str


class RecommendationTracker:
    def __init__(self, feature_store: Any, metrics_collector: Any, ab_engine: Any):
        self.feature_store = feature_store
        self.metrics_collector = metrics_collector
        self.ab_engine = ab_engine

    async def record_recommendation_exposure(self, response: RecommendationResponse) -> None:
        for product in response.products:
            event = NormalizedTrackingEvent(
                behavior_type="view",
                metric_event_type="recommendation_exposure",
                metric_name="exposure",
                item_id=product.product_id,
                dedupe_key=f"{response.request_id}:exposure:{product.product_id}",
            )
            await self._write(
                normalized=event,
                user_id=response.user_id,
                request_id=response.request_id,
                product_id=product.product_id,
                activity_id=product.activity_id,
                sku=product.sku,
                experiment_group=response.experiment_group,
                metadata={"price": product.price},
            )

    async def record_feedback(self, event: RecommendationFeedbackEvent) -> None:
        normalized = self._normalize_feedback_event(event)
        item_id = event.product_id or (
            f"sku:{event.sku}" if event.sku is not None else f"activity:{event.activity_id}"
        )
        await self._write(
            normalized=NormalizedTrackingEvent(
                behavior_type=normalized.behavior_type,
                metric_event_type=normalized.metric_event_type,
                metric_name=normalized.metric_name,
                item_id=item_id,
                dedupe_key=f"{event.request_id}:{normalized.metric_name}:{item_id}",
            ),
            user_id=event.user_id,
            request_id=event.request_id,
            product_id=event.product_id,
            activity_id=event.activity_id,
            sku=event.sku,
            experiment_group=event.experiment_group,
            metadata=event.metadata,
        )

    async def _write(
        self,
        *,
        normalized: NormalizedTrackingEvent,
        user_id: str,
        request_id: str | None,
        product_id: str | None,
        activity_id: int | None,
        sku: int | None,
        experiment_group: str | None,
        metadata: dict[str, Any] | None,
    ) -> None:
        inserted = await self.feature_store.record_behavior(
            user_id,
            normalized.behavior_type,
            normalized.item_id,
            {
                "request_id": request_id,
                "activity_id": activity_id,
                "sku": sku,
                "experiment_group": experiment_group,
                "dedupe_key": normalized.dedupe_key,
                **(metadata or {}),
            },
        )
        if not inserted:
            return

        self.metrics_collector.record_business_event(
            normalized.metric_event_type,
            user_id=user_id,
            request_id=request_id,
            product_id=product_id or normalized.item_id,
            activity_id=activity_id,
            sku=sku,
            experiment_group=experiment_group,
            dedupe_key=normalized.dedupe_key,
        )
        if experiment_group:
            self.ab_engine.record_metric(
                "rec_strategy",
                experiment_group,
                normalized.metric_name,
                1.0,
                user_id,
            )

    def _normalize_feedback_event(self, event: RecommendationFeedbackEvent) -> NormalizedTrackingEvent:
        event_type = event.event_type
        if event_type in {FeedbackEventType.EXPOSED, FeedbackEventType.EXPOSURE, FeedbackEventType.VIEW}:
            return NormalizedTrackingEvent("view", "recommendation_exposure", "exposure", "", "")
        if event_type in {FeedbackEventType.CLICK, FeedbackEventType.CLICKED}:
            return NormalizedTrackingEvent("click", "recommendation_click", "click", "", "")
        return NormalizedTrackingEvent("purchase", "recommendation_conversion", "conversion", "", "")
