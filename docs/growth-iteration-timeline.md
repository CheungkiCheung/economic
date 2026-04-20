# AI 电商增长平台迭代时间线

这份文档用于面试叙述：不是把最终结果一次性讲出来，而是按真实工程迭代讲清楚“发现了什么问题、为什么换方案、怎么测试、带来了什么提升”。

核心叙事主线：

`两个分散 demo -> 一个增长决策合同 -> Java 业务快照 -> 反馈归因闭环 -> Agent 评测 -> 下游韧性 -> API 级闭环验证`

## 0. 初始状态

### 问题

- Python 多 Agent 推荐系统和 Java `big-market` 抽奖/活动系统各自能演示，但面试时容易被认为是两个拼接项目。
- 推荐只解释“给用户推什么”，抽奖只解释“活动怎么执行”，中间缺少清晰的业务闭环。
- 测试更偏单点能力，缺少从推荐到参与再到指标回流的统一验证。

### 换方案

- 不重写两个系统，而是把它们统一成“AI 电商增长决策平台”。
- Python 负责 AI 决策、用户画像、推荐、文案、评测和归因。
- Java `big-market` 负责活动、额度、积分、SKU、抽奖等强业务约束。

### 复测

- 先保留原有推荐与活动执行能力，再逐步补契约测试和闭环测试。
- 最终复测统一使用：

```bash
PYTHONPYCACHEPREFIX=/tmp /tmp/economic-venv/bin/python -m pytest python/tests -q
```

### 提升

- 项目从“推荐 demo + 抽奖 demo”升级为“推荐 -> 激励 -> 参与 -> 回流”的完整增长链路。
- 面试叙述从堆技术栈变成解释业务闭环和工程边界。

## 1. 统一增长决策合同

### 问题

- 原推荐接口只返回商品和文案，缺少“下一步业务动作”。
- 面试官追问“AI 怎么真正参与业务决策”时，只讲推荐不够有说服力。

### 换方案

- 新增 `growth_decision` 合同，把推荐商品、激励权益、下一步动作和解释信息组装到一起。
- 暴露 `/api/v1/growth/decision`，让页面和外部调用方拿到统一决策对象。
- 读接口保持无副作用，曝光通过 `/api/v1/recommend/feedback` 显式上报。

### 复测

- `python/tests/test_growth_decision.py` 验证合同字段。
- `python/tests/test_growth_decision_api.py` 验证 `/api/v1/growth/decision` 无副作用。

### 提升

- AI 层不只是“推荐列表”，而是能输出“用户现在适合看什么、为什么、下一步是否应该兑换抽奖”。
- 读写分离后，接口更适合缓存、重试和评测。

## 2. Java 聚合业务快照

### 问题

- Python 如果分别查询活动 ID、SKU、额度、积分，链路长、失败点多，面试时也不好讲边界。
- AI 决策需要业务上下文，但不能直接绕过 Java 领域规则。

### 换方案

- Java `big-market` 增加 `query_growth_scene` 聚合读接口。
- Python `BigMarketService` 优先读取聚合快照，失败再回退旧多接口链路。

### 复测

- Java 侧用低依赖 `ErpOperateControllerTest` 验证聚合接口，不强依赖完整 Nacos、Redis、MySQL。
- Python 侧用 `test_load_snapshot_prefers_growth_scene_endpoint_when_available` 验证优先读聚合快照。

### 提升

- AI 决策层读取业务上下文更简单，Java DDD 业务边界更清楚。
- 面试时可以明确回答：强约束在 Java，AI 只消费业务快照并做决策。

## 3. 反馈归因闭环

### 问题

- 只展示推荐结果无法证明推荐是否有效。
- 如果曝光、点击、兑换、抽奖混在一个接口里，重试会污染指标。

### 换方案

- `/api/v1/growth/decision` 只负责读决策，不自动埋点。
- Demo 页面收到推荐后显式调用 `/api/v1/recommend/feedback` 上报曝光。
- `/api/v1/activity/participate` 记录点击、兑换、抽奖和转化。
- `RecommendationTracker` 统一写入 `FeatureStore`、`MetricsCollector`、`ABTestEngine`，并通过 dedupe key 去重。

### 复测

- `python/tests/test_feedback_tracking.py` 验证曝光、点击、转化归因和去重。
- `/api/v1/metrics` 验证 `exposures / clicks / conversions / ctr / cvr`。

### 提升

- 项目可以回答“推荐效果怎么评估”，不再只停留在主观展示。
- 指标从单点点击扩展为完整漏斗，能讲清 CTR、CVR、转化率。

## 4. Agent 决策评测

### 问题

- 面试官会问：Agent 输出怎么判断好坏？会不会推荐不可兑换、无库存或无法归因的商品？
- 如果只说“用了 LLM/Agent”，很容易被认为是包装概念。

