# Enterprise Growth Dashboard Frontend Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade the existing `/demo` page into an interview-ready enterprise AI commerce growth command center that shows business metrics, AI decisions, Agent execution, evaluation, Java execution, and system resilience in one coherent frontend.

**Architecture:** Keep the current FastAPI-served vanilla HTML/CSS/JavaScript frontend for Phase 1 so the project remains easy to run and demo. Build the interface around existing APIs: `/api/v1/demo/status`, `/api/v1/growth/decision`, `/api/v1/activity/participate`, `/api/v1/metrics`, and `/api/v1/growth/evaluate`. Do not introduce React, Next.js, npm, or a separate frontend service in this phase.

**Tech Stack:** FastAPI static files, vanilla HTML/CSS/JavaScript, Python pytest static-contract tests, existing Python service APIs, existing Java `big-market` integration

---

## Scope Check

This plan covers the Phase 1 enterprise frontend upgrade only. It does not create a separate React application, integrate CopilotKit, add AG-UI protocol streaming, or rebuild the backend API surface. Those are valid Phase 2 ideas after the current demo becomes a stable, polished recruiting showcase.

## Open-Source References

- `shadcn/ui` dashboard blocks: use as visual inspiration for dense enterprise cards, command-center layouts, and responsive dashboard rhythm.
- `Tremor` and `Recharts`: use as reference for KPI and chart composition, but do not add them in Phase 1 because the current frontend has no JavaScript build system.
- `assistant-ui`, `CopilotKit`, and `AG-UI`: use as Phase 2 references for an Agent explanation panel or streaming Agent event protocol. Phase 1 should represent Agent execution with deterministic cards and timelines from existing response data.
- `Dify`, `Flowise`, `AutoGen Studio`, and `OpenHands`: use as product references for workflow/event-log design. Do not embed or depend on them.

## File Structure

- Modify: `python/tests/test_demo_console.py` - add static frontend contract tests for enterprise sections, metric/eval functions, Agent trace rendering, and system health rendering.
- Modify: `python/ui/index.html` - restructure the page into command-center sections while preserving current form, recommendation, draw modal, and demo asset loading.
- Modify: `python/ui/app.js` - add metrics/evaluation state, refresh orchestration, render functions for KPI strip, Agent trace, evaluation panel, system health, and API evidence.
- Modify: `python/ui/styles.css` - replace the current activity-page visual hierarchy with an enterprise command-center system while preserving mobile responsiveness.
- Modify: `docs/growth-iteration-timeline.md` - record the frontend iteration as another “发现问题 -> 换方案 -> 复测 -> 提升” stage.
- Optional later: `docs/superpowers/specs/2026-04-20-react-agent-dashboard-phase2.zh-CN.md` - only create this after Phase 1 is accepted and the user asks for a separate React/agent UI upgrade.

## Design Direction

The frontend should communicate this story in 10 seconds:

`Java 业务快照 -> Python AI 增长决策 -> 曝光/点击/转化回流 -> 兑换抽奖执行 -> Agent 规则评测 -> 系统韧性状态`

The layout should feel like an internal enterprise growth cockpit, not a consumer shopping page. Use a high-density dashboard with a strong top command bar, KPI strip, decision workbench, Agent trace, evaluation matrix, live execution feed, and resilience panel.

## Task 1: Add Static Frontend Contract Tests

**Files:**
- Modify: `python/tests/test_demo_console.py`

- [ ] **Step 1: Write the failing enterprise layout test**

Append this test to `python/tests/test_demo_console.py`:

```python
def test_demo_console_contains_enterprise_command_center_sections():
    index_html = (main_app.UI_DIR / "index.html").read_text(encoding="utf-8")

    assert "AI Commerce Growth Command Center" in index_html
    assert 'id="kpiStrip"' in index_html
    assert 'id="decisionWorkbench"' in index_html
    assert 'id="agentTracePanel"' in index_html
    assert 'id="evaluationPanel"' in index_html
    assert 'id="systemHealthPanel"' in index_html
    assert 'id="apiEvidencePanel"' in index_html
```

