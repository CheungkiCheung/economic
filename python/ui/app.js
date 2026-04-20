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

const state = {
  growthDecision: null,
  participation: null,
  lastExecution: null,
  lastInput: null,
  demoStatus: null,
  metrics: null,
  evaluation: null,
  lastApiEvidence: [],
  selectedProductId: null,
  modalOpen: false,
  modalExecution: null,
  isDrawing: false,
  drawError: "",
};

const elements = {
  form: document.getElementById("recommendForm"),
  resetButton: document.getElementById("resetButton"),
  recommendButton: document.getElementById("recommendButton"),
  resultState: document.getElementById("resultState"),
  productGrid: document.getElementById("productGrid"),
  requestMeta: document.getElementById("requestMeta"),
  resultRecap: document.getElementById("resultRecap"),
  executionMeta: document.getElementById("executionMeta"),
  walletSummary: document.getElementById("walletSummary"),
  campaignStory: document.getElementById("campaignStory"),
  eventFeed: document.getElementById("eventFeed"),
  healthBadge: document.getElementById("healthBadge"),
  heroDecisionBadge: document.getElementById("heroDecisionBadge"),
  activeUser: document.getElementById("activeUser"),
  activeActivity: document.getElementById("activeActivity"),
  activeChannel: document.getElementById("activeChannel"),
  heroBalanceValue: document.getElementById("heroBalanceValue"),
  heroQuotaValue: document.getElementById("heroQuotaValue"),
  kpiStrip: document.getElementById("kpiStrip"),
  agentTrace: document.getElementById("agentTrace"),
  evaluationSummary: document.getElementById("evaluationSummary"),
  evaluationChecks: document.getElementById("evaluationChecks"),
  systemHealth: document.getElementById("systemHealth"),
  apiEvidence: document.getElementById("apiEvidence"),
  drawModal: document.getElementById("drawModal"),
  drawCloseButton: document.getElementById("drawCloseButton"),
  drawProductName: document.getElementById("drawProductName"),
  drawProductCopy: document.getElementById("drawProductCopy"),
  drawProductTags: document.getElementById("drawProductTags"),
  drawProductPrice: document.getElementById("drawProductPrice"),
  drawBalanceValue: document.getElementById("drawBalanceValue"),
  drawQuotaValue: document.getElementById("drawQuotaValue"),
  drawStage: document.getElementById("drawStage"),
  drawStageHint: document.getElementById("drawStageHint"),
  drawConfirmButton: document.getElementById("drawConfirmButton"),
  drawResultPanel: document.getElementById("drawResultPanel"),
};

const numberFormatter = new Intl.NumberFormat("zh-CN", {
  minimumFractionDigits: 0,
  maximumFractionDigits: 2,
});

