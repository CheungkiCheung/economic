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
  recommendation: null,
  participation: null,
  lastExecution: null,
  lastInput: null,
  demoStatus: null,
};

const elements = {
  form: document.getElementById("recommendForm"),
  resetButton: document.getElementById("resetButton"),
  recommendButton: document.getElementById("recommendButton"),
  resultState: document.getElementById("resultState"),
  productGrid: document.getElementById("productGrid"),
  requestMeta: document.getElementById("requestMeta"),
  executionMeta: document.getElementById("executionMeta"),
  participationState: document.getElementById("participationState"),
  awardSpotlight: document.getElementById("awardSpotlight"),
  recommendJson: document.getElementById("recommendJson"),
  participateJson: document.getElementById("participateJson"),
  eventFeed: document.getElementById("eventFeed"),
  summaryCards: document.getElementById("summaryCards"),
  healthBadge: document.getElementById("healthBadge"),
  activeUser: document.getElementById("activeUser"),
  activeActivity: document.getElementById("activeActivity"),
  activeChannel: document.getElementById("activeChannel"),
  showcaseStrip: document.getElementById("showcaseStrip"),
  flowTrack: document.getElementById("flowTrack"),
  aiBoard: document.getElementById("aiBoard"),
  dddBoard: document.getElementById("dddBoard"),
  effectBoard: document.getElementById("effectBoard"),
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
  item.innerHTML = `<strong>${now}</strong> · ${escapeHtml(message)}`;
  elements.eventFeed.prepend(item);
  while (elements.eventFeed.children.length > 8) {
    elements.eventFeed.removeChild(elements.eventFeed.lastChild);
  }
}

function setLoading(isLoading, text = "生成推荐") {
  elements.recommendButton.disabled = isLoading;
  elements.recommendButton.textContent = isLoading ? text : "生成推荐";
}

function deriveAudienceProfile(recommendation, input) {
  const views = input?.context?.recent_views || [];
  const purchases = input?.context?.recent_purchases || [];
  const prices = (recommendation?.products || []).map((item) => item.price);
  const minPrice = prices.length ? Math.min(...prices) : 0;
  const maxPrice = prices.length ? Math.max(...prices) : 0;
  const balance = recommendation?.business_context?.credit_balance ?? 0;
  const quota = recommendation?.business_context?.remaining_quota ?? 0;

  if (!recommendation?.products?.length || quota <= 0) {
    return {
      label: "无效触达人群",
      detail: "当前用户暂无可执行活动额度，系统会避免强推高成本活动。",
    };
  }

  if (balance < minPrice) {
    return {
      label: "受约束高意向人群",
      detail: "用户对活动有兴趣，但积分不足，适合先做积分召回或低门槛导流。",
    };
  }

  if (views.some((item) => /coupon|points|digital/i.test(item)) || purchases.some((item) => /points|mall/i.test(item))) {
    return {
      label: "可说服人群",
      detail: "最近行为对积分与活动敏感，适合优先推低门槛 SKU 和直接参与文案。",
    };
  }

  if (balance >= maxPrice * 2 && quota >= 3) {
    return {
      label: "高潜转化人群",
      detail: "账户资源充足，可承接更高价值权益和连续活动参与。",
    };
  }

  return {
    label: "活动浏览人群",
    detail: "先用低门槛活动验证点击和参与，再逐步抬高转化目标。",
  };
}

function buildInsightItem(title, value, detail, tone = "") {
  return `
    <div class="insight-item ${tone}">
      <span class="insight-kicker">${escapeHtml(title)}</span>
      <strong>${escapeHtml(value)}</strong>
      <p>${escapeHtml(detail)}</p>
    </div>
  `;
}

function renderSummary(response) {
  const context = response?.business_context || {};
  const cards = [
    ["积分余额", formatMetric(context.credit_balance)],
    ["剩余额度", formatMetric(context.remaining_quota)],
    ["SKU 数量", formatMetric(context.sku_count)],
    ["实验组", response?.experiment_group ?? "--"],
  ];

  elements.summaryCards.innerHTML = cards
    .map(
      ([label, value]) => `
        <div class="summary-card">
          <span>${escapeHtml(label)}</span>
          <strong>${escapeHtml(value)}</strong>
        </div>
      `,
    )
    .join("");
}

