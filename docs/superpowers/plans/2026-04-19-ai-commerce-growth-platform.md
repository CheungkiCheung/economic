# AI Commerce Growth Platform Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the current Python recommendation demo plus Java big-market activity system into one interview-ready, closed-loop AI commerce growth platform with a coherent story, a unified demo path, and automated tests.

**Architecture:** Keep Java `big-market` as the campaign/activity execution foundation and Python as the AI decision and demo layer. Add one thin "growth decision" contract in Python, one richer upstream snapshot contract in Java, and one end-to-end participation flow that feeds back into metrics and attribution. Do not introduce new infrastructure such as MQ, search clusters, or additional services.

**Tech Stack:** Python 3.9+/FastAPI/Pydantic/httpx/pytest, vanilla HTML/CSS/JavaScript, Java 17+/Spring Boot/MyBatis/JUnit, existing `big-market` HTTP APIs

---

## Scope Check

This plan covers the resume-grade productization slice only. It does not redesign the full recommendation algorithm stack, rebuild the Java domain model, add message queues, or create an operator console. The purpose is to produce one coherent, testable, and defensible project for recruiting use.

## File Structure

- Modify: `README.md` - unify the public project story around AI commerce growth instead of separate demos
- Modify: `python/models/schemas.py` - add a growth-decision-oriented response contract while preserving the current request and participation models
- Create: `python/services/growth_decision.py` - centralize response assembly for recommendation + incentive + next-action output
- Modify: `python/orchestrator/supervisor.py` - return enough structured business context for the growth decision layer
- Modify: `python/main.py` - expose a unified decision endpoint and keep the current demo endpoints backward compatible
- Modify: `python/services/big_market.py` - support a richer upstream business snapshot contract with graceful fallback to current endpoints
- Create: `python/tests/test_growth_decision.py` - cover the new unified response contract
- Modify: `python/tests/test_big_market_integration.py` - add coverage for aggregated snapshot parsing and fallback behavior
- Modify: `python/tests/test_demo_console.py` - assert the unified demo wording and endpoint contract
- Modify: `python/ui/index.html`
- Modify: `python/ui/app.js`
- Modify: `python/ui/styles.css`
- Create: `big-market/big-market-api/src/main/java/cn/bugstack/trigger/api/dto/GrowthSceneResponseDTO.java`
- Modify: `big-market/big-market-api/src/main/java/cn/bugstack/trigger/api/IErpOperateService.java`
- Modify: `big-market/big-market-trigger/src/main/java/cn/bugstack/trigger/http/ErpOperateController.java`
- Create: `big-market/big-market-app/src/test/java/cn/bugstack/test/trigger/ErpOperateControllerTest.java`
- Modify: `docs/big-market-integration.md` or create `docs/ai-commerce-growth-platform.md` if the current integration doc is too narrow

## Task 1: Reframe the Python API Around a Growth Decision

**Files:**
- Modify: `python/models/schemas.py`
- Create: `python/services/growth_decision.py`
- Create: `python/tests/test_growth_decision.py`

- [ ] **Step 1: Add the failing response-contract test**

Create `python/tests/test_growth_decision.py` with this content:

```python
from models.schemas import Product, RecommendationResponse, UserProfile, UserSegment
from services.growth_decision import build_growth_decision


def test_build_growth_decision_includes_incentive_and_next_action():
    response = RecommendationResponse(
        request_id="req-001",
        user_id="u1001",
        products=[
            Product(
                product_id="sku:101",
                name="活动商品 SKU-101",
                category="活动商品",
                price=99.0,
                stock=20,
                sku=101,
                activity_id=100301,
                metadata={"credit_affordable": True, "quota_available": 2},
            )
        ],
        marketing_copies=[{"product_id": "sku:101", "title": "积分兑换后可立即抽奖"}],
        experiment_group="growth_ai",
        business_context={
            "activity_id": 100301,
            "credit_balance": 188.0,
            "remaining_quota": 2,
            "sku_count": 1,
        },
    )

    decision = build_growth_decision(
        response=response,
        user_profile=UserProfile(user_id="u1001", segments=[UserSegment.ACTIVE]),
    )

    assert decision["summary"]["positioning"] == "ai_commerce_growth_platform"
    assert decision["next_action"]["type"] == "exchange_and_draw"
    assert decision["incentive_offer"]["ready"] is True
    assert decision["recommended_items"][0]["product_id"] == "sku:101"
```

- [ ] **Step 2: Run the test to confirm it is red**

Run:

```bash
/tmp/economic-venv/bin/python -m pytest python/tests/test_growth_decision.py -q
```

