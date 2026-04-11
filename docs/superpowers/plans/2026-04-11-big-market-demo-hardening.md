# BigMarket Demo Hardening Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the Python AI + big-market MVP reliable enough for a local demo, with fail-soft big-market reads, a self-describing demo status endpoint, a UI that reads demo defaults from the API, and docs that match the runnable flow.

**Architecture:** Keep the current FastAPI + Supervisor shape and add only thin hardening seams. `BigMarketService` owns upstream availability behavior, `main.py` owns demo metadata, `python/ui/app.js` consumes the metadata, and docs describe the same local loop. This avoids introducing MQ or multi-service orchestration before the demo path is stable.

**Tech Stack:** Python 3.9+/FastAPI/Pydantic v2/httpx/pytest, vanilla HTML/CSS/JavaScript, existing `big-market` HTTP API

---

## Scope Check

This plan covers the next execution slice only: Python demo hardening and runbook alignment. It intentionally does not add MQ event streaming, Java/Go parity, real product-title enrichment, Docker compose changes, or production observability because those are larger independent subsystems.

## File Structure

- Modify: `python/services/big_market.py:65-103` - make activity lookup fail-soft so the recommendation pipeline can fall back to existing mock recommendations when big-market is unavailable
- Modify: `python/tests/test_big_market_integration.py:70-135` - add a regression test for unavailable big-market activity lookup
- Create: `python/tests/test_demo_console.py` - cover the `/api/v1/demo/status` endpoint and static UI asset expectations
- Modify: `python/main.py:45-105` - define demo defaults and expose a `/api/v1/demo/status` endpoint without leaking secrets
- Modify: `python/ui/app.js:1-665` - load demo defaults and big-market endpoint metadata from `/api/v1/demo/status`
- Modify: `docs/big-market-integration.md:1-90` - document the demo page, status endpoint, fallback behavior, and the exact local verification loop
- Modify: `README.md:415-460` - add a short "AI + big-market demo" quick-start pointer to the main project README

## Task 1: Make BigMarket Reads Fail Soft

**Files:**
- Modify: `python/tests/test_big_market_integration.py:70-135`
- Modify: `python/services/big_market.py:65-103`

- [ ] **Step 1: Add the failing unavailable-activity regression test**

Append this test after `test_load_snapshot_parses_big_market_endpoints()` in `python/tests/test_big_market_integration.py`:

```python
def test_load_snapshot_returns_none_when_activity_lookup_unavailable():
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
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
```

- [ ] **Step 2: Run the focused test to confirm it is red**

Run:

```bash
/tmp/economic-venv/bin/python -m pytest python/tests/test_big_market_integration.py::test_load_snapshot_returns_none_when_activity_lookup_unavailable -q
```

Expected: `1 failed` because `BigMarketService.load_snapshot()` currently lets the `httpx.HTTPStatusError` propagate from `query_stage_activity_id()`.

- [ ] **Step 3: Implement fail-soft activity lookup**

In `python/services/big_market.py`, replace the beginning of `load_snapshot()` through the `resolved_activity_id is None` check with this code:

```python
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
```

- [ ] **Step 4: Run focused and full Python tests**

Run:

```bash
/tmp/economic-venv/bin/python -m pytest python/tests/test_big_market_integration.py::test_load_snapshot_returns_none_when_activity_lookup_unavailable -q
/tmp/economic-venv/bin/python -m pytest python/tests -q
```

Expected: focused test passes, then the full Python suite reports `18 passed` with the existing LibreSSL warning allowed.

- [ ] **Step 5: Commit the fail-soft slice**

```bash
git add python/services/big_market.py python/tests/test_big_market_integration.py
git commit -m "fix: degrade big-market activity lookup failures"
```

## Task 2: Add a Demo Status Endpoint

**Files:**
- Create: `python/tests/test_demo_console.py`
- Modify: `python/main.py:45-105`

- [ ] **Step 1: Create the failing API test**

Create `python/tests/test_demo_console.py` with this content:

```python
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
```

- [ ] **Step 2: Run the new test to confirm it is red**

Run:

```bash
/tmp/economic-venv/bin/python -m pytest python/tests/test_demo_console.py::test_demo_status_returns_defaults_and_big_market_configuration -q
```

Expected: `1 failed` with `404` because `/api/v1/demo/status` does not exist yet.

- [ ] **Step 3: Add demo defaults and the status endpoint**

In `python/main.py`, add this constant immediately after `UI_DIR = BASE_DIR / "ui"`:

```python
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
```

Add this endpoint immediately after the existing `demo()` endpoint:

```python
@app.get("/api/v1/demo/status")
async def demo_status():
    return {
        "ui_available": UI_DIR.exists(),
        "routes": {
            "demo": "/demo",
            "recommend": "/api/v1/recommend",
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
```