function renderShowcase() {
  const recommendation = state.recommendation;
  const participation = state.participation;
  const effect = state.lastExecution;
  const context = recommendation?.business_context || {};
  const balance = context.credit_balance;
  const afterBalance = effect?.afterRecommendation?.business_context?.credit_balance;
  const beforeBalance = effect?.beforeRecommendation?.business_context?.credit_balance;

  const cards = [
    {
      kicker: "在线状态",
      value: recommendation ? "联调完成" : "等待推荐",
      detail: recommendation
        ? `AI 与 DDD 均在线，当前使用 request_id ${recommendation.request_id.slice(0, 8)}...`
        : "AI 服务与 DDD 服务已联通，准备读取真实活动数据。",
    },
    {
      kicker: "读侧推荐",
      value: recommendation ? `${context.sku_count || 0} 个真实 SKU` : "待读取",
      detail: recommendation
        ? `活动 ${context.activity_id} 已读取，积分余额 ${formatMetric(balance)}，剩余额度 ${formatMetric(context.remaining_quota)}。`
        : "会读取当前活动、SKU、用户积分和参与额度。",
    },
    {
      kicker: "写侧执行",
      value: participation ? "已执行" : "待参与",
      detail: participation
        ? `armory=${participation.business_context?.armory_ready ? "true" : "false"}，exchange=${participation.exchange_success}，draw=${participation.draw_success}。`
        : "点击商品后会真实执行积分兑换、活动预热和抽奖。",
    },
    {
      kicker: "结果回流",
      value: effect ? formatDelta((afterBalance ?? 0) - (beforeBalance ?? 0)) : "待刷新",
      detail: effect
        ? `参与后余额从 ${formatMetric(beforeBalance)} 变为 ${formatMetric(afterBalance)}，页面已刷新展示最新上下文。`
        : "执行后会刷新推荐视图，展示余额和奖品变化。",
    },
  ];

  elements.showcaseStrip.innerHTML = cards
    .map(
      (card) => `
        <article class="showcase-card">
          <span class="showcase-kicker">${escapeHtml(card.kicker)}</span>
          <strong>${escapeHtml(card.value)}</strong>
          <p>${escapeHtml(card.detail)}</p>
        </article>
      `,
    )
    .join("");
}

function renderFlow() {
  const hasRecommendation = Boolean(state.recommendation);
  const hasParticipation = Boolean(state.participation);
  const activeCount = hasParticipation ? 5 : hasRecommendation ? 3 : 1;

  const steps = [
    ["01", "读取活动与 SKU", "从 big-market 获取活动、SKU、积分与额度。"],
    ["02", "AI 画像与精排", "按偏好、约束和库存生成推荐候选。"],
    ["03", "生成营销文案", "给当前用户输出个性化活动表达。"],
    ["04", "兑换并抽奖", "由 DDD 执行积分、库存、抽奖与订单。"],
    ["05", "结果回流刷新", "刷新推荐上下文，形成闭环效果。"],
  ];

  elements.flowTrack.innerHTML = steps
    .map(
      ([index, title, detail], stepIndex) => `
        <div class="flow-step ${stepIndex < activeCount ? "active" : ""}">
          <span class="flow-index">${index}</span>
          <strong>${escapeHtml(title)}</strong>
          <p>${escapeHtml(detail)}</p>
        </div>
      `,
    )
    .join("");
}

