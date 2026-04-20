import os
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import main as main_app


def test_demo_status_returns_defaults_and_big_market_configuration():
    client = TestClient(main_app.app)

    response = client.get("/api/v1/demo/status")

    assert response.status_code == 200
    payload = response.json()
    assert payload["ui_available"] is True
    assert payload["routes"] == {
        "demo": "/demo",
        "recommend": "/api/v1/recommend",
        "growth_decision": "/api/v1/growth/decision",
        "growth_evaluate": "/api/v1/growth/evaluate",
        "participate": "/api/v1/activity/participate",
        "metrics": "/api/v1/metrics",
    }
    assert payload["defaults"] == {
        "user_id": "xfg",
        "scene": "activity_page",
        "channel": "c01",
        "source": "s01",
        "activity_id": 100401,
        "num_items": 3,
        "recent_views": ["digital_accessories", "coupon"],
        "recent_purchases": ["points_mall"],
    }
    assert payload["big_market"] == {
        "enabled": main_app.settings.big_market_enabled,
        "base_url": main_app.big_market_service.base_url,
        "api_version": main_app.settings.big_market_api_version,
        "circuit_open": False,
        "failure_count": 0,
        "reset_after_seconds": 0.0,
    }


def test_demo_console_uses_status_endpoint_for_runtime_defaults():
    index_html = (main_app.UI_DIR / "index.html").read_text(encoding="utf-8")
    app_js = (main_app.UI_DIR / "app.js").read_text(encoding="utf-8")

    assert "activity-page" in index_html
    assert 'id="drawModal"' in index_html
    assert 'id="drawConfirmButton"' in index_html
    assert 'id="drawResultPanel"' in index_html
    assert "openDrawModal" in app_js
    assert "closeDrawModal" in app_js
    assert "drawModal" in app_js
    assert "/api/v1/demo/status" in app_js
    assert "applyDemoStatus" in app_js
    assert "big-market:" in app_js


def test_demo_console_uses_growth_decision_story_contract():
    index_html = (main_app.UI_DIR / "index.html").read_text(encoding="utf-8")
    app_js = (main_app.UI_DIR / "app.js").read_text(encoding="utf-8")

    assert "AI 电商增长决策平台" in index_html
    assert 'id="heroDecisionBadge"' in index_html
    assert "growthDecision" in app_js
    assert "heroDecisionBadge" in app_js
    assert "/api/v1/growth/decision" in app_js


def test_demo_console_records_growth_decision_exposures_explicitly():
    app_js = (main_app.UI_DIR / "app.js").read_text(encoding="utf-8")

    assert "recordGrowthDecisionExposures" in app_js
    assert "/api/v1/recommend/feedback" in app_js
    assert 'event_type: "exposure"' in app_js


def test_demo_status_exposes_growth_decision_route():
    client = TestClient(main_app.app)

    response = client.get("/api/v1/demo/status")

    assert response.status_code == 200
    assert response.json()["routes"]["growth_decision"] == "/api/v1/growth/decision"
    assert response.json()["routes"]["growth_evaluate"] == "/api/v1/growth/evaluate"


def test_demo_console_contains_enterprise_command_center_sections():
    index_html = (main_app.UI_DIR / "index.html").read_text(encoding="utf-8")

    assert "AI Commerce Growth Command Center" in index_html
    assert 'id="kpiStrip"' in index_html
    assert 'id="decisionWorkbench"' in index_html
    assert 'id="agentTracePanel"' in index_html
    assert 'id="evaluationPanel"' in index_html
    assert 'id="systemHealthPanel"' in index_html
    assert 'id="apiEvidencePanel"' in index_html


def test_demo_console_renders_metrics_evaluation_and_system_health():
    app_js = (main_app.UI_DIR / "app.js").read_text(encoding="utf-8")

    assert "fetchMetrics" in app_js
    assert "fetchGrowthEvaluation" in app_js
    assert "renderKpiStrip" in app_js
    assert "renderAgentTrace" in app_js
    assert "renderEvaluationPanel" in app_js
    assert "renderSystemHealth" in app_js
    assert "renderApiEvidence" in app_js


def test_demo_console_uses_enterprise_dashboard_visual_tokens():
    styles = (main_app.UI_DIR / "styles.css").read_text(encoding="utf-8")

    assert "--surface-command" in styles
    assert "--accent-cyan" in styles
    assert ".command-grid" in styles
    assert ".kpi-strip" in styles
    assert ".agent-trace" in styles
    assert ".eval-check" in styles
    assert "@media (max-width: 860px)" in styles
