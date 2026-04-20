# AI 电商增长平台面试演示讲稿

这份讲稿用于面试现场快速讲清楚项目。建议不要背全文，而是按“业务闭环 -> 架构边界 -> 测试评测 -> 工程治理”的顺序讲。

## 演示前检查清单

面试前先在仓库根目录执行：

```bash
scripts/start-demo.sh --check-only
```

如果全部端口已就绪，再执行：

```bash
scripts/start-demo.sh --no-open
```

确认下面这些点：

- `AI Commerce Growth Command Center` 页面能打开。
- Java big-market 端口 `8099` 已就绪。
- Python FastAPI 端口 `8000` 已就绪。
- `/api/v1/growth/evaluate` 返回 `passed=true`。
- `/api/v1/metrics` 能返回漏斗结构。

## 1 分钟项目介绍

可以这样开场：

> 这个项目是一个 AI 电商增长平台，不是单纯推荐系统，也不是单纯抽奖系统。Python AI 决策层负责用户画像、商品推荐、营销文案、Agent 评测和指标回流；Java big-market 负责活动、积分、额度、库存和抽奖执行。整体闭环是：用户进入活动页，系统读取 Java 业务快照，AI 输出增长决策，用户兑换并抽奖，曝光、点击、转化再回流到指标和评测系统。

强调三句话：

- 业务上，它解决的是“推荐什么、配什么激励、能不能参与、效果如何回流”。
- 架构上，AI 决策和强业务执行分层，Python 不绕过 Java 领域规则。
- 工程上，有闭环测试、Agent 评测、熔断降级、企业级前端和一键演示脚本。

## 3 分钟架构讲解

建议按四层讲：

### 1. 前端演示层

页面是 `AI Commerce Growth Command Center`，不是普通活动页。

它展示：

- KPI：曝光、点击、转化、CTR、CVR。
- 增长决策上下文：积分余额、剩余额度、活动 SKU、实验组。
- AI 推荐权益：推荐商品、文案、活动 ID、SKU、库存。
- Agent 决策链路：UserProfileAgent、ProductRecAgent、InventoryAgent、MarketingCopyAgent、GrowthDecision。
- Agent 评测矩阵：规则检查是否通过。
- 系统韧性：big-market 连接状态、熔断状态、失败次数。
- 接口证据：保留 request_id、实验组、活动 ID、抽奖结果。

### 2. Python AI 决策层

Python AI 决策层负责：

- 读取用户行为上下文。
- 调用 Java 聚合快照接口。
- 编排用户画像、推荐、库存、文案 Agent。
- 生成 `growth_decision`，包含推荐商品、激励、下一步动作和解释信息。
- 记录曝光、点击、转化。
- 提供 `/api/v1/growth/evaluate` 做 Agent 评测。

这里的重点是：Agent 输出不能只靠主观判断，所以我加了确定性规则评测。

### 3. Java big-market 执行层

Java big-market 负责强业务约束：

- 活动查询。
- 积分账户。
- 用户额度。
- SKU 和库存。
- 活动装配。
- 兑换和抽奖。

Python 只消费 Java 返回的业务快照，不直接改 Java 的领域状态。

### 4. 测试与工程治理

项目不是只靠页面演示，测试覆盖了：

- 增长决策合同。
- Java 聚合快照解析。
- 曝光、点击、转化归因。
- Agent 规则评测。
- API 级闭环。
- LangGraph 兼容性回归。
- 企业前端静态契约。
- 演示启动脚本契约。

## 5 分钟现场演示路径

### 第一步：打开页面

打开：

```text
http://127.0.0.1:8000/demo
```

先指顶部：

> 这里是企业增长指挥舱，不是普通商品页。顶部 KPI 展示当前实验组下的曝光、点击、转化、CTR 和 CVR。

### 第二步：刷新推荐

点击“刷新推荐”。

讲：

> 这一步会调用 `/api/v1/growth/decision`，Python 会读取 Java big-market 的活动快照，拿到活动 ID、SKU、积分余额、剩余额度，再生成增长决策。

### 第三步：解释 Agent 链路

指向“Agent 决策链路”：