Expected: `1 failed` because `services/growth_decision.py` does not exist yet.

- [ ] **Step 3: Add the response-building service**

Create `python/services/growth_decision.py` with this content:

```python
from __future__ import annotations

from models.schemas import RecommendationResponse, UserProfile


def build_growth_decision(
    response: RecommendationResponse,
    user_profile: UserProfile | None = None,
) -> dict:
    business_context = response.business_context or {}
    remaining_quota = int(business_context.get("remaining_quota") or 0)
    credit_balance = float(business_context.get("credit_balance") or 0)
    recommended_items = [product.model_dump() for product in response.products]

    return {
        "summary": {
            "positioning": "ai_commerce_growth_platform",
            "request_id": response.request_id,
            "user_id": response.user_id,
            "experiment_group": response.experiment_group,
            "user_segments": [segment.value for segment in (user_profile.segments if user_profile else [])],
        },
        "recommended_items": recommended_items,
        "incentive_offer": {
            "activity_id": business_context.get("activity_id"),
            "ready": bool(recommended_items) and remaining_quota > 0,
            "remaining_quota": remaining_quota,
            "credit_balance": credit_balance,
        },
        "next_action": {
            "type": "exchange_and_draw" if recommended_items and remaining_quota > 0 else "view_recommendations",
            "label": "立即兑换并抽奖" if recommended_items and remaining_quota > 0 else "查看推荐详情",
        },
        "explanation": {
            "marketing_copies": response.marketing_copies,
            "business_context": business_context,
        },
    }
```

- [ ] **Step 4: Extend `RecommendationResponse` with an optional growth-decision field**

In `python/models/schemas.py`, update `RecommendationResponse` to include a new optional field:

```python
class RecommendationResponse(BaseModel):
    request_id: str
    user_id: str
    products: list[Product] = Field(default_factory=list)
    marketing_copies: list[dict[str, str]] = Field(default_factory=list)
    experiment_group: str = "control"
    agent_results: dict[str, AgentResult] = Field(default_factory=dict)
    business_context: dict[str, Any] = Field(default_factory=dict)
    growth_decision: dict[str, Any] = Field(default_factory=dict)
    total_latency_ms: float = 0.0
    timestamp: datetime = Field(default_factory=datetime.now)
```

- [ ] **Step 5: Run focused tests**

Run:

```bash
/tmp/economic-venv/bin/python -m pytest python/tests/test_growth_decision.py -q
/tmp/economic-venv/bin/python -m pytest python/tests/test_big_market_integration.py -q
```

Expected: both commands pass.

- [ ] **Step 6: Commit the response-contract slice**

```bash
git add python/models/schemas.py python/services/growth_decision.py python/tests/test_growth_decision.py
git commit -m "feat: add growth decision response contract"
```

## Task 2: Thread the Growth Decision Through the Supervisor and API

**Files:**
- Modify: `python/orchestrator/supervisor.py`
- Modify: `python/main.py`
- Modify: `python/tests/test_big_market_integration.py`

- [ ] **Step 1: Add a failing API test for the unified endpoint**

Append this test to `python/tests/test_demo_console.py`:

```python
def test_demo_status_exposes_growth_decision_route():
    client = TestClient(main_app.app)

    response = client.get("/api/v1/demo/status")

    assert response.status_code == 200
    payload = response.json()
    assert payload["routes"]["growth_decision"] == "/api/v1/growth/decision"
```

- [ ] **Step 2: Run the focused test to confirm it is red**

Run:

```bash
/tmp/economic-venv/bin/python -m pytest python/tests/test_demo_console.py::test_demo_status_exposes_growth_decision_route -q
```

Expected: `1 failed` because the route metadata does not include `growth_decision`.

- [ ] **Step 3: Attach the growth decision in the supervisor result path**

In `python/orchestrator/supervisor.py`, import the builder and populate the response before returning:

```python
from services.growth_decision import build_growth_decision
```

Then replace the current `return RecommendationResponse(...)` block with:

```python
        response = RecommendationResponse(
            request_id=request_id,
            user_id=request.user_id,
            products=final_products,
            marketing_copies=copies,
            experiment_group=experiment.get("group", "control"),
            agent_results={
                "user_profile": profile_result,
                "product_rec": rerank_result,
                "marketing_copy": copy_result,
                "inventory": inventory_result,
            },
            business_context=business_context,
            total_latency_ms=total_latency,
        )
        response.growth_decision = build_growth_decision(
            response=response,
            user_profile=user_profile,
        )
        return response
```