- [ ] **Step 4: Run demo endpoint and full Python tests**

Run:

```bash
/tmp/economic-venv/bin/python -m pytest python/tests/test_demo_console.py -q
/tmp/economic-venv/bin/python -m pytest python/tests -q
```

Expected: demo endpoint test passes, then the full Python suite reports `19 passed` with the existing LibreSSL warning allowed.

- [ ] **Step 5: Commit the demo status endpoint**

```bash
git add python/main.py python/tests/test_demo_console.py
git commit -m "feat: expose demo status metadata"
```

## Task 3: Let the Demo UI Consume Status Metadata

**Files:**
- Modify: `python/tests/test_demo_console.py`
- Modify: `python/ui/app.js:1-665`

- [ ] **Step 1: Add an asset-level regression test**

Append this test to `python/tests/test_demo_console.py`:

```python
def test_demo_console_uses_status_endpoint_for_runtime_defaults():
    app_js = (main_app.UI_DIR / "app.js").read_text(encoding="utf-8")

    assert "/api/v1/demo/status" in app_js
    assert "applyDemoStatus" in app_js
    assert "big-market:" in app_js
```

- [ ] **Step 2: Run the new asset test to confirm it is red**

Run:

```bash
/tmp/economic-venv/bin/python -m pytest python/tests/test_demo_console.py::test_demo_console_uses_status_endpoint_for_runtime_defaults -q
```

Expected: `1 failed` because `python/ui/app.js` currently calls `/health` and uses hard-coded defaults without `/api/v1/demo/status`.

- [ ] **Step 3: Make UI defaults mutable**

In `python/ui/app.js`, change the top-level defaults declaration from `const defaults = { ... }` to this code:

```javascript
let defaults = {
  userId: "xfg",
  scene: "activity_page",
  channel: "c01",
  source: "s01",
  activityId: "100401",
  numItems: "3",
  recentViews: "digital_accessories,coupon",
  recentPurchases: "points_mall",
};
```

Then add `demoStatus: null,` to the `state` object:

```javascript
const state = {
  recommendation: null,
  participation: null,
  lastExecution: null,
  lastInput: null,
  demoStatus: null,
};
```

- [ ] **Step 4: Add status mapping helpers**

Add these functions after `cloneData()` in `python/ui/app.js`:

```javascript
function normalizeDemoDefaults(apiDefaults = {}) {
  return {
    userId: apiDefaults.user_id ?? defaults.userId,
    scene: apiDefaults.scene ?? defaults.scene,
    channel: apiDefaults.channel ?? defaults.channel,
    source: apiDefaults.source ?? defaults.source,
    activityId: String(apiDefaults.activity_id ?? defaults.activityId),
    numItems: String(apiDefaults.num_items ?? defaults.numItems),
    recentViews: (apiDefaults.recent_views ?? defaults.recentViews.split(",")).join(","),
    recentPurchases: (apiDefaults.recent_purchases ?? defaults.recentPurchases.split(",")).join(","),
  };
}

function applyDemoStatus(status) {
  state.demoStatus = status;
  defaults = normalizeDemoDefaults(status.defaults || {});
  resetForm();

  const bigMarket = status.big_market || {};
  elements.healthBadge.textContent = bigMarket.enabled
    ? `AI 服务在线 · big-market: ${bigMarket.base_url}/api/${bigMarket.api_version}`
    : "AI 服务在线 · big-market 已关闭，使用本地推荐回退";
  elements.healthBadge.classList.remove("muted");
}
```

- [ ] **Step 5: Replace health-only startup with demo status startup**

Replace the existing `fetchHealth()` function in `python/ui/app.js` with this code:

```javascript
async function fetchDemoStatus() {
  try {
    const status = await requestJson("/api/v1/demo/status");
    applyDemoStatus(status);
    appendEvent("演示配置已加载，页面参数已同步后端默认值。");
  } catch (error) {
    elements.healthBadge.textContent = `演示配置加载失败：${error.message}`;
    elements.healthBadge.classList.add("muted");
    appendEvent(`演示配置加载失败：${error.message}`);
  }
}
```

Replace the bottom startup block:

```javascript
resetForm();
fetchHealth();
renderAll();
appendEvent("演示页已就绪，可以直接点击“生成推荐”。");
```

with this block:

```javascript
resetForm();
fetchDemoStatus().finally(() => {
  renderAll();
  appendEvent("演示页已就绪，可以直接点击“生成推荐”。");
});
```

- [ ] **Step 6: Run UI syntax and Python tests**

Run:

```bash
node --check python/ui/app.js
/tmp/economic-venv/bin/python -m pytest python/tests/test_demo_console.py -q
/tmp/economic-venv/bin/python -m pytest python/tests -q
```

