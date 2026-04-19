# AI 电商增长平台

这份文档用于统一项目主叙事，避免把它讲成“推荐 demo + 抽奖 demo”的拼盘。

## 项目定位

这是一个面向电商增长场景的 AI 多 Agent 决策平台。

- Python 负责 AI 决策层
- Java `big-market` 负责活动与交易执行层
- 页面和接口共同展示 `推荐 -> 激励 -> 参与 -> 回流` 的业务闭环

适合秋招时重点讲三件事：

1. 为什么需要 AI 决策层
2. 为什么业务执行层必须保持强约束和可解释
3. 为什么这个项目能形成完整闭环而不是单点推荐 demo

## 系统架构

```mermaid
flowchart LR
    U["用户请求 /demo 或 /api/v1/growth/decision"] --> P["Python AI 决策层"]
    P --> FS["用户画像 / 特征 / 实验分组"]
    P --> BM["Java big-market 聚合读接口"]
    BM --> DDD["活动 / 积分 / 库存 / SKU / 抽奖域"]
    FS --> GD["Growth Decision"]
    BM --> GD["Growth Decision"]
    GD --> UI["Demo 页面展示推荐、激励、下一步动作"]
    UI --> W["/api/v1/activity/participate"]
    W --> DDD
    DDD --> FB["抽奖结果 / 账户变化 / 曝光反馈"]
    FB --> P
```

### 分层职责

- Python
  - 读取用户输入、历史行为、实验分组
  - 组装 `growth_decision`
  - 对外暴露统一读接口 `/api/v1/growth/decision`
  - 在写侧执行后刷新推荐上下文
- Java `big-market`
  - 提供活动上架、账户额度、积分余额、SKU、抽奖执行
  - 提供聚合读接口 `query_growth_scene`
  - 保持 DDD 风格的业务约束与执行一致性

## 一次完整请求的时序

### 读链路

1. 前端调用 `/api/v1/growth/decision`
2. Python `Supervisor` 读取用户画像、候选商品、文案和业务上下文
3. `BigMarketService` 优先访问 Java `query_growth_scene`
4. 若聚合接口不可用，则回退到旧的多接口读取链路
5. Python 返回统一 `growth_decision`
6. 页面展示：
   - 推荐权益
   - 激励余额与剩余次数
   - 下一步动作
   - 用户分层与实验组

### 写链路

1. 用户在页面点击“确认兑换并抽奖”
2. 前端调用 `/api/v1/activity/participate`
3. Python 转发调用 Java 执行：
   - 额度装配
   - 积分兑换
   - 抽奖
4. 执行完成后，前端再次调用 `/api/v1/growth/decision`
5. 页面展示最新余额、奖品结果和刷新后的推荐上下文

### 反馈归因链路

1. `/api/v1/growth/decision` 保持无副作用，只负责返回本次增长决策，方便缓存、重试和测试。
2. Demo 页面拿到推荐结果后，异步调用 `/api/v1/recommend/feedback` 上报 `exposure`，埋点失败不阻塞页面渲染。
3. 用户点击参与时，`/api/v1/activity/participate` 会记录 `click`，兑换或抽奖成功后记录 `conversion`。
4. `RecommendationTracker` 统一写入 `FeatureStore`、`MetricsCollector` 和 `ABTestEngine`，并通过 dedupe key 避免重复曝光或重复点击污染指标。
5. `/api/v1/metrics` 可以看到按实验组聚合的 `exposures / clicks / conversions / ctr / cvr`，用于面试时解释推荐效果评估。

### Agent 决策评测链路

1. `/api/v1/growth/evaluate` 会复用同一次推荐编排，返回 `decision + evaluation`，但不自动记录曝光，避免评测请求污染线上指标。
2. `services.growth_evaluation.evaluate_growth_decision` 使用确定性规则评测增长决策，不依赖外部 LLM、数据库或 Java 服务。
3. 评测重点不是“模型主观打分”，而是检查 AI 决策有没有违反业务约束：
   - 推荐结果是否为空
   - 推荐商品是否具备 `product_id`，能否做曝光、点击、转化归因
   - 推荐商品是否还有库存
   - 积分余额不可承受的商品是否被标记为风险
   - `exchange_and_draw` 是否真的满足激励可用和剩余额度
   - 是否带有 `experiment_group`，便于线上 AB 评估
4. 这条链路适合秋招时回答“Agent 怎么评测”：离线用规则 eval 保证结构和业务约束，在线用 `exposures / clicks / conversions / ctr / cvr` 判断真实效果。
5. `services.growth_strategy_evaluation.compare_growth_strategies` 用同一批样例对比 `fixed_rule` 和 `growth_decision`，输出 `score_lift`、动作命中情况和问题列表，用来解释“为什么换方案”。

### 下游韧性与低资源保护

1. `BigMarketService` 对 Java `big-market` 调用增加轻量 circuit breaker：连续失败达到阈值后短路，冷却时间结束后再恢复探测。
2. 熔断保护主要面向两类面试追问：
   - Java 服务不可用或超时时，Python 决策层不能无限放大下游压力。
   - 本地低资源演示时，即使 Java/Nacos/Redis/MySQL 没完整启动，Python 核心推荐与评测链路也应可降级运行。
3. `/api/v1/demo/status` 暴露 `circuit_open / failure_count / reset_after_seconds`，便于演示当前下游健康状态。
4. 读链路上，`load_snapshot` 在下游失败或熔断时返回空业务上下文，让推荐系统回退到基础候选与用户画像；写链路仍以 Java 业务执行结果为准，不在 Python 侧绕过兑换、库存或抽奖约束。

