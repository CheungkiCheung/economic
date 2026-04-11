"""
实时特征存储服务
- Redis Sorted Set 存储用户行为序列 (score=timestamp)
- 滑动窗口计算实时特征 (1h/24h/7d)
- 离线+在线特征合并
- RFM模型计算
"""

from __future__ import annotations

import json
import time
from collections import defaultdict
from typing import Any

import structlog

logger = structlog.get_logger()


class FeatureStore:
    """Redis-backed real-time feature store for user behavior and profiles."""

    def __init__(self, redis_client: Any = None, ttl: int = 86400):
        self.redis = redis_client
        self.ttl = ttl
        self._memory_events: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self._memory_profiles: dict[str, dict[str, Any]] = {}
        self._memory_dedupe: dict[str, float] = {}

    # ---------- behavior tracking ----------

    async def record_behavior(
        self, user_id: str, behavior_type: str, item_id: str, metadata: dict | None = None
    ) -> bool:
        """Append a behavior event to user's sorted set (score = timestamp)."""
        payload = {"item_id": item_id, "ts": time.time(), **(metadata or {})}
        key = f"behavior:{user_id}:{behavior_type}"
        dedupe_key = payload.get("dedupe_key")
        if dedupe_key and not await self._claim_dedupe_key(key, dedupe_key):
            return False

        if not self.redis:
            self._memory_events[key].append(payload)
            cutoff = time.time() - self.ttl
            self._memory_events[key] = [
                event for event in self._memory_events[key] if event.get("ts", 0) >= cutoff
            ]
            return True

        payload_json = json.dumps(payload)
        await self.redis.zadd(key, {payload_json: time.time()})
        await self.redis.expire(key, self.ttl)
        return True

    async def _claim_dedupe_key(self, key: str, dedupe_key: str) -> bool:
        store_key = f"{key}:dedupe:{dedupe_key}"
        now = time.time()
        if not self.redis:
            cutoff = now - self.ttl
            self._memory_dedupe = {
                existing_key: ts for existing_key, ts in self._memory_dedupe.items() if ts >= cutoff
            }
            if store_key in self._memory_dedupe:
                return False
            self._memory_dedupe[store_key] = now
            return True

        inserted = await self.redis.set(store_key, "1", ex=self.ttl, nx=True)
        return bool(inserted)

    async def get_recent_behaviors(
        self, user_id: str, behavior_type: str, window_seconds: int = 3600
    ) -> list[dict]:
        """Retrieve behaviors within a sliding time window."""
        if not self.redis:
            key = f"behavior:{user_id}:{behavior_type}"
            cutoff = time.time() - window_seconds
            return [
                event for event in self._memory_events.get(key, []) if event.get("ts", 0) >= cutoff
            ]
        key = f"behavior:{user_id}:{behavior_type}"
        cutoff = time.time() - window_seconds
        raw_items = await self.redis.zrangebyscore(key, cutoff, "+inf")
        return [json.loads(item) for item in raw_items]

    # ---------- real-time features ----------

    async def get_user_features(self, user_id: str) -> dict[str, Any]:
        """Build aggregated feature vector from recent behaviors."""
        views_1h = await self.get_recent_behaviors(user_id, "view", 3600)
        views_24h = await self.get_recent_behaviors(user_id, "view", 86400)
        clicks_1h = await self.get_recent_behaviors(user_id, "click", 3600)
        purchases_7d = await self.get_recent_behaviors(user_id, "purchase", 604800)
        draws_7d = await self.get_recent_behaviors(user_id, "draw", 604800)

        recent_view_items = [v.get("item_id", "") for v in views_24h[-20:]]
        recent_purchase_items = [p.get("item_id", "") for p in purchases_7d[-10:]]
        recent_draw_awards = [str(d.get("award_id", "")) for d in draws_7d[-10:] if d.get("award_id")]

        rfm = await self._compute_rfm(user_id, purchases_7d)

        profile_key = f"profile:{user_id}"
        offline_tags = {}
        if self.redis:
            raw = await self.redis.get(profile_key)
            if raw:
                offline_tags = json.loads(raw)
        else:
            offline_tags = self._memory_profiles.get(profile_key, {})

        return {
            "user_id": user_id,
            "view_count_1h": len(views_1h),
            "view_count_24h": len(views_24h),
            "click_count_1h": len(clicks_1h),
            "purchase_count_7d": len(purchases_7d),
            "draw_count_7d": len(draws_7d),
            "recent_views": recent_view_items,
            "recent_purchases": recent_purchase_items,
            "recent_draw_awards": recent_draw_awards,
            "rfm": rfm,
            "offline_tags": offline_tags,
        }

    # ---------- RFM model ----------

    async def _compute_rfm(self, user_id: str, purchases: list[dict]) -> dict[str, float]:
        """
        Recency / Frequency / Monetary scoring (normalised 0-1).
        Without full data we use heuristics.
        """
        if not purchases:
            return {"recency": 0.0, "frequency": 0.0, "monetary": 0.0}

        now = time.time()
        latest_ts = max(p.get("ts", 0) for p in purchases)
        days_since = (now - latest_ts) / 86400

        recency = max(0.0, 1.0 - days_since / 30.0)
        frequency = min(1.0, len(purchases) / 10.0)
        avg_amount = sum(p.get("amount", 100) for p in purchases) / len(purchases)
        monetary = min(1.0, avg_amount / 1000.0)

        return {
            "recency": round(recency, 3),
            "frequency": round(frequency, 3),
            "monetary": round(monetary, 3),
        }

    # ---------- offline merge ----------

    async def merge_offline_tags(self, user_id: str, tags: dict[str, Any]):
        """Write offline (batch-computed) tags so the profile agent can read them."""
        if not self.redis:
            self._memory_profiles[f"profile:{user_id}"] = tags
            return
        key = f"profile:{user_id}"
        await self.redis.set(key, json.dumps(tags), ex=self.ttl)