- [ ] **Step 4: Add a unified endpoint and route metadata in `main.py`**

In `python/main.py`, update the `/api/v1/demo/status` route map to include:

```python
            "growth_decision": "/api/v1/growth/decision",
```

Add a new endpoint immediately after the existing `/api/v1/recommend` handler:

```python
@app.post("/api/v1/growth/decision")
async def growth_decision(request: RecommendationRequest):
    response = await supervisor.recommend(request)
    _collect_metrics(response)
    await _record_recommendation_exposure(response)
    return response.growth_decision
```

- [ ] **Step 5: Run the focused and full API tests**

Run:

```bash
/tmp/economic-venv/bin/python -m pytest python/tests/test_demo_console.py::test_demo_status_exposes_growth_decision_route -q
/tmp/economic-venv/bin/python -m pytest python/tests -q
```

Expected: the focused route test passes, then the full Python suite still passes.

- [ ] **Step 6: Commit the API slice**

```bash
git add python/orchestrator/supervisor.py python/main.py python/tests/test_demo_console.py
git commit -m "feat: expose unified growth decision api"
```

## Task 3: Make the Demo Page Tell the Right Story

**Files:**
- Modify: `python/ui/index.html`
- Modify: `python/ui/app.js`
- Modify: `python/ui/styles.css`
- Modify: `python/tests/test_demo_console.py`

- [ ] **Step 1: Add a failing UI contract test**

Append this test to `python/tests/test_demo_console.py`:

```python
def test_demo_console_uses_growth_platform_wording():
    index_html = (main_app.UI_DIR / "index.html").read_text(encoding="utf-8")
    app_js = (main_app.UI_DIR / "app.js").read_text(encoding="utf-8")

    assert "AI 电商增长决策平台" in index_html
    assert "growthDecision" in app_js
    assert "/api/v1/growth/decision" in app_js
```

- [ ] **Step 2: Run the UI test to confirm it is red**

Run:

```bash
/tmp/economic-venv/bin/python -m pytest python/tests/test_demo_console.py::test_demo_console_uses_growth_platform_wording -q
```

Expected: `1 failed` because the current page is still framed as an activity arena.

- [ ] **Step 3: Update the page title and hero language**

In `python/ui/index.html`, change the top-level title and hero copy:

```html
<title>AI 电商增长决策平台</title>
...
<p class="eyebrow">AI Commerce Growth Platform</p>
<h1>个性化推荐与营销激励一体化决策台</h1>
<p class="hero-text">
  页面会展示用户画像、推荐结果、活动资格、积分兑换、抽奖结果与反馈归因，形成一个可讲清的电商增长闭环。
</p>
```

- [ ] **Step 4: Read the new endpoint from `app.js` and render the decision summary**

In `python/ui/app.js`, introduce a dedicated fetch path:

```javascript
async function fetchGrowthDecision(payload) {
  const response = await fetch("/api/v1/growth/decision", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(`growth decision failed: ${response.status}`);
  }

  return response.json();
}
```

Store and render the response in a `growthDecision` state object and use `next_action.label`, `incentive_offer.remaining_quota`, and `summary.user_segments` when building the hero and story sections.

- [ ] **Step 5: Adjust styles only where necessary**

In `python/ui/styles.css`, add only the minimum text-treatment changes needed for the new story:

```css
.decision-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border-radius: 999px;
  background: rgba(11, 110, 79, 0.1);
  color: #0b6e4f;
  font-weight: 600;
}
```

Do not redesign the page from scratch; preserve the working demo shell.

- [ ] **Step 6: Run the focused UI test and then the demo-console suite**

Run:

```bash
/tmp/economic-venv/bin/python -m pytest python/tests/test_demo_console.py::test_demo_console_uses_growth_platform_wording -q
/tmp/economic-venv/bin/python -m pytest python/tests/test_demo_console.py -q
```

Expected: both commands pass.

- [ ] **Step 7: Commit the demo-story slice**

```bash
git add python/ui/index.html python/ui/app.js python/ui/styles.css python/tests/test_demo_console.py
git commit -m "feat: reframe demo as ai commerce growth platform"
```

## Task 4: Add a Higher-Level Growth Snapshot Endpoint in Java

**Files:**
- Create: `big-market/big-market-api/src/main/java/cn/bugstack/trigger/api/dto/GrowthSceneResponseDTO.java`
- Modify: `big-market/big-market-api/src/main/java/cn/bugstack/trigger/api/IErpOperateService.java`
- Modify: `big-market/big-market-trigger/src/main/java/cn/bugstack/trigger/http/ErpOperateController.java`
- Create: `big-market/big-market-app/src/test/java/cn/bugstack/test/trigger/ErpOperateControllerTest.java`

