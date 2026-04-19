"""
Multi-Agent E-Commerce Recommendation System — FastAPI Entry Point

Endpoints:
  POST /api/v1/recommend          - 获取个性化推荐
  POST /api/v1/recommend/graph    - 通过LangGraph pipeline推荐
  GET  /api/v1/experiments        - 查看A/B实验状态
  GET  /api/v1/metrics            - 查看系统监控指标
  GET  /health                    - 健康检查
"""

from __future__ import annotations

import sys
import os
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))

from contextlib import asynccontextmanager
from typing import Any

import structlog
import uvicorn
from fastapi import FastAPI
from fastapi import HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from config import get_settings
from models.schemas import (
    ActivityParticipateRequest,
    ActivityParticipateResponse,
    FeedbackEventType,
    RecommendationFeedbackEvent,
    RecommendationRequest,
    RecommendationResponse,
)
import orchestrator.graph as graph_module
from orchestrator.supervisor import SupervisorOrchestrator
from orchestrator.graph import build_recommendation_graph
from services.ab_test import ABTestEngine
from services.big_market import BigMarketService
from services.feature_store import FeatureStore
from services.growth_evaluation import evaluate_growth_decision
from services.metrics import MetricsCollector
from services.recommendation_tracking import RecommendationTracker

logger = structlog.get_logger()
settings = get_settings()
BASE_DIR = Path(__file__).resolve().parent
UI_DIR = BASE_DIR / "ui"
DEMO_DEFAULTS = {
    "user_id": "xfg",
    "scene": "activity_page",
    "channel": "c01",
    "source": "s01",
    "activity_id": 100401,
    "num_items": 3,
    "recent_views": ["digital_accessories", "coupon"],
    "recent_purchases": ["points_mall"],
}


ab_engine = ABTestEngine()
metrics_collector = MetricsCollector()
feature_store = FeatureStore(ttl=settings.feature_ttl_seconds)
tracking_service = RecommendationTracker(feature_store, metrics_collector, ab_engine)
big_market_service = BigMarketService()
supervisor = SupervisorOrchestrator(
    ab_engine=ab_engine,
    big_market_service=big_market_service,
)
rec_graph = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global rec_graph
    _wire_feature_store()
    try:
        rec_graph = build_recommendation_graph()
    except Exception as exc:  # pragma: no cover - startup fallback for optional graph path
        rec_graph = None
        logger.warning("app.graph_init_failed", error=str(exc))
    logger.info("app.startup", model=settings.llm_model)
    yield
    logger.info("app.shutdown")


app = FastAPI(
    title="Multi-Agent E-Commerce Recommendation System",
    description="用户画像Agent + 商品推荐Agent + 营销文案Agent + 库存决策Agent，并行+聚合模式",
    version="1.0.0",
    lifespan=lifespan,
)

if UI_DIR.exists():
    app.mount("/demo-assets", StaticFiles(directory=UI_DIR), name="demo-assets")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "healthy", "model": settings.llm_model}


@app.get("/")
async def root():
    return {"message": "Multi-Agent E-Commerce Recommendation System", "demo_url": "/demo"}


@app.get("/demo")
async def demo():
    return FileResponse(UI_DIR / "index.html")


@app.get("/api/v1/demo/status")
async def demo_status():
    return {
        "ui_available": UI_DIR.exists(),
        "routes": {
            "demo": "/demo",
            "recommend": "/api/v1/recommend",
            "growth_decision": "/api/v1/growth/decision",
            "growth_evaluate": "/api/v1/growth/evaluate",
            "participate": "/api/v1/activity/participate",
            "metrics": "/api/v1/metrics",
        },
        "defaults": DEMO_DEFAULTS,
        "big_market": {
            "enabled": settings.big_market_enabled,
            "base_url": settings.big_market_base_url,
            "api_version": settings.big_market_api_version,
        },
    }


@app.post("/api/v1/recommend", response_model=RecommendationResponse)
async def recommend(request: RecommendationRequest):
    """使用Supervisor编排器进行推荐 (生产推荐用法)"""
    response = await supervisor.recommend(request)
    _collect_metrics(response)
    await _record_recommendation_exposure(response)
    return response


