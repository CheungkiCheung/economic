import asyncio
import os
import sys

import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from models.schemas import (
    ActivityParticipateRequest,
    InventoryResult,
    MarketingCopyResult,
    Product,
    ProductRecResult,
    RecommendationRequest,
    UserProfile,
    UserProfileResult,
    UserSegment,
)
import main as main_app
from orchestrator.supervisor import SupervisorOrchestrator
from services.ab_test import ABTestEngine
from services.big_market import (
    ActivityAccountSnapshot,
    ActivityCountSnapshot,
    ActivitySkuSnapshot,
    BigMarketCircuitOpenError,
    BigMarketService,
    BigMarketSnapshot,
    DrawResult,
)
from services.feature_store import FeatureStore
from services.metrics import MetricsCollector


def test_build_candidate_products_prefers_affordable_items():
    service = BigMarketService(enabled=True)
    snapshot = BigMarketSnapshot(
        user_id="u1001",
        activity_id=100301,
        credit_balance=120.0,
        user_activity_account=ActivityAccountSnapshot(
            total_count=10,
            total_count_surplus=3,
            day_count=5,
            day_count_surplus=2,
            month_count=10,
            month_count_surplus=3,
        ),
        sku_products=[
            ActivitySkuSnapshot(
                sku=101,
                activity_id=100301,
                stock_count=100,
                stock_count_surplus=50,
                product_amount=99.0,
                activity_count=ActivityCountSnapshot(total_count=10, day_count=5, month_count=10),
            ),
            ActivitySkuSnapshot(
                sku=102,
                activity_id=100301,
                stock_count=100,
                stock_count_surplus=70,
                product_amount=199.0,
                activity_count=ActivityCountSnapshot(total_count=10, day_count=5, month_count=10),
            ),
        ],
    )

    products = service.build_candidate_products(snapshot)

    assert len(products) == 1
    assert products[0].sku == 101
    assert products[0].metadata["credit_affordable"] is True


def test_load_snapshot_parses_big_market_endpoints():
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/query_growth_scene"):
            return httpx.Response(404, json={"code": "9999", "info": "not found"})
        if path.endswith("/query_stage_activity_id"):
            return httpx.Response(200, json={"code": "0000", "info": "ok", "data": 100301})
        if path.endswith("/query_sku_product_list_by_activity_id"):
            return httpx.Response(
                200,
                json={
                    "code": "0000",
                    "info": "ok",
                    "data": [
                        {
                            "sku": 101,
                            "activityId": None,
                            "activityCountId": 9001,
                            "stockCount": 200,
                            "stockCountSurplus": 88,
                            "productAmount": 99,
                            "activityCount": {"totalCount": 10, "dayCount": 3, "monthCount": 8},
                        }
                    ],
                },
            )
        if path.endswith("/query_user_activity_account"):
            return httpx.Response(
                200,
                json={
                    "code": "0000",
                    "info": "ok",
                    "data": {
                        "totalCount": 10,
                        "totalCountSurplus": 5,
                        "dayCount": 3,
                        "dayCountSurplus": 2,
                        "monthCount": 8,
                        "monthCountSurplus": 4,
                    },
                },
            )
        if path.endswith("/query_user_credit_account"):
            return httpx.Response(200, json={"code": "0000", "info": "ok", "data": 188})
        raise AssertionError(f"unexpected request path: {path}")

    transport = httpx.MockTransport(handler)
    service = BigMarketService(
        base_url="http://testserver",
        enabled=True,
        client_factory=lambda: httpx.AsyncClient(transport=transport),
    )

    snapshot = asyncio.run(
        service.load_snapshot(user_id="u1001", channel="miniapp", source="homepage")
    )

    assert snapshot is not None
    assert snapshot.activity_id == 100301
    assert snapshot.credit_balance == 188.0
    assert snapshot.user_activity_account is not None
    assert snapshot.user_activity_account.remaining_quota == 2
    assert len(snapshot.sku_products) == 1
    assert snapshot.sku_products[0].sku == 101
    assert snapshot.sku_products[0].activity_id == 100301