### 换方案

- 新增确定性规则评测器 `evaluate_growth_decision`。
- 新增 `/api/v1/growth/evaluate`，返回 `decision + evaluation`，但不写曝光，避免污染线上指标。
- 先评估结构正确性和业务约束，再用线上漏斗评估真实效果。

### 复测

- `python/tests/test_growth_evaluation.py` 验证有效决策通过、激励冲突失败、商品不可归因/无库存/积分不可承受被标记。
- `python/tests/test_growth_decision_api.py` 验证评测接口无埋点副作用。

### 提升

- Agent 评测从“主观觉得好”变成“可解释规则 + 在线漏斗”两层评测。
- 面试时可以讲：离线 eval 保证不违反业务约束，线上 CTR/CVR 验证真实增长效果。

## 4.1 固定规则 vs 增长决策对比

### 问题

- 有了单个决策的规则评测后，还缺少“为什么增长决策方案比固定规则更好”的对照证据。
- 如果只说 growth_decision 更智能，面试官可能继续追问：和 baseline 比到底提升在哪里？

### 换方案

- 新增 `compare_growth_strategies` 离线对比 harness。
- 同一业务样例里同时放入 `fixed_rule` 和 `growth_decision` 两个策略。
- 评测维度包括：
  - 结构和业务约束分数
  - `next_action` 是否命中当前业务目标
  - 是否具备实验组和商品归因字段
  - 是否满足转化前置条件

### 复测

- `python/tests/test_growth_strategy_evaluation.py` 验证 `growth_decision` 在“用户可兑换且有额度”的样例中胜过 `fixed_rule`。
- 该测试还要求报告输出 `score_lift`，并明确标记 `fixed_rule` 的 `next_action_mismatch` 问题。

### 提升

- 叙述从“我觉得增长决策更好”变成“我用同一批样例对比 baseline，测出 fixed_rule 动作不匹配，growth_decision 得分更高”。
- 这个对比能自然引出后续线上 AB：离线先用规则样例筛掉明显错误策略，线上再看 CTR/CVR。

## 5. 低资源与下游韧性

### 问题

- 本地演示时 Java、Nacos、Redis、MySQL 不一定都完整可用。
- 高并发或下游故障时，如果 Python 每个请求都继续打 Java，会放大故障。

### 换方案

- `BigMarketService` 增加 timeout 和轻量 circuit breaker。
- 连续失败达到阈值后短路 Java 调用，冷却后恢复探测。
- `/api/v1/demo/status` 暴露 `circuit_open / failure_count / reset_after_seconds`。

### 复测

- `test_load_snapshot_short_circuits_after_repeated_big_market_failures` 验证连续失败后短路。
- `test_big_market_circuit_resets_after_cooldown` 验证冷却后恢复。

### 提升

- 低资源环境下 Python 核心推荐、评测、文档演示仍可运行。
- 高并发叙述里可以回答：读侧可降级，写侧仍交给 Java 强约束，不为了可用性牺牲一致性。

## 6. API 级闭环验证

### 问题

- 之前很多测试覆盖了单个模块，但还需要一个“面试官听得懂”的端到端证据。
- 只说闭环完成不够，需要一条测试能证明接口之间真的串起来。

### 换方案

- 新增 API 级闭环测试：
  1. 调用 `/api/v1/growth/decision` 获取增长决策。
  2. 调用 `/api/v1/recommend/feedback` 上报曝光。
  3. 调用 `/api/v1/activity/participate` 完成点击、兑换和抽奖。
  4. 调用 `/api/v1/metrics` 验证曝光、点击、转化、CTR、CVR。
  5. 调用 `/api/v1/growth/evaluate` 验证 Agent 决策通过规则评测。

### 复测

- `python/tests/test_growth_closed_loop.py` 验证完整 API 闭环。
- 完整复测命令：

```bash
PYTHONPYCACHEPREFIX=/tmp /tmp/economic-venv/bin/python -m pytest python/tests -q
```

### 提升

- 面试时可以直接说：我不是只做了页面演示，而是把闭环写成自动化测试。
- 这条测试把业务叙事和工程证据统一起来。

## 7. 本地真实联调闭环

### 问题

- 自动化测试能证明接口逻辑闭环，但秋招面试还可能继续追问：真实 Java 服务、Redis、RabbitMQ、MySQL 拉起来后是否也能跑通？
- 第一次本地启动 Java 时默认走了 `dev` profile，Redis 指向 `192.168.1.108:16379`，不适合当前本机演示环境。
- 切到 `test` profile 后又遇到 8099 端口被旧 Java 进程占用，说明演示环境也需要启动排障和端口治理。

### 换方案