- [ ] **Step 2: Write the failing JavaScript capability test**

Append this test to `python/tests/test_demo_console.py`:

```python
def test_demo_console_renders_metrics_evaluation_and_system_health():
    app_js = (main_app.UI_DIR / "app.js").read_text(encoding="utf-8")

    assert "fetchMetrics" in app_js
    assert "fetchGrowthEvaluation" in app_js
    assert "renderKpiStrip" in app_js
    assert "renderAgentTrace" in app_js
    assert "renderEvaluationPanel" in app_js
    assert "renderSystemHealth" in app_js
    assert "renderApiEvidence" in app_js
```

- [ ] **Step 3: Write the failing visual-system test**

Append this test to `python/tests/test_demo_console.py`:

```python
def test_demo_console_uses_enterprise_dashboard_visual_tokens():
    styles = (main_app.UI_DIR / "styles.css").read_text(encoding="utf-8")

    assert "--surface-command" in styles
    assert "--accent-cyan" in styles
    assert ".command-grid" in styles
    assert ".kpi-strip" in styles
    assert ".agent-trace" in styles
    assert ".eval-check" in styles
    assert "@media (max-width: 860px)" in styles
```

- [ ] **Step 4: Run focused tests to confirm they are red**

Run:

```bash
PYTHONPYCACHEPREFIX=/tmp /tmp/economic-venv/bin/python -m pytest python/tests/test_demo_console.py -q
```

Expected: existing tests pass and the three new tests fail because the enterprise sections and render functions do not exist yet.

## Task 2: Restructure HTML Into a Command Center

**Files:**
- Modify: `python/ui/index.html`

- [ ] **Step 1: Rename the hero positioning**

In `python/ui/index.html`, change the hero eyebrow and title to:

```html
<p class="eyebrow">AI Commerce Growth Command Center</p>
<h1>AI 电商增长指挥舱</h1>
```

Update the hero text to:

```html
<p class="hero-text">
  一屏展示 Java 活动快照、Python AI 决策、Agent 评测、抽奖执行与增长指标回流，让面试官能直接看到完整业务闭环。
</p>
```

- [ ] **Step 2: Add KPI strip after the hero**

Insert this section immediately after `</header>`:

```html
<section id="kpiStrip" class="kpi-strip" aria-label="增长指标概览">
  <article class="kpi-card">
    <span>曝光</span>
    <strong data-kpi="exposures">--</strong>
    <small>recommendation_exposure</small>
  </article>
  <article class="kpi-card">
    <span>点击</span>
    <strong data-kpi="clicks">--</strong>
    <small>recommendation_click</small>
  </article>
  <article class="kpi-card">
    <span>转化</span>
    <strong data-kpi="conversions">--</strong>
    <small>recommendation_conversion</small>
  </article>
  <article class="kpi-card accent">
    <span>CTR / CVR</span>
    <strong data-kpi="rate">--</strong>
    <small>按实验组实时归因</small>
  </article>
</section>
```

- [ ] **Step 3: Add decision workbench anchor**

On the current shelf panel section, add the id:

```html
<section id="decisionWorkbench" class="panel shelf-panel">
```

- [ ] **Step 4: Add Agent trace panel**

Insert this panel inside `<main class="activity-layout">` after the story panel:

```html
<section id="agentTracePanel" class="panel agent-panel">
  <div class="panel-head">
    <div>
      <h2>Agent 决策链路</h2>
      <p class="meta-text">把多 Agent 编排讲成可观察的工程链路，而不是一句“用了 AI”。</p>
    </div>
  </div>
  <div id="agentTrace" class="agent-trace"></div>
</section>
```

- [ ] **Step 5: Add evaluation panel**

Insert this panel after the Agent trace panel:

```html
<section id="evaluationPanel" class="panel eval-panel">
  <div class="panel-head">
    <div>
      <h2>Agent 评测矩阵</h2>
      <p class="meta-text">离线规则评测保证推荐不违反库存、额度、归因和下一步动作约束。</p>
    </div>
  </div>
  <div id="evaluationSummary" class="evaluation-summary"></div>
  <div id="evaluationChecks" class="evaluation-checks"></div>
</section>
```

