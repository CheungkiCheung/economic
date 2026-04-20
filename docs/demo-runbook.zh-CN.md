# AI 电商增长指挥舱演示运行手册

这份手册用于秋招面试前自检和现场演示。目标是让项目从“我能手动跑起来”升级为“有明确启动、体检、排障和演示路径”。

## 1. 一键启动

在仓库根目录执行：

```bash
scripts/start-demo.sh
```

脚本会做这些事：

- 检查本地 MySQL、Redis、RabbitMQ 端口是否监听。
- 检查 Java `big-market` jar 是否存在。
- 如果 Java `8099` 没有启动，就使用 `test` profile 启动 `big-market`。
- 如果 Python `8000` 没有启动，就设置 `ECOM_BIG_MARKET_BASE_URL=http://127.0.0.1:8099` 后启动 FastAPI。
- 验证 `/api/v1/demo/status`、`/demo` 和 `/api/v1/metrics`。
- 默认打开 `http://127.0.0.1:8000/demo`。

如果只想体检，不启动服务：

```bash
scripts/start-demo.sh --check-only
```

如果不想自动打开浏览器：

```bash
scripts/start-demo.sh --no-open
```

## 2. 端口约定

| 组件 | 端口 | 说明 |
| --- | --- | --- |
| Java big-market | `8099` | 使用 `spring.profiles.active=test` |
| Python FastAPI | `8000` | 提供 `/demo` 和 AI 决策接口 |
| MySQL | `13306` | big-market 本地测试库 |
| Redis | `16379` | big-market 活动/库存相关依赖 |
| RabbitMQ | `5672` | big-market 消息依赖 |

## 3. 日志位置

脚本会把服务日志写到：

```text
logs/demo-java.log
logs/demo-python.log
```

如果页面打不开，优先看这两个文件。

## 4. 演示路径

推荐现场按这条线讲：

1. 打开 `http://127.0.0.1:8000/demo`。
2. 看顶部 KPI：曝光、点击、转化、CTR/CVR。
3. 看“增长决策上下文”：Java 返回的活动、积分、额度、SKU。
4. 看“AI 推荐权益”：Python AI 决策出的推荐商品和文案。
5. 看“Agent 决策链路”：用户画像、推荐、库存、文案和增长决策。
6. 看“Agent 评测矩阵”：解释为什么 Agent 输出不是拍脑袋，而是有规则评测。
7. 点击商品“立即抽奖”，执行真实兑换和抽奖。
8. 看“本次抽奖结果”和 KPI 回流。
9. 看“系统韧性”和“接口证据”，回答高并发、下游失败、可观测性追问。

## 5. 常见问题

### Java 端口 8099 被占用

脚本不会强杀进程。如果 8099 已经被占用，脚本会复用当前进程。

如果当前进程不是 big-market，需要手动确认：

```bash
lsof -nP -iTCP:8099 -sTCP:LISTEN
```

### Python 端口 8000 被占用

脚本会复用当前 Python 服务。如果页面不是当前项目，可以先停止旧服务，再重新执行：

```bash
scripts/start-demo.sh --no-open
```

### MySQL、Redis、RabbitMQ 端口未监听

脚本会提示端口未监听。Java 真实链路依赖这些组件，建议先启动本地 Docker 环境，再执行脚本。

### `/actuator/health` 超时

当前演示以业务接口为准：`query_growth_scene`、增长决策、兑换抽奖、metrics、evaluate 都能跑通即可。健康检查超时已经记录为后续可观测性治理点，不阻塞秋招演示。

## 6. 面试讲法

可以这样解释这个脚本：

> 我后来发现项目功能跑通还不够，面试现场最怕环境不稳定，所以补了一个演示启动脚本。它会检查端口、依赖、Java profile、Python 环境和关键接口，不直接强杀进程，而是复用已有服务并给出明确提示。这样既能提高演示稳定性，也体现了工程交付意识。

这个点可以自然引出：

- 环境治理
- 低资源演示
- 下游依赖检查
- 服务启动顺序
- 日志定位
- 可观测性边界