- Java 侧使用 `-Dspring.profiles.active=test` 启动 `big-market-app`，本地依赖改走：
  - MySQL：`127.0.0.1:13306`
  - Redis：`127.0.0.1:16379`
  - RabbitMQ：`127.0.0.1:5672`
- 清理占用 8099 的旧 Java 进程后，用 jar 方式启动 Java 服务。
- Python 侧通过 `ECOM_BIG_MARKET_BASE_URL=http://127.0.0.1:8099` 连接真实 Java 聚合接口。

### 复测

真实联调日期：`2026-04-20`。

1. Java 聚合快照接口返回成功：

```bash
curl -sS -m 5 'http://127.0.0.1:8099/api/v1/raffle/erp/query_growth_scene?userId=xfg&channel=c01&source=s01'
```

关键结果：

```json
{
  "code": "0000",
  "data": {
    "activityId": 100401,
    "remainingQuota": 114,
    "creditBalance": 121.10,
    "skuCount": 3
  }
}
```

2. Python 增长决策读取真实 Java 快照后返回 3 个 SKU，并给出 `exchange_and_draw` 下一步动作。

3. 显式曝光上报成功：

```json
{"status":"recorded","event_type":"exposure"}
```

4. 参与活动成功，Python 编排 Java 完成兑换和抽奖：

```json
{
  "success": true,
  "exchange_success": true,
  "draw_success": true,
  "award": {
    "award_id": 110,
    "award_title": "1次使用次数"
  }
}
```

5. 指标回流成功：

```json
{
  "funnels": {
    "control": {
      "exposures": 1,
      "clicks": 1,
      "conversions": 1,
      "ctr": 1.0,
      "cvr": 1.0
    }
  }
}
```

6. Agent 规则评测通过：

```json
{
  "passed": true,
  "grade": "pass",
  "score": 1.0,
  "summary": {
    "checked_count": 6,
    "passed_count": 6,
    "failed_count": 0
  }
}
```

7. Demo 状态页和页面可访问：

```json
{
  "ui_available": true,
  "big_market": {
    "enabled": true,
    "base_url": "http://127.0.0.1:8099",
    "circuit_open": false
  }
}
```

`/demo` 返回 HTTP `200`。

### 发现的新边界

- `actuator/health` 在本地真实 Java 进程上出现超时，但业务聚合接口、兑换抽奖链路正常。这说明后续如果要把项目包装成更完整的生产可观测性项目，需要单独治理健康检查依赖和超时策略。
- Python 启动时可选 graph 初始化出现兼容性告警，但 FastAPI 主链路正常启动。根因是 LangGraph 在 Python 3.9 下会通过 `typing.get_type_hints()` 反射 `TypedDict`，而 `str | None` 这类 PEP 604 写法在运行期求值会失败。

### 继续优化

- 新增 `python/tests/test_recommendation_graph.py`，先复现 `build_recommendation_graph()` 在 Python 3.9 下的失败。
- 将 `PipelineState` 的可选字段从 `X | None` 改为 `Optional[X]`，保持业务逻辑不变，只修复 LangGraph 运行期类型反射兼容性。
- 重启 Python 服务后不再出现 `app.graph_init_failed`，并且 `/api/v1/recommend/graph` 可返回真实 Java 业务上下文下的推荐商品、营销文案和实验组。

### 提升

- 闭环从“测试替身可跑”升级为“Python AI 决策 + Java DDD 业务系统 + Redis/RabbitMQ/MySQL 本地依赖”真实联调可跑。
- 面试叙述可以加入工程排障时间线：profile 错误、端口占用、健康检查超时、可选模块告警，这些都体现了不是只写 demo，而是按真实服务方式推进闭环。
- 最终可演示链路变成：`Java 业务快照 -> Python 增长决策 -> 曝光埋点 -> 兑换抽奖 -> 指标回流 -> Agent 评测 -> LangGraph 可选演示 -> Demo 页面`。

## 8. 企业级前端指挥舱

### 问题

- 原页面已经能演示闭环，但信息结构更像活动页，面试官需要听解释才能理解工程亮点。
- Agent 评测、漏斗指标、系统韧性和接口证据分散在接口里，没有被前端产品化。
- 如果直接引入 React/Next.js，会增加构建链路和演示风险，不利于先把秋招主线跑稳。

### 换方案

- 将 `/demo` 升级为 `AI Commerce Growth Command Center`，定位从“活动页”升级为“企业增长指挥舱”。
- 一屏展示 KPI、增长决策、Agent 链路、评测矩阵、系统韧性、接口证据和真实抽奖执行。
- 继续使用 FastAPI 静态前端，避免为了视觉升级引入新的构建链路。
- 为前端新增静态契约测试，先红灯，再补页面结构、JS 能力和 CSS 视觉 token。

### 复测