- [ ] **Step 6: Add system health and API evidence panels**

Insert these panels before the recap panel:

```html
<section id="systemHealthPanel" class="panel health-panel">
  <div class="panel-head">
    <div>
      <h2>系统韧性</h2>
      <p class="meta-text">展示 big-market 连接、熔断状态和本地联调边界，方便回答高并发和低资源问题。</p>
    </div>
  </div>
  <div id="systemHealth" class="health-grid"></div>
</section>

<section id="apiEvidencePanel" class="panel evidence-panel">
  <div class="panel-head">
    <div>
      <h2>接口证据</h2>
      <p class="meta-text">把 request_id、实验组、活动 ID、SKU 和抽奖结果保留下来，支撑面试现场追问。</p>
    </div>
  </div>
  <div id="apiEvidence" class="api-evidence"></div>
</section>
```

- [ ] **Step 7: Run static test to verify partial progress**

Run:

```bash
PYTHONPYCACHEPREFIX=/tmp /tmp/economic-venv/bin/python -m pytest python/tests/test_demo_console.py::test_demo_console_contains_enterprise_command_center_sections -q
```

Expected: the enterprise layout test passes.

## Task 3: Add Metrics, Evaluation, and Health State in JavaScript

**Files:**
- Modify: `python/ui/app.js`

- [ ] **Step 1: Add new state fields**

Extend the `state` object with:

```javascript
  metrics: null,
  evaluation: null,
  lastApiEvidence: [],
```

- [ ] **Step 2: Register new DOM elements**

Extend the `elements` object with:

```javascript
  kpiStrip: document.getElementById("kpiStrip"),
  agentTrace: document.getElementById("agentTrace"),
  evaluationSummary: document.getElementById("evaluationSummary"),
  evaluationChecks: document.getElementById("evaluationChecks"),
  systemHealth: document.getElementById("systemHealth"),
  apiEvidence: document.getElementById("apiEvidence"),
```

- [ ] **Step 3: Add API evidence helper**

Add this function after `appendEvent`:

```javascript
function rememberApiEvidence(label, payload) {
  state.lastApiEvidence = [
    {
      label,
      time: new Date().toLocaleTimeString("zh-CN", { hour12: false }),
      payload: cloneData(payload),
    },
    ...state.lastApiEvidence,
  ].slice(0, 6);
}
```

- [ ] **Step 4: Add metrics loader**

Add this function after `requestJson`:

```javascript
async function fetchMetrics() {
  const metrics = await requestJson("/api/v1/metrics");
  state.metrics = metrics;
  rememberApiEvidence("GET /api/v1/metrics", metrics);
  return metrics;
}
```

- [ ] **Step 5: Add evaluation loader**

Add this function after `fetchMetrics`:

```javascript
async function fetchGrowthEvaluation(payload) {
  const evaluation = await requestJson("/api/v1/growth/evaluate", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  state.evaluation = evaluation.evaluation || null;
  rememberApiEvidence("POST /api/v1/growth/evaluate", evaluation);
  return evaluation;
}
```

- [ ] **Step 6: Add dashboard refresh orchestrator**

Add this function after `fetchGrowthEvaluation`:

```javascript
async function refreshEnterpriseInsights(payload) {
  const jobs = [fetchMetrics()];
  if (payload) {
    jobs.push(fetchGrowthEvaluation(payload));
  }
  const results = await Promise.allSettled(jobs);
  const failed = results.filter((item) => item.status === "rejected");
  if (failed.length > 0) {
    appendEvent(`企业面板有 ${failed.length} 个数据源刷新失败，核心推荐链路不受影响。`);
  }
  renderKpiStrip();
  renderEvaluationPanel();
  renderSystemHealth();
  renderApiEvidence();
}
```

- [ ] **Step 7: Store API evidence in existing flows**

In `fetchDemoStatus`, after `applyDemoStatus(status);`, add:

```javascript
    rememberApiEvidence("GET /api/v1/demo/status", status);
```