def test_load_snapshot_returns_none_when_activity_lookup_unavailable():
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/query_growth_scene"):
            return httpx.Response(404, json={"code": "9999", "info": "not found"})
        if path.endswith("/query_stage_activity_id"):
            return httpx.Response(503, json={"code": "9999", "info": "service unavailable"})
        raise AssertionError(f"unexpected request path: {path}")

    transport = httpx.MockTransport(handler)
    service = BigMarketService(
        base_url="http://testserver",
        enabled=True,
        client_factory=lambda: httpx.AsyncClient(transport=transport),
    )

    snapshot = asyncio.run(
        service.load_snapshot(user_id="u1001", channel="miniapp", source="homepage")
    )

    assert snapshot is None


def test_load_snapshot_short_circuits_after_repeated_big_market_failures():
    call_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        return httpx.Response(503, json={"code": "9999", "info": "service unavailable"})

    transport = httpx.MockTransport(handler)
    service = BigMarketService(
        base_url="http://testserver",
        enabled=True,
        circuit_failure_threshold=2,
        circuit_reset_seconds=60.0,
        client_factory=lambda: httpx.AsyncClient(transport=transport),
    )

    first_snapshot = asyncio.run(
        service.load_snapshot(user_id="u1001", channel="miniapp", source="homepage")
    )
    second_snapshot = asyncio.run(
        service.load_snapshot(user_id="u1001", channel="miniapp", source="homepage")
    )

    assert first_snapshot is None
    assert second_snapshot is None
    assert call_count == 2
    assert service.health_status()["circuit_open"] is True
    assert service.health_status()["failure_count"] == 2


def test_big_market_circuit_resets_after_cooldown():
    now = 100.0
    call_count = 0

    def clock():
        return now

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return httpx.Response(503, json={"code": "9999", "info": "service unavailable"})
        return httpx.Response(200, json={"code": "0000", "info": "ok", "data": 100301})

    transport = httpx.MockTransport(handler)
    service = BigMarketService(
        base_url="http://testserver",
        enabled=True,
        circuit_failure_threshold=1,
        circuit_reset_seconds=10.0,
        clock=clock,
        client_factory=lambda: httpx.AsyncClient(transport=transport),
    )

    try:
        asyncio.run(service.query_stage_activity_id("miniapp", "homepage"))
    except httpx.HTTPStatusError:
        pass
    else:
        raise AssertionError("expected initial HTTP failure")

    try:
        asyncio.run(service.query_stage_activity_id("miniapp", "homepage"))
    except BigMarketCircuitOpenError:
        pass
    else:
        raise AssertionError("expected open circuit to short-circuit the request")

    now = 111.0
    activity_id = asyncio.run(service.query_stage_activity_id("miniapp", "homepage"))

    assert activity_id == 100301
    assert call_count == 2
    assert service.health_status()["circuit_open"] is False
    assert service.health_status()["failure_count"] == 0


def test_load_snapshot_prefers_growth_scene_endpoint_when_available():
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/query_growth_scene"):
            return httpx.Response(
                200,
                json={
                    "code": "0000",
                    "info": "ok",
                    "data": {
                        "activityId": 100401,
                        "channel": "c01",
                        "source": "s01",
                        "remainingQuota": 2,
                        "creditBalance": 188,
                        "skuCount": 1,
                        "skuProducts": [],
                    },
                },
            )
        raise AssertionError(f"unexpected request path: {path}")

    transport = httpx.MockTransport(handler)
    service = BigMarketService(
        base_url="http://testserver",
        enabled=True,
        client_factory=lambda: httpx.AsyncClient(transport=transport),
    )

    snapshot = asyncio.run(service.load_snapshot(user_id="u1001", channel="c01", source="s01"))

    assert snapshot is not None
    assert snapshot.activity_id == 100401
    assert snapshot.credit_balance == 188.0
    assert snapshot.user_activity_account is not None
    assert snapshot.user_activity_account.remaining_quota == 2
    assert snapshot.channel == "c01"
    assert snapshot.source == "s01"