- `python/tests/test_demo_console.py` 先新增 3 个失败测试，覆盖企业级结构、metrics/evaluation/system health 渲染能力和 dashboard 视觉 token。
- 修改后 focused test 通过：

```bash
PYTHONPYCACHEPREFIX=/tmp /tmp/economic-venv/bin/python -m pytest python/tests/test_demo_console.py -q
```

关键结果：

```text
8 passed
```

### 提升

- 页面从“功能 demo”升级为“企业增长运营台”，更适合秋招现场展示。
- 面试讲法从口头解释变成前端可视化证据：决策、执行、回流、评测和韧性都能被看到。
- 后续如果要做完整前端工程，可以在这个稳定 demo 基础上单独规划 React + TypeScript + shadcn/ui + Recharts + Agent UI，而不是一开始就把演示链路复杂化。

## 9. 演示启动一键化

### 问题

- 真实闭环和企业级前端都已经能跑，但面试现场最怕环境变量、端口、Java profile 或服务启动顺序出错。
- 如果每次都依赖手动命令，项目容易被看成个人 demo，而不是可交付工程。
- MySQL、Redis、RabbitMQ、Java、Python 的依赖关系需要被显式检查，避免现场排障没有抓手。

### 换方案

- 新增 `scripts/start-demo.sh`，提供演示环境体检和一键启动。
- 脚本默认检查本地 MySQL `13306`、Redis `16379`、RabbitMQ `5672`、Java `8099` 和 Python `8000`。
- Java 使用 `-Dspring.profiles.active=test`，Python 自动设置 `ECOM_BIG_MARKET_BASE_URL=http://127.0.0.1:8099`。
- 脚本不强杀进程、不删除目录，端口已占用时复用当前服务并输出中文提示。
- 新增 `docs/demo-runbook.zh-CN.md`，用中文记录启动、体检、日志、演示路径和常见问题。

### 复测

- 先写 `python/tests/test_demo_start_script.py`，红灯确认脚本不存在。
- 实现脚本后 focused test 通过：

```bash
PYTHONPYCACHEPREFIX=/tmp /tmp/economic-venv/bin/python -m pytest python/tests/test_demo_start_script.py -q
```

关键结果：

```text
3 passed
```

### 提升

- 演示链路从“手动启动”升级为“可体检、可启动、可排障”的交付形态。
- 面试时可以回答：我不仅做了功能闭环，还补了演示环境治理、日志定位和依赖检查。
- 这一步自然引出后续可观测性治理：健康检查、启动探针、日志聚合和服务依赖图。

## 面试讲法

推荐用下面这条时间线讲，不要一上来堆所有技术点：

1. **第一版问题**：推荐和抽奖是两个 demo，缺少统一业务目标。
2. **第一次换方案**：抽象 `growth_decision`，让 AI 输出推荐、激励和下一步动作。
3. **第二次发现问题**：AI 决策需要活动、额度、积分、SKU 上下文，但不能越过 Java 业务边界。
4. **第二次换方案**：Java 提供 `query_growth_scene` 聚合快照，Python 只消费快照做决策。
5. **第三次发现问题**：只展示推荐无法证明有效。
6. **第三次换方案**：拆出显式曝光、参与转化和 `/api/v1/metrics` 漏斗归因。
7. **第四次发现问题**：Agent 输出质量需要评测，不能只说用了 Agent。
8. **第四次换方案**：新增 `/api/v1/growth/evaluate`，用规则评测保底业务正确性。
9. **第五次发现问题**：下游 Java 在低资源或高并发下可能不可用。
10. **第五次换方案**：增加 timeout、fallback、circuit breaker，保护 Python 和 Java 两侧。
11. **第六次发现问题**：自动化测试通过后，真实本地联调还会遇到 profile、端口占用、健康检查超时等环境问题。
12. **第六次换方案**：固定 `test` profile、本地依赖端口和启动顺序，保留真实排障证据。
13. **第七次发现问题**：原前端像活动页，不能一眼展示工程闭环和 Agent 评测。
14. **第七次换方案**：升级为企业级增长指挥舱，把 KPI、Agent 链路、评测矩阵、系统韧性和接口证据产品化。
15. **第八次发现问题**：功能能跑不等于面试现场稳，启动顺序、端口和 profile 都需要治理。
16. **第八次换方案**：新增一键启动脚本和中文运行手册，把演示环境体检产品化。
17. **最终验证**：用 API 级闭环测试、本地真实联调、前端契约测试和启动脚本契约测试同时证明 `decision -> exposure -> participate -> metrics -> evaluate -> demo` 全链路可跑。

一句话总结：

> 这个项目不是一次性堆功能，而是围绕“电商增长闭环”持续发现问题、调整架构、补测试评测，最后形成了一个能演示、能解释、能验证、也能应对面试追问的 AI 业务落地项目。