In `triggerRecommendation`, after `state.growthDecision = response;`, add:

```javascript
    rememberApiEvidence("POST /api/v1/growth/decision", response);
```

In `participateSelectedProduct`, after `const participation = await requestJson(...)`, add:

```javascript
    rememberApiEvidence("POST /api/v1/activity/participate", participation);
```

- [ ] **Step 8: Refresh enterprise insights after decision and participation**

In `triggerRecommendation`, after `void recordGrowthDecisionExposures(response);`, add:

```javascript
    void refreshEnterpriseInsights(payload);
```

In `participateSelectedProduct`, after `void recordGrowthDecisionExposures(refreshed);`, add:

```javascript
    void refreshEnterpriseInsights(readFormValues());
```

- [ ] **Step 9: Run focused JavaScript capability test**

Run:

```bash
PYTHONPYCACHEPREFIX=/tmp /tmp/economic-venv/bin/python -m pytest python/tests/test_demo_console.py::test_demo_console_renders_metrics_evaluation_and_system_health -q
```

Expected: the JavaScript capability test passes after render functions are added in Task 4.

## Task 4: Render Enterprise Panels

**Files:**
- Modify: `python/ui/app.js`

- [ ] **Step 1: Add funnel selector helper**

Add this function after `getDecisionContext`:

```javascript
function getActiveFunnel() {
  const group = state.growthDecision?.summary?.experiment_group || "control";
  return state.metrics?.business?.funnels?.[group] || {
    exposures: 0,
    clicks: 0,
    conversions: 0,
    ctr: 0,
    cvr: 0,
    conversion_per_exposure: 0,
  };
}
```

- [ ] **Step 2: Add KPI renderer**

Add this function before `renderAll`:

```javascript
function renderKpiStrip() {
  if (!elements.kpiStrip) {
    return;
  }
  const funnel = getActiveFunnel();
  const values = {
    exposures: funnel.exposures,
    clicks: funnel.clicks,
    conversions: funnel.conversions,
    rate: `${Math.round((funnel.ctr || 0) * 100)}% / ${Math.round((funnel.cvr || 0) * 100)}%`,
  };
  Object.entries(values).forEach(([key, value]) => {
    const node = elements.kpiStrip.querySelector(`[data-kpi="${key}"]`);
    if (node) {
      node.textContent = formatMetric(value);
    }
  });
}
```

- [ ] **Step 3: Add Agent trace renderer**

Add this function before `renderAll`:

```javascript
function renderAgentTrace() {
  if (!elements.agentTrace) {
    return;
  }
  const decision = state.growthDecision;
  const context = getDecisionContext();
  const items = getDecisionItems();
  const steps = [
    ["UserProfileAgent", decision?.summary?.user_segments?.join(" / ") || "等待用户分层", "识别用户意图和最近行为"],
    ["ProductRecAgent", `${items.length} 个候选权益`, "结合 Java SKU 快照生成推荐列表"],
    ["InventoryAgent", `${formatMetric(context.sku_count)} 个活动 SKU`, "过滤库存、额度和积分可承受性"],
    ["MarketingCopyAgent", `${getDecisionCopies().length} 条文案`, "为每个权益生成可解释营销文案"],
    ["GrowthDecision", decision?.next_action?.label || "等待决策", "输出下一步动作和可执行激励"],
  ];
  elements.agentTrace.innerHTML = steps
    .map(
      ([name, value, detail], index) => `
        <article class="agent-step ${decision ? "ready" : ""}">
          <span>${index + 1}</span>
          <div>
            <strong>${escapeHtml(name)}</strong>
            <p>${escapeHtml(value)}</p>
            <small>${escapeHtml(detail)}</small>
          </div>
        </article>
      `,
    )
    .join("");
}
```

- [ ] **Step 4: Add evaluation renderer**

Add this function before `renderAll`:

```javascript
function renderEvaluationPanel() {
  if (!elements.evaluationSummary || !elements.evaluationChecks) {
    return;
  }
  const evaluation = state.evaluation;
  if (!evaluation) {
    elements.evaluationSummary.innerHTML = "<strong>等待评测</strong><span>刷新推荐后会自动调用规则评测。</span>";
    elements.evaluationChecks.innerHTML = "";
    return;
  }
  elements.evaluationSummary.innerHTML = `
    <strong>${escapeHtml(evaluation.grade || "--")} · ${escapeHtml(formatMetric(evaluation.score))}</strong>
    <span>${escapeHtml(evaluation.summary?.passed_count ?? 0)} / ${escapeHtml(evaluation.summary?.checked_count ?? 0)} 检查通过</span>
  `;
  elements.evaluationChecks.innerHTML = (evaluation.checks || [])
    .map(
      (check) => `
        <article class="eval-check ${escapeHtml(check.status)}">
          <strong>${escapeHtml(check.id)}</strong>
          <span>${escapeHtml(check.status)}</span>
          <p>${escapeHtml(check.message)}</p>
        </article>
      `,
    )
    .join("");
}
```

- [ ] **Step 5: Add system health renderer**

Add this function before `renderAll`:

```javascript
function renderSystemHealth() {
  if (!elements.systemHealth) {
    return;
  }
  const health = state.demoStatus?.big_market || {};
  const rows = [
    ["big-market", health.enabled ? "已启用" : "本地兜底", health.base_url || "--"],
    ["Circuit Breaker", health.circuit_open ? "打开" : "关闭", `failure_count=${health.failure_count ?? 0}`],
    ["Reset Window", `${formatMetric(health.reset_after_seconds)}s`, "下游失败后的恢复探测窗口"],
  ];
  elements.systemHealth.innerHTML = rows
    .map(
      ([label, value, detail]) => `
        <article class="health-card ${health.circuit_open ? "danger" : "ok"}">
          <span>${escapeHtml(label)}</span>
          <strong>${escapeHtml(value)}</strong>
          <p>${escapeHtml(detail)}</p>
        </article>
      `,
    )
    .join("");
}
```

- [ ] **Step 6: Add API evidence renderer**

Add this function before `renderAll`:

```javascript
function renderApiEvidence() {
  if (!elements.apiEvidence) {
    return;
  }
  if (!state.lastApiEvidence.length) {
    elements.apiEvidence.innerHTML = "<p class=\"empty-state\">等待接口调用证据。</p>";
    return;
  }
  elements.apiEvidence.innerHTML = state.lastApiEvidence
    .map(
      (item) => `
        <article class="evidence-card">
          <div>
            <strong>${escapeHtml(item.label)}</strong>
            <span>${escapeHtml(item.time)}</span>
          </div>
          <pre>${escapeHtml(JSON.stringify(item.payload, null, 2).slice(0, 520))}</pre>
        </article>
      `,
    )
    .join("");
}
```

- [ ] **Step 7: Wire render functions into `renderAll`**

Update `renderAll` to include:

```javascript
function renderAll() {
  renderHeroMetrics();
  renderWallet();
  renderStory();
  renderProducts();
  renderAgentTrace();
  renderKpiStrip();
  renderEvaluationPanel();
  renderSystemHealth();
  renderApiEvidence();
  renderRecap();
  renderDrawModal();
}
```

- [ ] **Step 8: Run focused tests**

Run:

```bash
PYTHONPYCACHEPREFIX=/tmp /tmp/economic-venv/bin/python -m pytest python/tests/test_demo_console.py::test_demo_console_renders_metrics_evaluation_and_system_health -q
```

Expected: the JavaScript capability test passes.

## Task 5: Apply Enterprise Visual System

**Files:**
- Modify: `python/ui/styles.css`

- [ ] **Step 1: Add enterprise dashboard tokens**

In `:root`, add these variables:

```css
  --surface-command: #071417;
  --surface-panel: rgba(248, 250, 246, 0.9);
  --surface-glass: rgba(255, 255, 255, 0.68);
  --accent-cyan: #15aabf;
  --accent-lime: #84cc16;
  --accent-amber: #f59e0b;
  --ink-command: #e9fbf7;
```