function renderBoards() {
  const recommendation = state.recommendation;
  const participation = state.participation;
  const effect = state.lastExecution;
  const input = state.lastInput || readFormValues();

  if (!recommendation) {
    elements.aiBoard.innerHTML = buildInsightItem("用户画像", "等待推荐", "生成推荐后，这里会解释 AI 如何理解用户和排序商品。");
    elements.dddBoard.innerHTML = buildInsightItem("交易执行", "等待参与", "点击商品后，这里会展示 armory、兑换和抽奖的执行状态。");
    elements.effectBoard.innerHTML = buildInsightItem("结果回流", "等待闭环", "执行后这里会显示积分变化、中奖结果和闭环状态。");
    return;
  }

  const prices = recommendation.products.map((item) => item.price);
  const minPrice = prices.length ? Math.min(...prices) : 0;
  const maxPrice = prices.length ? Math.max(...prices) : 0;
  const audience = deriveAudienceProfile(recommendation, input);
  const context = recommendation.business_context || {};
  const copyCount = recommendation.marketing_copies?.length || 0;
  const beforeBalance = effect?.beforeRecommendation?.business_context?.credit_balance;
  const afterBalance = effect?.afterRecommendation?.business_context?.credit_balance;
  const balanceDelta = effect ? (afterBalance ?? 0) - (beforeBalance ?? 0) : null;

  elements.aiBoard.innerHTML = [
    buildInsightItem("人群判断", audience.label, audience.detail, "tone-warm"),
    buildInsightItem(
      "重排策略",
      `可兑换 > 可参与 > 库存健康`,
      `当前价格带 ${formatMetric(minPrice)} - ${formatMetric(maxPrice)}，优先推荐低门槛且库存稳定的 SKU。`,
      "tone-emerald",
    ),
    buildInsightItem(
      "文案策略",
      `${copyCount} 条个性化文案`,
      `当前实验组 ${recommendation.experiment_group}，文案会围绕“立刻参与、低门槛、真实活动”来表达。`,
    ),
    buildInsightItem(
      "画像依据",
      `${(input.context?.recent_views || []).length} 个浏览信号`,
      `最近浏览：${(input.context?.recent_views || []).join(" / ") || "无"}；最近购买：${(input.context?.recent_purchases || []).join(" / ") || "无"}。`,
    ),
  ].join("");

  elements.dddBoard.innerHTML = [
    buildInsightItem(
      "活动读取",
      `活动 ${context.activity_id}`,
      `渠道 ${context.channel}，来源 ${context.source}，当前活动下共有 ${formatMetric(context.sku_count)} 个 SKU。`,
      "tone-emerald",
    ),
    buildInsightItem(
      "账户约束",
      `积分 ${formatMetric(context.credit_balance)} / 额度 ${formatMetric(context.remaining_quota)}`,
      "AI 在推荐时已经读取这些约束，因此不会把明显不可执行的动作排到最前面。",
    ),
    buildInsightItem(
      "写侧执行",
      participation ? "已触发 DDD 执行" : "等待用户动作",
      participation
        ? `armory=${participation.business_context?.armory_ready ? "true" : "false"}，exchange=${participation.exchange_success}，draw=${participation.draw_success}。`
        : "点击“兑换并抽奖”后，会进入积分扣减、抽奖和订单落库的确定性链路。",
      participation ? "tone-warm" : "",
    ),
    buildInsightItem(
      "奖品结果",
      participation?.award?.award_title || "暂无奖品",
      participation
        ? `奖品 ID ${participation.award?.award_id ?? "--"}，奖位索引 ${participation.award?.award_index ?? "--"}。`
        : "完成一次真实参与后，这里会直接显示中奖内容。",
    ),
  ].join("");

  elements.effectBoard.innerHTML = [
    buildInsightItem(
      "余额变化",
      effect ? formatDelta(balanceDelta) : "待执行",
      effect
        ? `参与前 ${formatMetric(beforeBalance)}，参与后 ${formatMetric(afterBalance)}，已经形成真实结果回流。`
        : "完成一次参与后，这里会展示积分或奖励带来的余额变化。",
      effect && balanceDelta >= 0 ? "tone-gold" : "",
    ),
    buildInsightItem(
      "闭环状态",
      participation ? "推荐 -> 执行 -> 刷新 已完成" : "推荐已完成",
      participation
        ? "页面已经自动刷新推荐结果，最新业务上下文和推荐排序会直接反映执行后的真实状态。"
        : "当前已完成读侧推荐，下一步点击商品即可进入写侧执行。",
    ),
    buildInsightItem(
      "奖品沉淀",
      participation?.award?.award_title || "待抽奖",
      participation
        ? "这部分结果已经落到 DDD 的中奖记录表，可以继续向特征库回流做下一轮推荐。"
        : "完成参与后，这里会显示真实奖品和业务价值说明。",
      participation ? "tone-warm" : "",
    ),
    buildInsightItem(
      "面试话术",
      "AI 决策 + DDD 交易",
      "你可以直接讲：AI 负责读侧画像、精排和文案，DDD 负责强一致执行与结果落库。",
    ),
  ].join("");
}