### 闭环验证与迭代证据

1. `python/tests/test_growth_closed_loop.py` 以 API 方式验证 `decision -> exposure -> participate -> metrics -> evaluate` 全链路。
2. `docs/growth-iteration-timeline.md` 记录每一轮的“问题、换方案、复测、提升”，用于面试时按时间线讲项目演进。
3. `python/tests/test_interview_iteration_timeline.py` 对时间线文档做结构校验，确保面试材料覆盖初始问题、方案调整、测试证据、指标变化和最终讲法。

## 本地运行

### 1. 启动 Java `big-market`

```bash
cd /Users/zhangqixiang/0_1WORK/AIITEM/economic/big-market
export JAVA_HOME=$(/usr/libexec/java_home -v 21)
mvn -Dmaven.repo.local=/tmp/big-market-m2 -pl big-market-app spring-boot:run
```

### 2. 启动 Python 服务

```bash
cd /Users/zhangqixiang/0_1WORK/AIITEM/economic/python
ECOM_BIG_MARKET_ENABLED=true \
ECOM_BIG_MARKET_BASE_URL=http://127.0.0.1:8091 \
PYTHONPATH=. /tmp/economic-venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

### 3. 打开演示页

```bash
open http://127.0.0.1:8000/demo
```

## 核心接口

### 统一读接口

```bash
curl -X POST http://127.0.0.1:8000/api/v1/growth/decision \
  -H 'Content-Type: application/json' \
  -d '{
    "user_id": "xiaofuge",
    "scene": "activity_page",
    "num_items": 3,
    "channel": "c01",
    "source": "s01",
    "context": {
      "recent_views": ["digital_accessories", "coupon"],
      "recent_purchases": ["points_mall"]
    }
  }'
```

### Agent 决策评测接口

```bash
curl -X POST http://127.0.0.1:8000/api/v1/growth/evaluate \
  -H 'Content-Type: application/json' \
  -d '{
    "user_id": "xiaofuge",
    "scene": "activity_page",
    "num_items": 3,
    "channel": "c01",
    "source": "s01",
    "context": {
      "recent_views": ["digital_accessories", "coupon"],
      "recent_purchases": ["points_mall"]
    }
  }'
```

### 写接口

```bash
curl -X POST http://127.0.0.1:8000/api/v1/activity/participate \
  -H 'Content-Type: application/json' \
  -d '{
    "user_id": "xiaofuge",
    "activity_id": 100401,
    "sku": 9014,
    "product_id": "sku:9014",
    "request_id": "demo-request-id",
    "experiment_group": "growth_ai",
    "auto_draw": true,
    "metadata": {
      "product_amount": 99,
      "product_name": "活动商品 SKU-9014"
    }
  }'
```

## 测试命令

### Python

```bash
cd /Users/zhangqixiang/0_1WORK/AIITEM/economic
PYTHONPYCACHEPREFIX=/tmp /tmp/economic-venv/bin/python -m pytest python/tests -q
```

### Java

```bash
cd /Users/zhangqixiang/0_1WORK/AIITEM/economic/big-market
export JAVA_HOME=$(/usr/libexec/java_home -v 21)
mvn -Dmaven.repo.local=/tmp/big-market-m2 -pl big-market-app -DskipTests=false -Dtest=ErpOperateControllerTest test
```

说明：

- `ErpOperateControllerTest` 是新增 `query_growth_scene` 聚合读接口的低依赖单元测试，不启动完整 Spring/Dubbo/Nacos/Redis 链路，适合本地和面试演示验证。
- `RaffleActivityControllerTest` 等原有测试属于依赖 Nacos、Redis、MySQL 的历史集成测试，当前本地最小闭环不把它们混入默认验证命令。
- 如果要验证完整 Java 活动执行链路，应先启动 `big-market/docs/dev-ops/docker-compose-environment.yml` 中的基础设施，再运行对应集成测试。

## 秋招讲法

- 技术选型上，我没有把 Agent 和交易执行强行写成一种风格，而是采用 `Python AI 决策层 + Java DDD 业务执行层` 的双核心架构
- 聚合读接口 `query_growth_scene` 用来降低 AI 侧读取业务上下文的复杂度，同时保留 Java 领域服务的边界
- 页面不是纯推荐 demo，而是完整体现了推荐、激励、执行和反馈刷新
- 测试策略上，我把新增增长聚合接口做成低依赖单元测试，把原有需要中间件的活动链路归为集成测试，避免“本地跑不起来”的问题影响秋招演示可信度
- 反馈归因上，我把读接口和埋点写入拆开，既保证推荐读取可重试，又能用曝光、点击、转化漏斗解释 Agent 决策是否有效
- Agent 评测上，我先用确定性规则评测结构正确性和业务约束，再用线上漏斗指标验证实际效果，避免只说“用了 Agent”但无法证明输出质量
- 项目演进上，我把每一轮问题、方案调整和复测证据写成时间线，面试时可以讲出真实迭代过程，而不是只展示最终代码
- 策略对比上，我用 `fixed_rule` 作为 baseline，再用离线样例比较 `growth_decision` 的动作命中率和 score lift，给“为什么换方案”补上量化依据

这套讲法比单独讲推荐算法或者单独讲抽奖系统都更稳，也更容易 defend。