@app.post("/api/v1/growth/decision", response_model=dict[str, Any])
async def growth_decision(request: RecommendationRequest):
    """返回用于增长决策的推荐摘要"""
    response = await supervisor.recommend(request)
    return response.growth_decision


@app.post("/api/v1/growth/evaluate", response_model=dict[str, Any])
async def growth_evaluate(request: RecommendationRequest):
    """返回增长决策和确定性规则评测结果，用于离线验收和面试演示"""
    response = await supervisor.recommend(request)
    decision = response.growth_decision
    return {
        "decision": decision,
        "evaluation": evaluate_growth_decision(decision),
    }


@app.post("/api/v1/recommend/graph")
async def recommend_via_graph(request: RecommendationRequest):
    """使用LangGraph状态图进行推荐 (展示LangGraph能力)"""
    if not rec_graph:
        return {"error": "Graph not initialized"}
    state = {
        "user_id": request.user_id,
        "scene": request.scene,
        "num_items": request.num_items,
        "channel": request.channel,
        "source": request.source,
        "activity_id": request.activity_id,
        "context": request.context,
    }
    result = await rec_graph.ainvoke(state)
    return {
        "request_id": result.get("request_id"),
        "user_id": result.get("user_id"),
        "products": [p.model_dump() for p in result.get("final_products", [])],
        "marketing_copies": result.get("marketing_copies", []),
        "experiment_group": result.get("experiment_group", "control"),
        "business_context": result.get("business_context", {}),
        "total_latency_ms": round(result.get("total_latency_ms", 0), 1),
    }


@app.get("/api/v1/experiments")
async def get_experiments():
    """查看所有A/B实验状态"""
    experiments = {}
    for exp_id, exp in ab_engine.experiments.items():
        experiments[exp_id] = {
            "name": exp.name,
            "enabled": exp.enabled,
            "groups": [
                {
                    "name": g.name,
                    "weight": g.weight,
                    "config": g.config,
                    "successes": g.successes,
                    "failures": g.failures,
                }
                for g in exp.groups
            ],
            "stats": ab_engine.get_stats(exp_id),
        }
    return experiments


@app.get("/api/v1/metrics")
async def get_metrics():
    """查看系统监控指标"""
    return {
        "agents": metrics_collector.get_agent_stats(),
        "business": metrics_collector.get_business_stats(),
    }


@app.post("/api/v1/experiments/{experiment_id}/outcome")
async def record_outcome(experiment_id: str, group: str, success: bool):
    """记录A/B测试结果,更新Thompson Sampling"""
    ab_engine.record_outcome(experiment_id, group, success)
    return {"status": "recorded"}


@app.post("/api/v1/recommend/feedback")
async def record_feedback(event: RecommendationFeedbackEvent):
    await _record_feedback_event(event)
    return {"status": "recorded", "event_type": event.event_type}