function renderProducts(response) {
  const copies = new Map((response.marketing_copies || []).map((item) => [item.product_id, item.copy]));

  if (!response.products?.length) {
    elements.resultState.textContent = "当前没有返回可参与的商品。";
    elements.productGrid.innerHTML = "";
    return;
  }

  elements.resultState.textContent = "";
  elements.productGrid.innerHTML = response.products
    .map((product) => {
      const stock = product.metadata?.total_stock ?? product.stock ?? "--";
      const quota = product.metadata?.quota_available ?? "--";
      const copy = copies.get(product.product_id) || "暂无文案";
      return `
        <article class="product-card">
          <div class="product-top">
            <div>
              <h3 class="product-name">${escapeHtml(product.name)}</h3>
              <p class="product-description">${escapeHtml(product.description || "活动商品推荐")}</p>
            </div>
            <div class="product-price">${escapeHtml(formatMetric(product.price))}</div>
          </div>
          <div class="tag-row">
            ${(product.tags || []).map((tag) => `<span class="tag">${escapeHtml(tag)}</span>`).join("")}
          </div>
          <p class="product-copy">${escapeHtml(copy)}</p>
          <div class="product-meta">
            <div class="meta-block">
              <span>SKU</span>
              <strong>${escapeHtml(product.sku ?? "--")}</strong>
            </div>
            <div class="meta-block">
              <span>活动 ID</span>
              <strong>${escapeHtml(product.activity_id ?? "--")}</strong>
            </div>
            <div class="meta-block">
              <span>库存</span>
              <strong>${escapeHtml(formatMetric(product.stock))} / ${escapeHtml(formatMetric(stock))}</strong>
            </div>
            <div class="meta-block">
              <span>额度</span>
              <strong>${escapeHtml(formatMetric(quota))}</strong>
            </div>
          </div>
          <button
            class="product-button"
            type="button"
            data-product-id="${escapeHtml(product.product_id)}"
            data-sku="${escapeHtml(product.sku ?? "")}"
            data-activity-id="${escapeHtml(product.activity_id ?? "")}"
          >
            兑换并抽奖
          </button>
        </article>
      `;
    })
    .join("");

  elements.productGrid.querySelectorAll(".product-button").forEach((button) => {
    button.addEventListener("click", () => participate(button.dataset.productId));
  });
}

function renderExecutionPanel() {
  const response = state.participation;
  if (!response) {
    elements.executionMeta.textContent = "等待参与活动";
    elements.participationState.textContent = "点击任意推荐卡片上的按钮后，这里会显示兑换结果、抽奖结果和奖品信息。";
    elements.awardSpotlight.classList.add("hidden");
    return;
  }

  elements.executionMeta.textContent = `request_id: ${response.request_id || "--"} · 执行成功`;
  elements.participationState.innerHTML = `
    <span class="status-inline">兑换和抽奖已执行</span>
    <p>sku=${escapeHtml(response.sku)}，armory_ready=${response.business_context?.armory_ready ? "true" : "false"}，exchange_success=${escapeHtml(response.exchange_success)}，draw_success=${escapeHtml(response.draw_success)}</p>
  `;

  if (response.award) {
    elements.awardSpotlight.classList.remove("hidden");
    elements.awardSpotlight.innerHTML = `
      <h3>中奖结果</h3>
      <div class="award-grid">
        <div>
          <span>奖品名称</span>
          <strong>${escapeHtml(response.award.award_title || "未命名奖品")}</strong>
        </div>
        <div>
          <span>奖品 ID</span>
          <strong>${escapeHtml(response.award.award_id ?? "--")}</strong>
        </div>
        <div>
          <span>奖位索引</span>
          <strong>${escapeHtml(response.award.award_index ?? "--")}</strong>
        </div>
      </div>
    `;
  } else {
    elements.awardSpotlight.classList.add("hidden");
  }
}