> UserProfileAgent 判断用户分层，ProductRecAgent 生成候选权益，InventoryAgent 检查库存和额度，MarketingCopyAgent 生成文案，最后 GrowthDecision 输出下一步动作，比如立即兑换并抽奖。

### 第四步：解释 Agent 评测

指向“Agent 评测矩阵”：

> 我没有只说用了 Agent，而是做了规则评测。评测会检查是否有推荐商品、商品是否可归因、库存是否可用、积分是否可承受、如果下一步是兑换抽奖，激励是否 ready，以及是否携带实验组。

### 第五步：执行真实抽奖

点击任意商品的“立即抽奖”。

讲：

> 这里不是前端 mock。点击后会调用 `/api/v1/activity/participate`，Python 记录点击和转化，再让 Java big-market 执行真实兑换和抽奖，返回奖品结果。

### 第六步：看指标回流

抽奖完成后看 KPI 和 metrics。

讲：

> 这一步证明闭环不是停在推荐展示，而是能把曝光、点击、转化回流到 metrics，后续可以接 AB 实验或策略优化。

## 高频追问回答

### 为什么用 Python + Java 两套服务？

回答：

> Java 更适合承载活动、积分、库存、额度、抽奖这些强一致业务规则；Python 更适合做 AI 编排、推荐、文案和评测。两个服务通过业务快照解耦，Python 不直接越过 Java 改业务状态。

### 为什么不是纯推荐系统？

回答：

> 纯推荐系统只能回答“推什么”，但电商增长还要回答“用户能不能参与、配什么激励、执行后有没有转化”。所以我把推荐升级成增长决策，闭环包括推荐、激励、参与、转化和评测。

### Agent 评测怎么做？

回答：

> 我先做确定性规则评测，保证 Agent 输出不违反业务底线，例如商品必须可归因、有库存、积分可承受、兑换动作必须有可用激励和剩余额度。线上效果再看 CTR、CVR 和 conversion_per_exposure。

### 高并发怎么办？

回答：

> 读侧增长决策可以缓存 Java 聚合快照，并且 Python 对下游 Java 调用加了 timeout 和 circuit breaker。写侧兑换抽奖仍交给 Java，避免为了可用性牺牲业务一致性。曝光、点击、转化还有 dedupe key，防止重复埋点污染指标。

### 下游 Java 挂了怎么办？

回答：

> Python 的 BigMarketService 有轻量熔断。连续失败后短路下游调用，冷却后恢复探测。Demo 状态接口会暴露 circuit_open、failure_count 和 reset_after_seconds，前端也会展示系统韧性状态。

### 幂等怎么考虑？

回答：

> 推荐曝光、点击、转化通过 request_id、product_id、event_type 等字段生成去重键，避免刷新页面或重复点击导致漏斗指标重复累计。兑换抽奖这种强业务写操作仍由 Java 侧业务规则兜底。

### 为什么暂时不用 React？

回答：

> 当前目标是秋招项目闭环和稳定演示，所以一期保留 FastAPI 静态页面，减少构建链路和部署风险。页面已经通过静态契约测试覆盖企业级结构。后续如果要强化前端工程，可以单独升级 React + TypeScript + shadcn/ui + Recharts。

### 为什么不用 MQ 做闭环？

回答：

> 当前阶段是面试项目的最小可信闭环，接口同步调用更容易演示和测试。真正线上可以把曝光、点击、转化写入 MQ 做异步消费，但这会增加本地演示复杂度，所以我先把同步闭环和去重做好。

### 项目最大的亮点是什么？

回答：

> 亮点不是用了某个 AI API，而是把 AI 放进真实业务闭环：Java 保证业务约束，Python 做 AI 决策和评测，前端展示企业级增长指挥舱，测试覆盖从决策到执行再到指标回流。

## 结尾总结

最后可以这样收尾：

> 这个项目的迭代路线是从两个分散 demo 出发，逐步抽象增长决策合同、Java 业务快照、反馈归因、Agent 评测、熔断降级、真实联调、企业级前端和一键演示脚本。它不是一次性堆功能，而是围绕电商增长闭环不断发现问题、换方案、复测和沉淀工程能力。