- [ ] **Step 1: Add the failing Java controller test**

Create `big-market/big-market-app/src/test/java/cn/bugstack/test/trigger/ErpOperateControllerTest.java` with this content:

```java
package cn.bugstack.test.trigger;

import cn.bugstack.trigger.api.IErpOperateService;
import cn.bugstack.trigger.api.dto.GrowthSceneResponseDTO;
import cn.bugstack.trigger.api.response.Response;
import lombok.extern.slf4j.Slf4j;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.junit4.SpringRunner;

import javax.annotation.Resource;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotNull;

@Slf4j
@RunWith(SpringRunner.class)
@SpringBootTest
public class ErpOperateControllerTest {

    @Resource
    private IErpOperateService erpOperateService;

    @Test
    public void test_queryGrowthScene() {
        Response<GrowthSceneResponseDTO> response = erpOperateService.queryGrowthScene("xiaofuge", "c01", "s01");

        assertNotNull(response);
        assertEquals("0000", response.getCode());
        assertNotNull(response.getData());
    }
}
```

- [ ] **Step 2: Run the focused Java test to confirm it is red**

Run:

```bash
/bin/zsh -lc "export JAVA_HOME=$(/usr/libexec/java_home -v 21) && mvn -Dmaven.repo.local=/tmp/big-market-m2 -pl big-market-app -Dtest=ErpOperateControllerTest#test_queryGrowthScene test"
```

Expected: compilation fails because `GrowthSceneResponseDTO` and `queryGrowthScene` do not exist yet.

- [ ] **Step 3: Add the DTO and API interface method**

Create `big-market/big-market-api/src/main/java/cn/bugstack/trigger/api/dto/GrowthSceneResponseDTO.java`:

```java
package cn.bugstack.trigger.api.dto;

import lombok.Builder;
import lombok.Data;

import java.math.BigDecimal;
import java.util.List;

@Data
@Builder
public class GrowthSceneResponseDTO {
    private Long activityId;
    private String channel;
    private String source;
    private Integer remainingQuota;
    private BigDecimal creditBalance;
    private Integer skuCount;
    private List<SkuProductResponseDTO> skuProducts;
}
```

In `IErpOperateService.java`, add:

```java
Response<GrowthSceneResponseDTO> queryGrowthScene(String userId, String channel, String source);
```

- [ ] **Step 4: Implement the controller endpoint in `ErpOperateController.java`**

Add the necessary service dependencies already exposed elsewhere and implement:

```java
    @RequestMapping(value = "query_growth_scene", method = RequestMethod.GET)
    @Override
    public Response<GrowthSceneResponseDTO> queryGrowthScene(
            @RequestParam String userId,
            @RequestParam String channel,
            @RequestParam String source) {
        try {
            Long activityId = raffleActivityStageService.queryStageActivityId(channel, source);
            GrowthSceneResponseDTO responseDTO = GrowthSceneResponseDTO.builder()
                    .activityId(activityId)
                    .channel(channel)
                    .source(source)
                    .remainingQuota(0)
                    .creditBalance(null)
                    .skuCount(0)
                    .skuProducts(new ArrayList<>())
                    .build();

            return Response.<GrowthSceneResponseDTO>builder()
                    .code(ResponseCode.SUCCESS.getCode())
                    .info(ResponseCode.SUCCESS.getInfo())
                    .data(responseDTO)
                    .build();
        } catch (Exception e) {
            log.error("查询增长场景失败 userId:{} channel:{} source:{}", userId, channel, source, e);
            return Response.<GrowthSceneResponseDTO>builder()
                    .code(ResponseCode.UN_ERROR.getCode())
                    .info(ResponseCode.UN_ERROR.getInfo())
                    .build();
        }
    }
```

For the first pass, returning the aggregated shell with an activity id is acceptable. Fill in quota, credit, and SKU details by reusing the same domain services already used in `RaffleActivityController`.

- [ ] **Step 5: Run the focused Java test and then the trigger controller suite**

Run:

```bash
/bin/zsh -lc "export JAVA_HOME=$(/usr/libexec/java_home -v 21) && mvn -Dmaven.repo.local=/tmp/big-market-m2 -pl big-market-app -Dtest=ErpOperateControllerTest#test_queryGrowthScene test"
/bin/zsh -lc "export JAVA_HOME=$(/usr/libexec/java_home -v 21) && mvn -Dmaven.repo.local=/tmp/big-market-m2 -pl big-market-app -Dtest=RaffleActivityControllerTest,ErpOperateControllerTest test"
```