Expected: Node syntax check exits `0`, demo console tests pass, then the full Python suite reports `20 passed` with the existing LibreSSL warning allowed.

- [ ] **Step 7: Commit the UI status wiring**

```bash
git add python/ui/app.js python/tests/test_demo_console.py
git commit -m "feat: load demo defaults from status endpoint"
```

## Task 4: Align Docs with the Runnable Demo Loop

**Files:**
- Modify: `docs/big-market-integration.md:1-90`
- Modify: `README.md:415-460`

- [ ] **Step 1: Add the failing docs check**

Run:

```bash
rg "/api/v1/demo/status|http://localhost:8000/demo|BIG_MARKET" docs/big-market-integration.md README.md
```

Expected: command exits `1` or reports only partial matches, because the current docs do not describe the new status endpoint and demo URL together.

- [ ] **Step 2: Update `docs/big-market-integration.md` with the demo loop**

Add this section after the "当前已接通的链路" list:

````markdown
## 本地演示入口

1. 启动 big-market 本地服务，并确认活动接口监听在 `http://localhost:8091`
2. 启动 Python AI 服务：

```bash
cd python
ECOM_BIG_MARKET_ENABLED=true \
ECOM_BIG_MARKET_BASE_URL=http://localhost:8091 \
/tmp/economic-venv/bin/python main.py
```

3. 打开演示页：`http://localhost:8000/demo`
4. 页面启动时会读取 `/api/v1/demo/status`，同步默认用户、活动、渠道和 big-market 地址
5. 点击“生成推荐”，再点击推荐卡片上的“兑换并抽奖”，完成 `推荐 -> 兑换 -> 抽奖 -> 指标回流`

如果 big-market 活动查询不可用，AI 服务会把 `business_context` 降级为空对象，并继续使用本地 mock 推荐候选，方便现场讲解降级策略。
````

Add this API note after the existing "返回结果里新增的业务上下文" section:

````markdown
## Demo 状态接口

```bash
curl http://localhost:8000/api/v1/demo/status
```

该接口返回：

- `ui_available`：演示页静态资源是否存在
- `routes`：演示页、推荐、参与活动、指标接口路径
- `defaults`：页面表单默认用户、场景、渠道、活动和行为信号
- `big_market`：当前 Python 服务读取到的 big-market 开关、地址和 API 版本
````

- [ ] **Step 3: Update README quick-start with the demo pointer**

In `README.md`, under `## 🚀 快速上手运行`, add this subsection before the language-specific commands:

````markdown
### AI + big-market 演示闭环

如果你已经在本地运行了 `big-market`，推荐先跑 Python 版演示台：

```bash
cd python
ECOM_BIG_MARKET_ENABLED=true \
ECOM_BIG_MARKET_BASE_URL=http://localhost:8091 \
/tmp/economic-venv/bin/python main.py
```

然后打开 `http://localhost:8000/demo`。页面会通过 `/api/v1/demo/status` 读取默认演示参数，并调用 `/api/v1/recommend` 与 `/api/v1/activity/participate` 完成“AI 推荐 -> DDD 兑换/抽奖 -> 指标回流”的闭环。
````

- [ ] **Step 4: Run documentation checks and full verification**

Run:

```bash
rg "/api/v1/demo/status|http://localhost:8000/demo|ECOM_BIG_MARKET" docs/big-market-integration.md README.md
node --check python/ui/app.js
/tmp/economic-venv/bin/python -m pytest python/tests -q
```

Expected: `rg` finds matches in both docs, Node syntax check exits `0`, and the full Python suite reports `20 passed` with the existing LibreSSL warning allowed.

- [ ] **Step 5: Commit the docs alignment**

```bash
git add README.md docs/big-market-integration.md
git commit -m "docs: document big-market demo loop"
```

## Self-Review

**Spec coverage:** The plan covers the next route for the current project state: fail-soft big-market read behavior, demo status metadata, UI runtime defaults, and docs that describe how to run the local loop. It deliberately leaves MQ event streaming, real product catalog enrichment, Java/Go parity, and Docker orchestration for later plans because each one is an independent subsystem.

**Placeholder scan:** The plan contains exact file paths, test names, commands, expected results, code snippets, and commit messages. It avoids vague steps and does not depend on unnamed future work.

**Type consistency:** The plan uses the existing `BigMarketService`, `settings`, `UI_DIR`, FastAPI `app`, and vanilla UI state shape. The new `/api/v1/demo/status` response uses plain dictionaries so it does not require adding new Pydantic models for a demo-only metadata endpoint.

Plan complete and saved to `docs/superpowers/plans/2026-04-11-big-market-demo-hardening.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

Which approach?