def test_big_market_service_normalizes_localhost_base_url():
    service = BigMarketService(base_url="http://localhost:8099", enabled=True)

    assert service.base_url == "http://127.0.0.1:8099"


def test_supervisor_integration_with_big_market_snapshot():
    snapshot = BigMarketSnapshot(
        user_id="u1001",
        activity_id=100301,
        channel="miniapp",
        source="homepage",
        credit_balance=188.0,
        user_activity_account=ActivityAccountSnapshot(
            total_count=10,
            total_count_surplus=6,
            day_count=3,
            day_count_surplus=2,
            month_count=8,
            month_count_surplus=4,
        ),
        sku_products=[
            ActivitySkuSnapshot(
                sku=101,
                activity_id=100301,
                stock_count=100,
                stock_count_surplus=20,
                product_amount=99.0,
                activity_count=ActivityCountSnapshot(total_count=10, day_count=3, month_count=8),
            ),
            ActivitySkuSnapshot(
                sku=102,
                activity_id=100301,
                stock_count=100,
                stock_count_surplus=10,
                product_amount=149.0,
                activity_count=ActivityCountSnapshot(total_count=10, day_count=3, month_count=8),
            ),
        ],
    )

    class FakeBigMarketService:
        async def load_snapshot(self, **kwargs):
            return snapshot

        def build_candidate_products(self, loaded_snapshot):
            assert loaded_snapshot == snapshot
            return [
                Product(
                    product_id="sku:101",
                    name="活动商品 SKU-101",
                    category="活动商品",
                    price=99.0,
                    stock=20,
                    tags=["活动", "积分兑换", "可兑换"],
                    sku=101,
                    activity_id=100301,
                    metadata={"credit_affordable": True, "quota_available": 2},
                ),
                Product(
                    product_id="sku:102",
                    name="活动商品 SKU-102",
                    category="活动商品",
                    price=149.0,
                    stock=10,
                    tags=["活动", "积分兑换", "可兑换"],
                    sku=102,
                    activity_id=100301,
                    metadata={"credit_affordable": True, "quota_available": 2},
                ),
            ]

        def build_business_context(self, loaded_snapshot):
            assert loaded_snapshot == snapshot
            return {
                "activity_id": 100301,
                "credit_balance": 188.0,
                "remaining_quota": 2,
                "sku_count": 2,
            }

    supervisor = SupervisorOrchestrator(
        ab_engine=ABTestEngine(),
        big_market_service=FakeBigMarketService(),
    )

    async def fake_user_profile_run(**kwargs):
        assert kwargs["context"]["activity_id"] == 100301
        return UserProfileResult(
            success=True,
            profile=UserProfile(
                user_id="u1001",
                segments=[UserSegment.ACTIVE],
                preferred_categories=["活动商品"],
                price_range=(0.0, 200.0),
            ),
        )

    async def fake_product_rec_run(**kwargs):
        products = kwargs["candidate_products"][: kwargs["num_items"]]
        return ProductRecResult(success=True, products=products, recall_strategy="big_market")

    async def fake_inventory_run(**kwargs):
        return InventoryResult(
            success=True,
            available_products=[product.product_id for product in kwargs["products"]],
            purchase_limits={product.product_id: 1 for product in kwargs["products"]},
        )

    async def fake_marketing_copy_run(**kwargs):
        return MarketingCopyResult(
            success=True,
            copies=[
                {"product_id": product.product_id, "copy": f"{product.name} 适合当前活动兑换"}
                for product in kwargs["products"]
            ],
        )

    supervisor.user_profile_agent.run = fake_user_profile_run
    supervisor.product_rec_agent.run = fake_product_rec_run
    supervisor.inventory_agent.run = fake_inventory_run
    supervisor.marketing_copy_agent.run = fake_marketing_copy_run

    response = asyncio.run(
        supervisor.recommend(
            RecommendationRequest(
                user_id="u1001",
                num_items=2,
                channel="miniapp",
                source="homepage",
            )
        )
    )

    assert response.business_context["activity_id"] == 100301
    assert response.business_context["remaining_quota"] == 2
    assert [product.sku for product in response.products] == [101, 102]
    assert len(response.marketing_copies) == 2