- [ ] **Step 2: Add command-center grid**

Append these styles near the layout section:

```css
.command-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(360px, 0.65fr);
  gap: 18px;
}

.kpi-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
  margin: 18px 0;
}

.kpi-card {
  padding: 18px;
  border-radius: var(--radius-md);
  background: var(--surface-panel);
  border: 1px solid var(--line);
  box-shadow: var(--shadow-md);
}

.kpi-card strong {
  display: block;
  margin: 8px 0;
  font-size: clamp(1.8rem, 4vw, 3rem);
}

.kpi-card.accent {
  background: linear-gradient(135deg, var(--surface-command), #12322f);
  color: var(--ink-command);
}
```

- [ ] **Step 3: Add Agent trace and evaluation styles**

Append:

```css
.agent-trace,
.evaluation-checks,
.health-grid,
.api-evidence {
  display: grid;
  gap: 12px;
}

.agent-step,
.eval-check,
.health-card,
.evidence-card {
  padding: 14px;
  border-radius: var(--radius-sm);
  background: var(--surface-glass);
  border: 1px solid var(--line);
}

.agent-step {
  display: grid;
  grid-template-columns: 34px minmax(0, 1fr);
  align-items: start;
}

.agent-step > span {
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: var(--accent-cyan);
  color: white;
  font-weight: 700;
}

.eval-check.pass {
  border-color: rgba(45, 122, 85, 0.34);
}

.eval-check.fail {
  border-color: rgba(182, 76, 49, 0.4);
}

.health-card.danger {
  border-color: rgba(182, 76, 49, 0.4);
}

.evidence-card pre {
  max-height: 180px;
  overflow: auto;
  padding: 12px;
  border-radius: var(--radius-sm);
  background: rgba(7, 20, 23, 0.92);
  color: #d9fff6;
  font-size: 0.78rem;
}
```

- [ ] **Step 4: Add mobile breakpoint**

Append:

```css
@media (max-width: 860px) {
  .command-grid,
  .hero-shell {
    grid-template-columns: 1fr;
  }

  .kpi-strip {
    grid-template-columns: 1fr 1fr;
  }
}
```

- [ ] **Step 5: Run visual token test**

Run:

```bash
PYTHONPYCACHEPREFIX=/tmp /tmp/economic-venv/bin/python -m pytest python/tests/test_demo_console.py::test_demo_console_uses_enterprise_dashboard_visual_tokens -q
```

Expected: the visual-system test passes.

## Task 6: Verify the Full Enterprise Frontend Loop Locally

**Files:**
- Modify: `docs/growth-iteration-timeline.md`

- [ ] **Step 1: Run all Python tests**

Run:

```bash
PYTHONPYCACHEPREFIX=/tmp /tmp/economic-venv/bin/python -m pytest python/tests -q
```

Expected: all tests pass. The expected count after Task 1 is at least `43 passed` because the current baseline is `40 passed` and this plan adds 3 frontend contract tests.

- [ ] **Step 2: Start Java big-market in test profile if it is not already running**

Run this from `big-market/`:

```bash
java -Dspring.profiles.active=test -jar big-market-app/target/big-market-app.jar
```

Expected: logs include `Tomcat started on port 8099` and `Started Application`.

- [ ] **Step 3: Start Python demo server**

Run this from `python/`:

```bash
export ECOM_BIG_MARKET_BASE_URL=http://127.0.0.1:8099
PYTHONPATH=. /tmp/economic-venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Expected: logs include `Application startup complete`.

- [ ] **Step 4: Verify page and status endpoints**

Run:

```bash
curl -sS -m 5 http://127.0.0.1:8000/api/v1/demo/status
curl -sS -m 5 -o /tmp/economic-demo.html -w '%{http_code}' http://127.0.0.1:8000/demo
```

Expected: status response includes `"ui_available": true` and the `/demo` command prints `200`.

- [ ] **Step 5: Verify enterprise data sources**

Run:

```bash
curl -sS -m 10 http://127.0.0.1:8000/api/v1/metrics
curl -sS -m 10 -X POST http://127.0.0.1:8000/api/v1/growth/evaluate \
  -H 'Content-Type: application/json' \
  -d '{"user_id":"xfg","scene":"activity_page","num_items":3,"channel":"c01","source":"s01","context":{"recent_views":["digital_accessories","coupon"],"recent_purchases":["points_mall"]}}'