function renderRawPayloads() {
  elements.recommendJson.textContent = state.recommendation ? JSON.stringify(state.recommendation, null, 2) : "暂无数据";
  elements.participateJson.textContent = state.participation ? JSON.stringify(state.participation, null, 2) : "暂无数据";
}

function renderAll() {
  renderShowcase();
  renderFlow();
  renderBoards();
  renderSummary(state.recommendation);

  if (state.recommendation) {
    elements.requestMeta.textContent = `request_id: ${state.recommendation.request_id} · latency: ${state.recommendation.total_latency_ms.toFixed(1)}ms`;
    renderProducts(state.recommendation);
  } else {
    elements.requestMeta.textContent = "先生成一次推荐";
    elements.resultState.textContent = "页面会展示推荐商品、个性化文案，以及每个商品对应的“兑换并抽奖”按钮。";
    elements.productGrid.innerHTML = "";
  }

  renderExecutionPanel();
  renderRawPayloads();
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

async function handleRecommend(event) {
  event.preventDefault();
  syncHero();
  setLoading(true, "推荐中...");
  elements.resultState.textContent = "正在读取 big-market 活动数据并生成推荐...";

  try {
    const payload = readFormValues();
    state.lastInput = cloneData(payload);
    state.participation = null;
    state.lastExecution = null;

    const response = await requestJson("/api/v1/recommend", {
      method: "POST",
      body: JSON.stringify(payload),
    });

    state.recommendation = response;
    renderAll();
    appendEvent(`AI 推荐完成，返回 ${response.products.length} 个活动 SKU。`);
  } catch (error) {
    elements.resultState.textContent = error.message;
    appendEvent(`推荐失败：${error.message}`);
  } finally {
    setLoading(false);
  }
}

async function participate(productId) {
  if (!state.recommendation) {
    return;
  }

  const product = state.recommendation.products.find((item) => item.product_id === productId);
  if (!product) {
    return;
  }

  const beforeRecommendation = cloneData(state.recommendation);
  elements.participationState.textContent = `正在为 ${product.name} 执行兑换和抽奖...`;
  elements.awardSpotlight.classList.add("hidden");

  try {
    const payload = {
      user_id: $("userId").value.trim(),
      activity_id: product.activity_id,
      sku: product.sku,
      product_id: product.product_id,
      request_id: state.recommendation.request_id,
      experiment_group: state.recommendation.experiment_group,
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

    const refreshed = await requestJson("/api/v1/recommend", {
      method: "POST",
      body: JSON.stringify(readFormValues()),
    });

    state.participation = participation;
    state.recommendation = refreshed;
    state.lastExecution = {
      beforeRecommendation,
      afterRecommendation: cloneData(refreshed),
      participation: cloneData(participation),
    };

    renderAll();
    appendEvent(`写侧执行完成，用户 ${participation.user_id} 参与活动 ${participation.activity_id} 并得到奖品 ${participation.award?.award_title || "未知"}`);
    appendEvent("推荐视图已刷新，可以直接看到扣减或奖励后的积分余额。");
  } catch (error) {
    elements.participationState.textContent = error.message;
    appendEvent(`执行失败：${error.message}`);
  }
}

elements.form.addEventListener("submit", handleRecommend);
elements.resetButton.addEventListener("click", resetForm);
["userId", "channel", "source", "activityId"].forEach((id) => {
  $(id).addEventListener("input", syncHero);
});

resetForm();
fetchDemoStatus().finally(() => {
  renderAll();
  appendEvent("演示页已就绪，可以直接点击“生成推荐”。");
});