def test_big_market_execution_calls():
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/armory"):
            return httpx.Response(200, json={"code": "0000", "info": "ok", "data": True})
        if path.endswith("/credit_pay_exchange_sku"):
            return httpx.Response(200, json={"code": "0000", "info": "ok", "data": True})
        if path.endswith("/draw"):
            return httpx.Response(
                200,
                json={
                    "code": "0000",
                    "info": "ok",
                    "data": {"awardId": 101, "awardTitle": "耳机券", "awardIndex": 1},
                },
            )
        raise AssertionError(f"unexpected execution path: {path}")

    transport = httpx.MockTransport(handler)
    service = BigMarketService(
        base_url="http://testserver",
        enabled=True,
        client_factory=lambda: httpx.AsyncClient(transport=transport),
    )

    armory_success = asyncio.run(service.armory(100301))
    exchange_success = asyncio.run(service.exchange_sku("u1001", 101))
    draw_result = asyncio.run(service.draw("u1001", 100301))

    assert armory_success is True
    assert exchange_success is True
    assert draw_result.award_id == 101
    assert draw_result.award_title == "耳机券"


def test_participate_flow_records_feedback():
    class FakeBigMarket:
        async def armory(self, activity_id: int) -> bool:
            return True

        async def exchange_sku(self, user_id: str, sku: int) -> bool:
            return True

        async def draw(self, user_id: str, activity_id: int) -> DrawResult:
            return DrawResult(award_id=201, award_title="满减券", award_index=1)

    async def _run():
        previous_big_market_service = main_app.big_market_service
        previous_feature_store = main_app.feature_store
        previous_metrics_collector = main_app.metrics_collector
        previous_ab_engine = main_app.ab_engine
        previous_tracking_service = main_app.tracking_service

        main_app.big_market_service = FakeBigMarket()
        main_app.feature_store = FeatureStore(ttl=3600)
        main_app.metrics_collector = MetricsCollector()
        main_app.ab_engine = ABTestEngine()
        main_app._refresh_tracking_service()

        try:
            response = await main_app.participate_in_activity(
                ActivityParticipateRequest(
                    user_id="u-feedback",
                    activity_id=100301,
                    sku=101,
                    product_id="sku:101",
                    request_id="req-feedback",
                    experiment_group="treatment_llm",
                    metadata={"product_amount": 99},
                )
            )
            features = await main_app.feature_store.get_user_features("u-feedback")
            metrics = main_app.metrics_collector.get_business_stats()
            experiment_stats = main_app.ab_engine.get_stats("rec_strategy")
            return response, features, metrics, experiment_stats
        finally:
            main_app.big_market_service = previous_big_market_service
            main_app.feature_store = previous_feature_store
            main_app.metrics_collector = previous_metrics_collector
            main_app.ab_engine = previous_ab_engine
            main_app.tracking_service = previous_tracking_service

    response, features, metrics, experiment_stats = asyncio.run(_run())

    assert response.success is True
    assert response.exchange_success is True
    assert response.draw_success is True
    assert response.award is not None
    assert response.business_context["armory_ready"] is True
    assert features["purchase_count_7d"] >= 1
    assert features["draw_count_7d"] >= 1
    assert metrics["funnels"]["treatment_llm"]["clicks"] == 1
    assert metrics["funnels"]["treatment_llm"]["conversions"] == 1
    assert metrics["funnels"]["treatment_llm"]["cvr"] == 1.0
    assert experiment_stats["treatment_llm"]["click"]["count"] == 1
    assert experiment_stats["treatment_llm"]["conversion"]["count"] == 1