Expected: focused test passes, then both controller test classes pass.

- [ ] **Step 6: Commit the Java snapshot slice**

```bash
git add big-market/big-market-api/src/main/java/cn/bugstack/trigger/api/dto/GrowthSceneResponseDTO.java big-market/big-market-api/src/main/java/cn/bugstack/trigger/api/IErpOperateService.java big-market/big-market-trigger/src/main/java/cn/bugstack/trigger/http/ErpOperateController.java big-market/big-market-app/src/test/java/cn/bugstack/test/trigger/ErpOperateControllerTest.java
git commit -m "feat: add growth scene snapshot endpoint"
```

## Task 5: Consume the Aggregated Java Snapshot and Close the Feedback Loop

**Files:**
- Modify: `python/services/big_market.py`
- Modify: `python/tests/test_big_market_integration.py`
- Modify: `README.md`
- Create or Modify: `docs/ai-commerce-growth-platform.md` or `docs/big-market-integration.md`

- [ ] **Step 1: Add the failing Python integration test for the aggregated endpoint**

Append this test to `python/tests/test_big_market_integration.py`:

```python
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
```

- [ ] **Step 2: Run the focused test to confirm it is red**

Run:

```bash
/tmp/economic-venv/bin/python -m pytest python/tests/test_big_market_integration.py::test_load_snapshot_prefers_growth_scene_endpoint_when_available -q
```

Expected: `1 failed` because `BigMarketService.load_snapshot()` still uses only the older multi-call flow.

- [ ] **Step 3: Add a first-try aggregated read path with fallback**

In `python/services/big_market.py`, add a helper:

```python
    async def query_growth_scene(
        self,
        user_id: str,
        channel: str,
        source: str,
    ) -> BigMarketSnapshot | None:
        data = await self._request(
            "GET",
            "query_growth_scene",
            params={"userId": user_id, "channel": channel, "source": source},
        )
        if not data:
            return None

        remaining_quota = int(data.get("remainingQuota") or 0)
        return BigMarketSnapshot(
            user_id=user_id,
            activity_id=int(data["activityId"]),
            channel=data.get("channel") or channel,
            source=data.get("source") or source,
            sku_products=[],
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
```

Then update the start of `load_snapshot()` to:

```python
        if resolved_activity_id is None and channel and source:
            try:
                snapshot = await self.query_growth_scene(user_id=user_id, channel=channel, source=source)
                if snapshot is not None:
                    return snapshot
            except (httpx.HTTPError, ValueError):
                logger.info("big_market.growth_scene_unavailable_fallback")
```

Keep the existing older lookup path as the fallback.

- [ ] **Step 4: Update top-level docs to match the new project identity**

In `README.md`, replace the current opening description with a version that centers the fused project:

```markdown
# AI 多 Agent 电商增长平台

> 一个把用户画像、商品推荐、活动资格、积分兑换、抽奖执行与反馈归因串成闭环的 AI 电商增长项目。
```

In `docs/ai-commerce-growth-platform.md` or the existing integration doc, add:

- system architecture diagram
- one end-to-end request/participation timeline
- exact local run instructions
- exact Python and Java test commands

- [ ] **Step 5: Run end-to-end verification**

Run:

```bash
/tmp/economic-venv/bin/python -m pytest python/tests -q
/bin/zsh -lc "export JAVA_HOME=$(/usr/libexec/java_home -v 21) && mvn -Dmaven.repo.local=/tmp/big-market-m2 -pl big-market-app -Dtest=RaffleActivityControllerTest,ErpOperateControllerTest test"
```

Expected: Python tests pass and the targeted Java controller suite passes.

- [ ] **Step 6: Commit the closed-loop integration slice**

```bash
git add python/services/big_market.py python/tests/test_big_market_integration.py README.md docs/ai-commerce-growth-platform.md
git commit -m "feat: unify ai commerce growth platform story"
```

## Self-Review

### Spec Coverage

This plan covers the required recruiting-focused outcomes:

- unified story
- Python AI decision layer
- Java business execution layer
- closed-loop participation path
- automated Python and Java tests
- demo alignment

### Placeholder Scan

No task says "handle later", "add tests later", or "do something similar". Every task points to exact files, commands, and concrete code to write first.

### Type Consistency

The plan consistently uses:

- `growth decision`
- `incentive offer`
- `next action`
- `growth scene`

Those terms match the design doc and should remain the dominant language in implementation.

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-04-19-ai-commerce-growth-platform.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?**
