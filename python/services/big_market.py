from __future__ import annotations

import asyncio
import time
from typing import Any, Callable
from urllib.parse import urlsplit, urlunsplit

import httpx
import structlog
from pydantic import BaseModel, Field

from config import get_settings
from models.schemas import Product

logger = structlog.get_logger()

SUCCESS_CODE = "0000"


class BigMarketCircuitOpenError(httpx.TransportError):
    """Raised when the big-market circuit is open and a request is short-circuited."""


def normalize_loopback_base_url(base_url: str) -> str:
    parsed = urlsplit(base_url)
    if parsed.hostname != "localhost":
        return base_url

    netloc = "127.0.0.1"
    if parsed.port:
        netloc = f"{netloc}:{parsed.port}"

    return urlunsplit((parsed.scheme, netloc, parsed.path, parsed.query, parsed.fragment))


class ActivityCountSnapshot(BaseModel):
    total_count: int = 0
    day_count: int = 0
    month_count: int = 0


class ActivitySkuSnapshot(BaseModel):
    sku: int
    activity_id: int
    activity_count_id: int | None = None
    stock_count: int = 0
    stock_count_surplus: int = 0
    product_amount: float = 0.0
    activity_count: ActivityCountSnapshot = Field(default_factory=ActivityCountSnapshot)


class ActivityAccountSnapshot(BaseModel):
    total_count: int = 0
    total_count_surplus: int = 0
    day_count: int = 0
    day_count_surplus: int = 0
    month_count: int = 0
    month_count_surplus: int = 0

    @property
    def remaining_quota(self) -> int:
        return min(self.total_count_surplus, self.day_count_surplus, self.month_count_surplus)


class BigMarketSnapshot(BaseModel):
    user_id: str
    activity_id: int
    channel: str | None = None
    source: str | None = None
    sku_products: list[ActivitySkuSnapshot] = Field(default_factory=list)
    user_activity_account: ActivityAccountSnapshot | None = None
    credit_balance: float | None = None


class DrawResult(BaseModel):
    award_id: int | None = None
    award_title: str | None = None
    award_index: int | None = None