@app.post("/api/v1/activity/participate", response_model=ActivityParticipateResponse)
async def participate_in_activity(request: ActivityParticipateRequest):
    """
    推荐后的在线执行链路：
    1. 记录点击行为
    2. 若有 SKU，则先积分兑换活动次数
    3. 再执行抽奖
    4. 把结果回流到特征库和实验指标
    """
    await _record_feedback_event(
        RecommendationFeedbackEvent(
            user_id=request.user_id,
            request_id=request.request_id,
            product_id=request.product_id or (f"sku:{request.sku}" if request.sku else None),
            activity_id=request.activity_id,
            sku=request.sku,
            event_type=FeedbackEventType.CLICK,
            experiment_group=request.experiment_group,
            metadata=request.metadata,
        )
    )

    business_context = {
        "activity_id": request.activity_id,
        "sku": request.sku,
    }
    armory_success = False
    exchange_success = False
    draw_success = False
    award: dict[str, Any] | None = None

    try:
        if request.sku is not None or request.auto_draw:
            armory_success = await big_market_service.armory(request.activity_id)
            business_context["armory_ready"] = armory_success
            metrics_collector.record_business_event(
                "activity_armory",
                user_id=request.user_id,
                activity_id=request.activity_id,
                sku=request.sku,
                success=armory_success,
            )
            if not armory_success:
                raise HTTPException(status_code=502, detail="活动预热失败")

        if request.sku is not None:
            exchange_success = await big_market_service.exchange_sku(request.user_id, request.sku)
            metrics_collector.record_business_event(
                "activity_exchange",
                user_id=request.user_id,
                activity_id=request.activity_id,
                sku=request.sku,
                success=exchange_success,
            )
            if not exchange_success:
                raise HTTPException(status_code=400, detail="兑换活动次数失败")

            await _record_feedback_event(
                RecommendationFeedbackEvent(
                    user_id=request.user_id,
                    request_id=request.request_id,
                    product_id=request.product_id or f"sku:{request.sku}",
                    activity_id=request.activity_id,
                    sku=request.sku,
                    event_type=FeedbackEventType.EXCHANGE,
                    experiment_group=request.experiment_group,
                    metadata={"amount": request.metadata.get("product_amount", 0), **request.metadata},
                )
            )

        if request.auto_draw:
            draw_result = await big_market_service.draw(request.user_id, request.activity_id)
            draw_success = bool(draw_result.award_id or draw_result.award_title)
            award = {
                "award_id": draw_result.award_id,
                "award_title": draw_result.award_title,
                "award_index": draw_result.award_index,
            }
            metrics_collector.record_business_event(
                "activity_draw",
                user_id=request.user_id,
                activity_id=request.activity_id,
                sku=request.sku,
                success=draw_success,
                award_id=draw_result.award_id,
            )
            await feature_store.record_behavior(
                request.user_id,
                "draw",
                f"activity:{request.activity_id}",
                {
                    "activity_id": request.activity_id,
                    "award_id": draw_result.award_id,
                    "award_title": draw_result.award_title,
                    "request_id": request.request_id,
                },
            )
            if draw_success and not exchange_success:
                await _record_feedback_event(
                    RecommendationFeedbackEvent(
                        user_id=request.user_id,
                        request_id=request.request_id,
                        product_id=request.product_id,
                        activity_id=request.activity_id,
                        sku=request.sku,
                        event_type=FeedbackEventType.DRAW,
                        experiment_group=request.experiment_group,
                        metadata={
                            "award_id": draw_result.award_id,
                            "award_title": draw_result.award_title,
                        },
                    )
                )

        _record_experiment_outcome(
            request.experiment_group,
            draw_success or exchange_success,
            request.user_id,
            record_metric=not (draw_success or exchange_success),
        )

        return ActivityParticipateResponse(
            success=exchange_success or draw_success,
            user_id=request.user_id,
            activity_id=request.activity_id,
            sku=request.sku,
            exchange_success=exchange_success,
            draw_success=draw_success,
            award=award,
            request_id=request.request_id,
            experiment_group=request.experiment_group,
            message="兑换并参与成功" if (draw_success or exchange_success) else "执行完成",
            business_context=business_context,
        )
    except HTTPException:
        _record_experiment_outcome(request.experiment_group, False, request.user_id)
        raise
    except Exception as exc:
        _record_experiment_outcome(request.experiment_group, False, request.user_id)
        logger.error("activity.participate.failed", error=str(exc), user_id=request.user_id)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


def _collect_metrics(response: RecommendationResponse):
    for name, result in response.agent_results.items():
        metrics_collector.record_agent_call(
            agent_name=name,
            success=result.success,
            latency_ms=result.latency_ms,
            error=result.error or "",
        )


def _refresh_tracking_service():
    global tracking_service
    tracking_service = RecommendationTracker(feature_store, metrics_collector, ab_engine)


def _wire_feature_store():
    supervisor.user_profile_agent.feature_store = feature_store
    graph_module.user_profile_agent.feature_store = feature_store
    _refresh_tracking_service()


async def _record_recommendation_exposure(response: RecommendationResponse):
    await tracking_service.record_recommendation_exposure(response)


async def _record_feedback_event(event: RecommendationFeedbackEvent):
    await tracking_service.record_feedback(event)


def _record_experiment_outcome(
    group: str | None, success: bool, user_id: str, *, record_metric: bool = True
):
    if not group:
        return
    ab_engine.record_outcome("rec_strategy", group, success)
    if not record_metric:
        return
    ab_engine.record_metric(
        "rec_strategy",
        group,
        "conversion",
        1.0 if success else 0.0,
        user_id,
    )


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