function $(id) {
  return document.getElementById(id);
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function cloneData(value) {
  return JSON.parse(JSON.stringify(value));
}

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

function formatMetric(value) {
  if (value === null || value === undefined || value === "") {
    return "--";
  }
  if (typeof value === "number") {
    return numberFormatter.format(value);
  }
  return value;
}

function formatDelta(delta) {
  if (delta === null || delta === undefined || Number.isNaN(delta)) {
    return "--";
  }
  const prefix = delta > 0 ? "+" : "";
  return `${prefix}${numberFormatter.format(delta)}`;
}

function applyDemoStatus(status) {
  state.demoStatus = status;
  defaults = normalizeDemoDefaults(status.defaults || {});
  resetForm();

  const bigMarket = status.big_market || {};
  elements.healthBadge.textContent = bigMarket.enabled
    ? `big-market: ${bigMarket.base_url}/api/${bigMarket.api_version} · 已连接`
    : "big-market: 已关闭，当前为本地兜底模式";
  elements.healthBadge.classList.toggle("muted", !bigMarket.enabled);
}

function readFormValues() {
  return {
    user_id: $("userId").value.trim(),
    scene: $("scene").value.trim(),
    channel: $("channel").value.trim(),
    source: $("source").value.trim(),
    activity_id: Number($("activityId").value),
    num_items: Number($("numItems").value),
    context: {
      recent_views: $("recentViews")
        .value
        .split(",")
        .map((item) => item.trim())
        .filter(Boolean),
      recent_purchases: $("recentPurchases")
        .value
        .split(",")
        .map((item) => item.trim())
        .filter(Boolean),
      age: 23,
      city: "Shanghai",
    },
  };
}

function resetForm() {
  Object.entries(defaults).forEach(([key, value]) => {
    $(key).value = value;
  });
  syncHero();
}

function syncHero() {
  elements.activeUser.textContent = $("userId").value.trim() || "--";
  elements.activeActivity.textContent = $("activityId").value.trim() || "--";
  elements.activeChannel.textContent = `${$("channel").value.trim() || "--"} / ${$("source").value.trim() || "--"}`;
}

function appendEvent(message) {
  const item = document.createElement("li");
  const now = new Date().toLocaleTimeString("zh-CN", { hour12: false });
  item.innerHTML = `<strong>${now}</strong><span>${escapeHtml(message)}</span>`;
  elements.eventFeed.prepend(item);
  while (elements.eventFeed.children.length > 10) {
    elements.eventFeed.removeChild(elements.eventFeed.lastChild);
  }
}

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

function setRecommendLoading(isLoading) {
  elements.recommendButton.disabled = isLoading;
  elements.recommendButton.textContent = isLoading ? "刷新中..." : "刷新推荐";
}

function setDrawLoading(isLoading) {
  state.isDrawing = isLoading;
  elements.drawConfirmButton.disabled = isLoading;
  elements.drawConfirmButton.textContent = isLoading ? "抽奖中..." : "确认兑换并抽奖";
}

function deriveAudienceProfile(recommendation, input) {
  const views = input?.context?.recent_views || [];
  const purchases = input?.context?.recent_purchases || [];
  const balance = recommendation?.business_context?.credit_balance ?? 0;
  const quota = recommendation?.business_context?.remaining_quota ?? 0;

  if (!recommendation?.products?.length || quota <= 0) {
    return {
      label: "观望人群",
      detail: "当前活动额度偏紧，页面会优先保留低门槛权益，避免无效打扰。",
    };
  }

  if (views.some((item) => /coupon|digital|points/i.test(item)) || purchases.some((item) => /mall|points/i.test(item))) {
    return {
      label: "活动敏感人群",
      detail: "最近浏览和购买都对积分玩法有反应，适合直接推进低门槛抽奖。",
    };
  }

  if (balance >= 100 && quota >= 3) {
    return {
      label: "高潜转化人群",
      detail: "账户资源充足，可以承接多次参与和更高价值权益。",
    };
  }

  return {
    label: "浏览转化人群",
    detail: "先用可兑换且库存稳定的权益建立第一次参与，再继续放大活动转化。",
  };
}

function getDecisionItems() {
  return state.growthDecision?.recommended_items || [];
}

function getDecisionContext() {
  return state.growthDecision?.explanation?.business_context || {};
}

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

function getDecisionCopies() {
  return state.growthDecision?.explanation?.marketing_copies || [];
}

function buildStoryCard(title, value, detail, tone = "") {
  return `
    <article class="story-card ${tone}">
      <span class="story-kicker">${escapeHtml(title)}</span>
      <strong>${escapeHtml(value)}</strong>
      <p>${escapeHtml(detail)}</p>
    </article>
  `;
}

function getSelectedProduct() {
  return getDecisionItems().find((item) => item.product_id === state.selectedProductId) || null;
}

function renderHeroMetrics() {
  syncHero();
  const incentive = state.growthDecision?.incentive_offer || {};
  const nextAction = state.growthDecision?.next_action || {};
  elements.heroBalanceValue.textContent = formatMetric(incentive.credit_balance);
  elements.heroQuotaValue.textContent = formatMetric(incentive.remaining_quota);
  elements.heroDecisionBadge.textContent = nextAction.label || "等待增长决策";
  elements.heroDecisionBadge.classList.toggle("muted", !nextAction.label);
}

function renderWallet() {
  const context = getDecisionContext();
  const summary = state.growthDecision?.summary || {};
  const beforeBalance = state.lastExecution?.beforeRecommendation?.business_context?.credit_balance;
  const afterBalance = state.lastExecution?.afterRecommendation?.business_context?.credit_balance;
  const delta = state.lastExecution ? (afterBalance ?? 0) - (beforeBalance ?? 0) : null;
  const segments = summary.user_segments?.length ? summary.user_segments.join(" / ") : "待识别";

  const cards = [
    ["积分余额", formatMetric(context.credit_balance), "实时活动账户余额"],
    ["剩余次数", formatMetric(state.growthDecision?.incentive_offer?.remaining_quota), "本次活动还能参与多少次"],
    ["活动 SKU", formatMetric(context.sku_count), "当前活动可兑换权益数"],
    ["用户分层", segments, state.lastExecution ? "结果已刷新，可继续观察人群变化" : `实验组 ${summary.experiment_group || "--"}`],
  ];

  elements.walletSummary.innerHTML = cards
    .map(
      ([label, value, detail]) => `
        <div class="wallet-card">
          <span>${escapeHtml(label)}</span>
          <strong>${escapeHtml(value)}</strong>
          <p>${escapeHtml(detail)}</p>
        </div>
      `,
    )
    .join("");
}

function renderStory() {
  if (!state.growthDecision) {
    elements.campaignStory.innerHTML = buildStoryCard(
      "增长决策",
      "等待推荐",
      "系统会根据活动、积分余额、可参与次数和最近行为生成下一步增长动作。",
    );
    return;
  }

  const recommendation = {
    products: getDecisionItems(),
    business_context: getDecisionContext(),
  };
  const input = state.lastInput || readFormValues();
  const audience = deriveAudienceProfile(recommendation, input);
  const context = getDecisionContext();
  const topProduct = getDecisionItems()[0];
  const summary = state.growthDecision.summary || {};
  const nextAction = state.growthDecision.next_action || {};
  const segments = summary.user_segments?.length ? summary.user_segments.join(" / ") : "待识别";

  elements.campaignStory.innerHTML = [
    buildStoryCard("人群判断", audience.label, `${audience.detail} 当前分层：${segments}。`, "tone-warm"),
    buildStoryCard(
      "下一步动作",
      nextAction.label || "查看推荐详情",
      `AI 会结合剩余激励次数 ${formatMetric(state.growthDecision.incentive_offer?.remaining_quota)} 和真实库存，决定是立即推进参与还是继续浏览。`,
      "tone-emerald",
    ),
    buildStoryCard(
      "主推权益",
      topProduct ? topProduct.name : "暂无权益",
      topProduct
        ? `当前首推 ${topProduct.sku ? `SKU-${topProduct.sku}` : topProduct.product_id}，实验组 ${summary.experiment_group || "--"}，点击后会直接拉起抽奖弹层。`
        : "推荐完成后，这里会显示当前最值得引导参与的一项权益。",
      "tone-gold",
    ),
  ].join("");
}

function renderProducts() {
  const products = getDecisionItems();
  const context = getDecisionContext();
  if (!products.length) {
    elements.resultState.textContent = "当前没有可展示的权益。";
    elements.productGrid.innerHTML = "";
    elements.requestMeta.textContent = "等待推荐";
    return;
  }

  const copies = new Map(getDecisionCopies().map((item) => [item.product_id, item.copy || item.title]));
  const summary = state.growthDecision?.summary || {};

  elements.resultState.textContent = "";
  elements.requestMeta.textContent = `活动 ${context.activity_id} · 返回 ${products.length} 个真实 SKU · request_id ${summary.request_id || "--"}`;
  elements.productGrid.innerHTML = products
    .map((product, index) => {
      const copy = copies.get(product.product_id) || "这项权益正在等你参与。";
      const quota = product.metadata?.quota_available ?? state.growthDecision?.incentive_offer?.remaining_quota;
      const affordable = product.metadata?.credit_affordable !== false;

      return `
        <article class="product-card ${index === 0 ? "featured" : ""}">
          <div class="product-cover product-cover-${(index % 3) + 1}">
            <span class="product-rank">${index === 0 ? "Top Pick" : `No.${index + 1}`}</span>
            <strong>${escapeHtml(product.name)}</strong>
            <small>${escapeHtml(product.category || "活动权益")}</small>
          </div>
          <div class="product-body">
            <div class="product-headline">
              <div>
                <h3 class="product-name">${escapeHtml(product.name)}</h3>
                <p class="product-description">${escapeHtml(product.description || "活动商品推荐")}</p>
              </div>
              <div class="product-price">${escapeHtml(formatMetric(product.price))}</div>
            </div>
            <p class="product-copy">${escapeHtml(copy)}</p>
            <div class="tag-row">
              ${(product.tags || []).map((tag) => `<span class="tag">${escapeHtml(tag)}</span>`).join("")}
              <span class="tag subtle">${affordable ? "积分充足" : "积分不足"}</span>
            </div>
            <div class="product-meta">
              <div class="meta-block">
                <span>SKU</span>
                <strong>${escapeHtml(product.sku ?? "--")}</strong>
              </div>
              <div class="meta-block">
                <span>剩余额度</span>
                <strong>${escapeHtml(formatMetric(quota))}</strong>
              </div>
              <div class="meta-block">
                <span>库存</span>
                <strong>${escapeHtml(formatMetric(product.stock))}</strong>
              </div>
              <div class="meta-block">
                <span>活动</span>
                <strong>${escapeHtml(product.activity_id ?? "--")}</strong>
              </div>
            </div>
            <button class="product-button" type="button" data-product-id="${escapeHtml(product.product_id)}">
              立即抽奖
            </button>
          </div>
        </article>
      `;
    })
    .join("");

  elements.productGrid.querySelectorAll(".product-button").forEach((button) => {
    button.addEventListener("click", () => openDrawModal(button.dataset.productId));
  });
}

function renderRecap() {
  const response = state.participation;
  if (!response) {
    elements.executionMeta.textContent = "等待用户从商品卡进入抽奖";
    elements.resultRecap.textContent = "点击任意推荐商品后，会先弹出抽奖层，再完成真实兑换和抽奖。";
    return;
  }

  const beforeBalance = state.lastExecution?.beforeRecommendation?.business_context?.credit_balance;
  const afterBalance = state.lastExecution?.afterRecommendation?.business_context?.credit_balance;
  const delta = state.lastExecution ? (afterBalance ?? 0) - (beforeBalance ?? 0) : null;

  elements.executionMeta.textContent = `request_id: ${response.request_id || "--"} · 已完成真实抽奖`;
  elements.resultRecap.innerHTML = `
    <div class="recap-grid">
      <div class="recap-card success">
        <span>奖品结果</span>
        <strong>${escapeHtml(response.award?.award_title || "暂无奖品")}</strong>
        <p>奖品 ID：${escapeHtml(response.award?.award_id ?? "--")} · 奖位：${escapeHtml(response.award?.award_index ?? "--")}</p>
      </div>
      <div class="recap-card">
        <span>执行链路</span>
        <strong>${response.exchange_success && response.draw_success ? "兑换 + 抽奖完成" : "部分完成"}</strong>
        <p>armory=${response.business_context?.armory_ready ? "true" : "false"}，exchange=${response.exchange_success}，draw=${response.draw_success}</p>
      </div>
      <div class="recap-card">
        <span>账户变化</span>
        <strong>${escapeHtml(formatDelta(delta))}</strong>
        <p>参与前 ${escapeHtml(formatMetric(beforeBalance))}，参与后 ${escapeHtml(formatMetric(afterBalance))}</p>
      </div>
    </div>
  `;
}

function buildDrawResultMarkup(participation) {
  const beforeBalance = state.lastExecution?.beforeRecommendation?.business_context?.credit_balance;
  const afterBalance = state.lastExecution?.afterRecommendation?.business_context?.credit_balance;
  const delta = state.lastExecution ? (afterBalance ?? 0) - (beforeBalance ?? 0) : null;

  return `
    <div class="draw-result-copy">
      <span class="story-kicker">抽奖完成</span>
      <strong>${escapeHtml(participation.award?.award_title || "本次未命中奖品")}</strong>
      <p>奖品 ID：${escapeHtml(participation.award?.award_id ?? "--")}，奖位索引：${escapeHtml(participation.award?.award_index ?? "--")}。</p>
      <p>账户变化：${escapeHtml(formatDelta(delta))}，会场数据已经自动刷新。</p>
    </div>
  `;
}

function renderDrawModal() {
  const product = getSelectedProduct();
  const context = getDecisionContext();
  const copyMap = new Map(getDecisionCopies().map((item) => [item.product_id, item.copy || item.title]));

  if (!state.modalOpen || !product) {
    elements.drawModal.classList.add("hidden");
    elements.drawModal.setAttribute("aria-hidden", "true");
    document.body.classList.remove("modal-open");
    return;
  }

  elements.drawModal.classList.remove("hidden");
  elements.drawModal.setAttribute("aria-hidden", "false");
  document.body.classList.add("modal-open");

  elements.drawProductName.textContent = product.name;
  elements.drawProductCopy.textContent = copyMap.get(product.product_id) || product.description || "点击确认后会进入真实活动抽奖。";
  elements.drawProductPrice.textContent = `${formatMetric(product.price)} 积分`;
  elements.drawBalanceValue.textContent = formatMetric(context.credit_balance);
  elements.drawQuotaValue.textContent = formatMetric(context.remaining_quota);
  elements.drawProductTags.innerHTML = (product.tags || [])
    .map((tag) => `<span class="tag">${escapeHtml(tag)}</span>`)
    .join("");
  elements.drawStage.classList.toggle("is-drawing", state.isDrawing);

  if (state.drawError) {
    elements.drawStageHint.textContent = state.drawError;
  } else if (state.modalExecution) {
    elements.drawStageHint.textContent = "本次真实抽奖已经完成，你可以关闭弹层继续体验。";
  } else {
    elements.drawStageHint.textContent = "确认后将调用真实参与接口，并把结果直接回流到会场。";
  }

  if (state.modalExecution) {
    elements.drawResultPanel.classList.remove("hidden");
    elements.drawResultPanel.innerHTML = buildDrawResultMarkup(state.modalExecution);
  } else {
    elements.drawResultPanel.classList.add("hidden");
    elements.drawResultPanel.innerHTML = "";
  }
}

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

function renderApiEvidence() {
  if (!elements.apiEvidence) {
    return;
  }
  if (!state.lastApiEvidence.length) {
    elements.apiEvidence.innerHTML = '<p class="empty-state">等待接口调用证据。</p>';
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

async function requestJson(url, options = {}) {
  const response = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || data.message || `请求失败：${response.status}`);
  }
  return data;
}

async function fetchMetrics() {
  const metrics = await requestJson("/api/v1/metrics");
  state.metrics = metrics;
  rememberApiEvidence("GET /api/v1/metrics", metrics);
  return metrics;
}

async function fetchGrowthEvaluation(payload) {
  const evaluation = await requestJson("/api/v1/growth/evaluate", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  state.evaluation = evaluation.evaluation || null;
  rememberApiEvidence("POST /api/v1/growth/evaluate", evaluation);
  return evaluation;
}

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

async function fetchDemoStatus() {
  try {
    const status = await requestJson("/api/v1/demo/status");
    applyDemoStatus(status);
    rememberApiEvidence("GET /api/v1/demo/status", status);
    appendEvent("活动会场已同步后端默认值。");
  } catch (error) {
    elements.healthBadge.textContent = `配置加载失败：${error.message}`;
    elements.healthBadge.classList.add("muted");
    appendEvent(`配置加载失败：${error.message}`);
  }
}

async function recordGrowthDecisionExposures(decision) {
  const items = decision?.recommended_items || [];
  const summary = decision?.summary || {};
  if (!items.length || !summary.user_id || !summary.request_id) {
    return;
  }

  const writes = items.map((item) =>
    requestJson("/api/v1/recommend/feedback", {
      method: "POST",
      body: JSON.stringify({
        user_id: summary.user_id,
        request_id: summary.request_id,
        product_id: item.product_id,
        activity_id: item.activity_id,
        sku: item.sku,
        event_type: "exposure",
        experiment_group: summary.experiment_group,
        metadata: {
          source: "growth_decision_demo",
          product_name: item.name,
          product_amount: item.price,
        },
      }),
    })
  );

  const results = await Promise.allSettled(writes);
  const failedCount = results.filter((result) => result.status === "rejected").length;
  if (failedCount > 0) {
    appendEvent(`曝光埋点有 ${failedCount} 条写入失败，不影响推荐展示。`);
  }
}

async function triggerRecommendation({ manual = true, resetExecution = true } = {}) {
  syncHero();
  setRecommendLoading(true);
  elements.resultState.textContent = "正在读取真实活动并生成增长决策...";

  try {
    const payload = readFormValues();
    state.lastInput = cloneData(payload);
    if (resetExecution) {
      state.participation = null;
      state.lastExecution = null;
      state.modalExecution = null;
    }

    const response = await requestJson("/api/v1/growth/decision", {
      method: "POST",
      body: JSON.stringify(payload),
    });

    state.growthDecision = response;
    rememberApiEvidence("POST /api/v1/growth/decision", response);
    renderAll();
    void recordGrowthDecisionExposures(response);
    void refreshEnterpriseInsights(payload);
    appendEvent(manual ? `增长决策已刷新，返回 ${getDecisionItems().length} 个真实权益。` : "增长决策已自动加载。");
  } catch (error) {
    elements.resultState.textContent = error.message;
    appendEvent(`推荐失败：${error.message}`);
  } finally {
    setRecommendLoading(false);
  }
}

async function handleRecommend(event) {
  if (event) {
    event.preventDefault();
  }
  await triggerRecommendation({ manual: true, resetExecution: true });
}

function openDrawModal(productId) {
  state.selectedProductId = productId;
  state.modalOpen = true;
  state.modalExecution = null;
  state.drawError = "";
  setDrawLoading(false);
  renderDrawModal();
  appendEvent(`已打开抽奖层，准备参与 ${getSelectedProduct()?.name || productId}。`);
}

function closeDrawModal() {
  state.modalOpen = false;
  state.drawError = "";
  setDrawLoading(false);
  renderDrawModal();
}

async function participateSelectedProduct() {
  const product = getSelectedProduct();
  if (!product || !state.growthDecision) {
    return;
  }

  const beforeRecommendation = {
    business_context: cloneData(getDecisionContext()),
  };
  state.drawError = "";
  state.modalExecution = null;
  setDrawLoading(true);
  renderDrawModal();

  try {
    const payload = {
      user_id: $("userId").value.trim(),
      activity_id: product.activity_id,
      sku: product.sku,
      product_id: product.product_id,
      request_id: state.growthDecision.summary?.request_id,
      experiment_group: state.growthDecision.summary?.experiment_group,
      auto_draw: true,
      metadata: {
        product_amount: product.price,
        product_name: product.name,
      },
    };

    const participation = await requestJson("/api/v1/activity/participate", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    rememberApiEvidence("POST /api/v1/activity/participate", participation);

    const refreshed = await requestJson("/api/v1/growth/decision", {
      method: "POST",
      body: JSON.stringify(readFormValues()),
    });
    rememberApiEvidence("POST /api/v1/growth/decision", refreshed);

    state.participation = participation;
    state.growthDecision = refreshed;
    state.lastExecution = {
      beforeRecommendation,
      afterRecommendation: {
        business_context: cloneData(refreshed.explanation?.business_context || {}),
      },
      participation: cloneData(participation),
    };
    state.modalExecution = participation;

    appendEvent(`抽奖完成，获得 ${participation.award?.award_title || "未知结果"}。`);
    appendEvent("会场权益和账户状态已按真实结果刷新。");
    renderAll();
    void recordGrowthDecisionExposures(refreshed);
    void refreshEnterpriseInsights(readFormValues());
  } catch (error) {
    state.drawError = error.message;
    appendEvent(`抽奖失败：${error.message}`);
    renderDrawModal();
  } finally {
    setDrawLoading(false);
    renderDrawModal();
  }
}

elements.form.addEventListener("submit", handleRecommend);
elements.recommendButton.addEventListener("click", handleRecommend);
elements.resetButton.addEventListener("click", () => {
  resetForm();
  void triggerRecommendation({ manual: true, resetExecution: true });
});
elements.drawCloseButton.addEventListener("click", closeDrawModal);
elements.drawConfirmButton.addEventListener("click", () => {
  void participateSelectedProduct();
});
elements.drawModal.addEventListener("click", (event) => {
  if (event.target instanceof HTMLElement && event.target.dataset.closeDraw === "true") {
    closeDrawModal();
  }
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && state.modalOpen) {
    closeDrawModal();
  }
});

["userId", "channel", "source", "activityId"].forEach((id) => {
  $(id).addEventListener("input", syncHero);
});

async function init() {
  resetForm();
  await fetchDemoStatus();
  renderAll();
  appendEvent("活动会场已就绪，正在自动拉取推荐。");
  await triggerRecommendation({ manual: false, resetExecution: true });
}

void init();