```

Expected: metrics response contains `business.funnels` and evaluation response contains `"passed": true`.

- [ ] **Step 6: Document the frontend iteration**

Append a new section to `docs/growth-iteration-timeline.md`:

```markdown
## 8. 企业级前端指挥舱

### 问题

- 原页面已经能演示闭环，但信息结构更像活动页，面试官需要听解释才能理解工程亮点。
- Agent 评测、漏斗指标、系统韧性和接口证据分散在接口里，没有被前端产品化。

### 换方案

- 将 `/demo` 升级为 AI Commerce Growth Command Center。
- 一屏展示 KPI、增长决策、Agent 链路、评测矩阵、系统韧性、接口证据和真实抽奖执行。
- 继续使用 FastAPI 静态前端，避免为了视觉升级引入新的构建链路和演示风险。

### 复测

- `PYTHONPYCACHEPREFIX=/tmp /tmp/economic-venv/bin/python -m pytest python/tests -q`
- `/api/v1/demo/status` 返回 `ui_available=true`
- `/demo` 返回 HTTP `200`
- `/api/v1/growth/evaluate` 返回 `passed=true`

### 提升

- 页面从“功能 demo”升级为“企业增长运营台”，更适合秋招现场展示。
- 面试讲法从口头解释变成前端可视化证据：决策、执行、回流、评测和韧性都能被看到。
```

- [ ] **Step 7: Commit the frontend dashboard slice**

Run:

```bash
git add python/tests/test_demo_console.py python/ui/index.html python/ui/app.js python/ui/styles.css docs/growth-iteration-timeline.md docs/superpowers/plans/2026-04-20-enterprise-growth-dashboard-frontend.md
git commit -m "feat: add enterprise growth dashboard plan and UI"
```

Expected: commit succeeds after all tests and local verification pass.

## Task 7: Phase 2 Decision Gate for React and Agent UI

**Files:**
- Create only if the user asks after Phase 1: `docs/superpowers/specs/2026-04-20-react-agent-dashboard-phase2.zh-CN.md`

- [ ] **Step 1: Decide whether Phase 2 is necessary**

Use this decision rule:

```text
If the user wants only autumn recruiting demo polish, stop after Phase 1.
If the user wants a full front-end engineering portfolio project, create a separate React/TypeScript plan.
If the user wants real-time Agent streaming, design AG-UI or CopilotKit integration separately.
```

- [ ] **Step 2: If Phase 2 is approved, propose this stack**

Use this stack:

```text
React + TypeScript + Vite
TanStack Query for API state
shadcn/ui for enterprise components
Recharts for metrics
assistant-ui or CopilotKit only for an Agent explanation side panel
Playwright for E2E
```

- [ ] **Step 3: Keep Phase 2 separate from the current implementation**

Write the Phase 2 spec as a new design document. Do not mix React scaffolding into the vanilla `/demo` upgrade. The current project must keep a stable no-build demo path for interviews.

## Self-Review

- Spec coverage: The plan covers dashboard information architecture, frontend file boundaries, static tests, metrics rendering, evaluation rendering, Agent trace rendering, health rendering, API evidence, local verification, and interview documentation.
- Placeholder scan: The plan contains no placeholder markers or unspecified implementation steps. Every implementation task names exact files and concrete commands.
- Type consistency: JavaScript state fields are consistently named `metrics`, `evaluation`, and `lastApiEvidence`; DOM ids are consistently named `kpiStrip`, `agentTrace`, `evaluationSummary`, `evaluationChecks`, `systemHealth`, and `apiEvidence`.
- Scope control: React, CopilotKit, AG-UI, assistant-ui, Dify, Flowise, AutoGen Studio, and OpenHands are kept as references or Phase 2 options, not Phase 1 dependencies.
