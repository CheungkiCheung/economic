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
        "base_url": main_app.settings.big_market_base_url,
        "api_version": main_app.settings.big_market_api_version,
    }


def test_demo_console_uses_status_endpoint_for_runtime_defaults():
    app_js = (main_app.UI_DIR / "app.js").read_text(encoding="utf-8")

    assert "/api/v1/demo/status" in app_js
    assert "applyDemoStatus" in app_js
    assert "big-market:" in app_js