class BigMarketService:
    def __init__(
        self,
        base_url: str | None = None,
        api_version: str | None = None,
        timeout_seconds: float | None = None,
        enabled: bool | None = None,
        circuit_failure_threshold: int | None = None,
        circuit_reset_seconds: float | None = None,
        client_factory: Callable[[], httpx.AsyncClient] | None = None,
        clock: Callable[[], float] | None = None,
    ):
        settings = get_settings()
        self.enabled = settings.big_market_enabled if enabled is None else enabled
        self.base_url = normalize_loopback_base_url(
            (base_url or settings.big_market_base_url).rstrip("/")
        )
        self.api_version = api_version or settings.big_market_api_version
        self.timeout_seconds = timeout_seconds or settings.big_market_timeout_seconds
        self.circuit_failure_threshold = (
            circuit_failure_threshold or settings.big_market_circuit_failure_threshold
        )
        self.circuit_reset_seconds = (
            circuit_reset_seconds or settings.big_market_circuit_reset_seconds
        )
        self._client_factory = client_factory
        self._clock = clock or time.monotonic
        self._failure_count = 0
        self._circuit_opened_at: float | None = None

    async def load_snapshot(
        self,
        user_id: str,
        channel: str | None = None,
        source: str | None = None,
        activity_id: int | None = None,
    ) -> BigMarketSnapshot | None:
        if not self.enabled:
            return None

        resolved_activity_id = activity_id
        if resolved_activity_id is None and channel and source:
            try:
                growth_scene_snapshot = await self.query_growth_scene(
                    user_id=user_id,
                    channel=channel,
                    source=source,
                )
                if growth_scene_snapshot is not None:
                    return growth_scene_snapshot
            except (httpx.HTTPError, ValueError):
                logger.info("big_market.growth_scene_unavailable_fallback")

            try:
                resolved_activity_id = await self.query_stage_activity_id(channel, source)
            except (httpx.HTTPError, ValueError) as exc:
                logger.warning(
                    "big_market.activity_lookup_unavailable",
                    channel=channel,
                    source=source,
                    error=str(exc),
                )
                return None

        if resolved_activity_id is None:
            return None

        sku_products_result, activity_account_result, credit_balance_result = await asyncio.gather(
            self.query_sku_products(resolved_activity_id),
            self.query_user_activity_account(user_id, resolved_activity_id),
            self.query_user_credit_account(user_id),
            return_exceptions=True,
        )

        sku_products = self._unwrap_result("sku_products", sku_products_result, default=[])
        activity_account = self._unwrap_result("user_activity_account", activity_account_result)
        credit_balance = self._unwrap_result("credit_balance", credit_balance_result)

        return BigMarketSnapshot(
            user_id=user_id,
            activity_id=resolved_activity_id,
            channel=channel,
            source=source,
            sku_products=sku_products or [],
            user_activity_account=activity_account,
            credit_balance=credit_balance,
        )

    async def query_growth_scene(
        self,
        user_id: str,
        channel: str,
        source: str,
    ) -> BigMarketSnapshot | None:
        data = await self._request_erp(
            "GET",
            "query_growth_scene",
            params={"userId": user_id, "channel": channel, "source": source},
        )
        if not data:
            return None

        activity_id = int(data["activityId"])
        remaining_quota = int(data.get("remainingQuota") or 0)
        return BigMarketSnapshot(
            user_id=user_id,
            activity_id=activity_id,
            channel=data.get("channel") or channel,
            source=data.get("source") or source,
            sku_products=[
                self._activity_sku_snapshot(item, activity_id)
                for item in (data.get("skuProducts") or [])
            ],
            user_activity_account=ActivityAccountSnapshot(
                total_count=remaining_quota,
                total_count_surplus=remaining_quota,
                day_count=remaining_quota,
                day_count_surplus=remaining_quota,
                month_count=remaining_quota,
                month_count_surplus=remaining_quota,
            ),
            credit_balance=float(data.get("creditBalance") or 0),
        )

    async def query_stage_activity_id(self, channel: str, source: str) -> int | None:
        data = await self._request(
            "GET",
            "query_stage_activity_id",
            params={"channel": channel, "source": source},
        )
        if data is None:
            return None
        return int(data)

    async def query_sku_products(self, activity_id: int) -> list[ActivitySkuSnapshot]:
        data = await self._request(
            "POST",
            "query_sku_product_list_by_activity_id",
            params={"activityId": activity_id},
        )
        if not data:
            return []

        snapshots = []
        for item in data:
            activity_count = item.get("activityCount") or {}
            snapshots.append(
                ActivitySkuSnapshot(
                    sku=int(item["sku"]),
                    activity_id=int(item.get("activityId") or activity_id),
                    activity_count_id=self._int_or_none(item.get("activityCountId")),
                    stock_count=int(item.get("stockCount") or 0),
                    stock_count_surplus=int(item.get("stockCountSurplus") or 0),
                    product_amount=float(item.get("productAmount") or 0),
                    activity_count=ActivityCountSnapshot(
                        total_count=int(activity_count.get("totalCount") or 0),
                        day_count=int(activity_count.get("dayCount") or 0),
                        month_count=int(activity_count.get("monthCount") or 0),
                    ),
                )
            )
        return snapshots

    async def query_user_activity_account(
        self, user_id: str, activity_id: int
    ) -> ActivityAccountSnapshot | None:
        data = await self._request(
            "POST",
            "query_user_activity_account",
            json={"userId": user_id, "activityId": activity_id},
        )
        if not data:
            return None

        return ActivityAccountSnapshot(
            total_count=int(data.get("totalCount") or 0),
            total_count_surplus=int(data.get("totalCountSurplus") or 0),
            day_count=int(data.get("dayCount") or 0),
            day_count_surplus=int(data.get("dayCountSurplus") or 0),
            month_count=int(data.get("monthCount") or 0),
            month_count_surplus=int(data.get("monthCountSurplus") or 0),
        )

    async def query_user_credit_account(self, user_id: str) -> float | None:
        data = await self._request(
            "POST",
            "query_user_credit_account",
            params={"userId": user_id},
        )
        if data is None:
            return None
        return float(data)

    async def exchange_sku(self, user_id: str, sku: int) -> bool:
        data = await self._request(
            "POST",
            "credit_pay_exchange_sku",
            json={"userId": user_id, "sku": sku},
        )
        return bool(data)

    async def armory(self, activity_id: int) -> bool:
        data = await self._request(
            "GET",
            "armory",
            params={"activityId": activity_id},
        )
        return bool(data)

    async def draw(self, user_id: str, activity_id: int) -> DrawResult:
        data = await self._request(
            "POST",
            "draw",
            json={"userId": user_id, "activityId": activity_id},
        )
        if not data:
            return DrawResult()
        return DrawResult(
            award_id=self._int_or_none(data.get("awardId")),
            award_title=data.get("awardTitle"),
            award_index=self._int_or_none(data.get("awardIndex")),
        )

    async def query_stage_activity_list(self) -> list[dict[str, Any]]:
        url = f"{self.base_url}/api/{self.api_version}/raffle/erp/query_raffle_activity_stage_list"
        client = (
            self._client_factory()
            if self._client_factory
            else httpx.AsyncClient(timeout=self.timeout_seconds)
        )
        try:
            async with client:
                response = await client.get(url)
                response.raise_for_status()
                payload = response.json()
        except httpx.HTTPError as exc:
            logger.warning("big_market.http_error", endpoint="query_raffle_activity_stage_list", error=str(exc))
            raise

        if payload.get("code") != SUCCESS_CODE:
            raise ValueError(
                "big-market ERP stage list returned "
                f"code={payload.get('code')} info={payload.get('info')}"
            )
        return payload.get("data") or []

    async def activate_stage_activity(self, stage_id: int) -> bool:
        url = f"{self.base_url}/api/{self.api_version}/raffle/erp/update_stage_activity_2_active"
        client = self._client_factory() if self._client_factory else httpx.AsyncClient(timeout=self.timeout_seconds)
        try:
            async with client:
                response = await client.post(url, json={"id": stage_id})
                response.raise_for_status()
                payload = response.json()
        except httpx.HTTPError as exc:
            logger.warning("big_market.http_error", endpoint="update_stage_activity_2_active", error=str(exc))
            raise

        if payload.get("code") != SUCCESS_CODE:
            raise ValueError(
                "big-market ERP activate stage returned "
                f"code={payload.get('code')} info={payload.get('info')}"
            )
        return bool(payload.get("data"))

    def build_candidate_products(self, snapshot: BigMarketSnapshot | None) -> list[Product]:
        if not snapshot or not snapshot.sku_products:
            return []

        products = [self._sku_to_product(sku_snapshot, snapshot) for sku_snapshot in snapshot.sku_products]
        affordable_products = [
            product
            for product in products
            if product.metadata.get("credit_affordable", False)
        ]
        if affordable_products:
            products = affordable_products

        return sorted(
            products,
            key=lambda product: (
                -int(product.stock > 0),
                -int(product.metadata.get("credit_affordable", False)),
                -int(product.metadata.get("quota_available", 0) > 0),
                -int(product.metadata.get("stock_ratio", 0.0) * 1000),
                product.price,
                product.sku or 0,
            ),
        )

    def build_business_context(self, snapshot: BigMarketSnapshot | None) -> dict[str, Any]:
        if not snapshot:
            return {}

        quota = snapshot.user_activity_account
        return {
            "big_market_enabled": True,
            "activity_id": snapshot.activity_id,
            "channel": snapshot.channel,
            "source": snapshot.source,
            "credit_balance": snapshot.credit_balance,
            "remaining_quota": quota.remaining_quota if quota else None,
            "sku_count": len(snapshot.sku_products),
        }

    def health_status(self) -> dict[str, Any]:
        circuit_open = self._is_circuit_open()
        reset_after_seconds = 0.0
        if circuit_open and self._circuit_opened_at is not None:
            elapsed = self._clock() - self._circuit_opened_at
            reset_after_seconds = max(0.0, round(self.circuit_reset_seconds - elapsed, 3))

        return {
            "enabled": self.enabled,
            "base_url": self.base_url,
            "api_version": self.api_version,
            "circuit_open": circuit_open,
            "failure_count": self._failure_count,
            "reset_after_seconds": reset_after_seconds,
        }

    def _sku_to_product(self, sku_snapshot: ActivitySkuSnapshot, snapshot: BigMarketSnapshot) -> Product:
        balance = snapshot.credit_balance
        affordable = balance is None or sku_snapshot.product_amount <= balance
        stock_ratio = (
            sku_snapshot.stock_count_surplus / sku_snapshot.stock_count
            if sku_snapshot.stock_count
            else 0.0
        )
        quota_available = (
            snapshot.user_activity_account.remaining_quota
            if snapshot.user_activity_account
            else 0
        )

        tags = ["活动", "积分兑换"]
        if affordable:
            tags.append("可兑换")
        if sku_snapshot.stock_count_surplus <= 10:
            tags.append("低库存")
        if quota_available > 0:
            tags.append("可参与")

        return Product(
            product_id=f"sku:{sku_snapshot.sku}",
            name=f"活动商品 SKU-{sku_snapshot.sku}",
            category="活动商品",
            price=sku_snapshot.product_amount,
            description=(
                f"big-market 活动 {sku_snapshot.activity_id} 的积分兑换商品，"
                f"剩余库存 {sku_snapshot.stock_count_surplus}。"
            ),
            brand="big-market",
            seller_id="big-market",
            stock=sku_snapshot.stock_count_surplus,
            tags=tags,
            sku=sku_snapshot.sku,
            activity_id=sku_snapshot.activity_id,
            metadata={
                "credit_affordable": affordable,
                "credit_balance": balance,
                "quota_available": quota_available,
                "stock_ratio": round(stock_ratio, 3),
                "activity_count_id": sku_snapshot.activity_count_id,
                "total_stock": sku_snapshot.stock_count,
            },
        )

    def _activity_sku_snapshot(
        self,
        item: dict[str, Any],
        activity_id: int,
    ) -> ActivitySkuSnapshot:
        activity_count = item.get("activityCount") or {}
        return ActivitySkuSnapshot(
            sku=int(item["sku"]),
            activity_id=int(item.get("activityId") or activity_id),
            activity_count_id=self._int_or_none(item.get("activityCountId")),
            stock_count=int(item.get("stockCount") or 0),
            stock_count_surplus=int(item.get("stockCountSurplus") or 0),
            product_amount=float(item.get("productAmount") or 0),
            activity_count=ActivityCountSnapshot(
                total_count=int(activity_count.get("totalCount") or 0),
                day_count=int(activity_count.get("dayCount") or 0),
                month_count=int(activity_count.get("monthCount") or 0),
            ),
        )

    def _unwrap_result(self, label: str, result: Any, default: Any = None) -> Any:
        if isinstance(result, Exception):
            logger.warning("big_market.partial_failure", label=label, error=str(result))
            return default
        return result

    async def _request(self, method: str, endpoint: str, **kwargs: Any) -> Any:
        url = f"{self.base_url}/api/{self.api_version}/raffle/activity/{endpoint}"
        return await self._request_url(method, url, endpoint, **kwargs)

    async def _request_erp(self, method: str, endpoint: str, **kwargs: Any) -> Any:
        url = f"{self.base_url}/api/{self.api_version}/raffle/erp/{endpoint}"
        return await self._request_url(method, url, endpoint, **kwargs)

    async def _request_url(self, method: str, url: str, endpoint: str, **kwargs: Any) -> Any:
        if self._is_circuit_open():
            raise BigMarketCircuitOpenError(
                f"big-market circuit is open for endpoint={endpoint}"
            )

        client = self._client_factory() if self._client_factory else httpx.AsyncClient(timeout=self.timeout_seconds)
        try:
            async with client:
                response = await client.request(method, url, **kwargs)
                response.raise_for_status()
                payload = response.json()
        except httpx.HTTPError as exc:
            self._record_failure()
            logger.warning("big_market.http_error", endpoint=endpoint, error=str(exc))
            raise

        if payload.get("code") != SUCCESS_CODE:
            self._record_failure()
            raise ValueError(
                f"big-market endpoint {endpoint} returned code={payload.get('code')} info={payload.get('info')}"
            )
        self._record_success()
        return payload.get("data")

    def _is_circuit_open(self) -> bool:
        if self._circuit_opened_at is None:
            return False

        elapsed = self._clock() - self._circuit_opened_at
        if elapsed >= self.circuit_reset_seconds:
            self._record_success()
            return False
        return True

    def _record_failure(self) -> None:
        self._failure_count += 1
        if self._failure_count >= self.circuit_failure_threshold:
            self._circuit_opened_at = self._clock()

    def _record_success(self) -> None:
        self._failure_count = 0
        self._circuit_opened_at = None

    @staticmethod
    def _int_or_none(value: Any) -> int | None:
        if value is None:
            return None
        return int(value)
