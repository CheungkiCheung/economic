# Agent 编排模式

## 面试官可能追问

- 为什么要多 Agent，不用一个大 prompt？
- 为什么用 Supervisor 编排？
- Supervisor 和 LangGraph 有什么区别？
- Agent 之间怎么传状态？
- 工具调用失败时怎么办？

## 候选方案

### 方案 A：单 Agent 大 prompt

实现简单，但职责混乱，画像、推荐、库存、文案、决策都挤在一起，难测试也难解释。

### 方案 B：多 Agent 串行执行

边界更清楚，但延迟更高，画像、召回、库存等可并行任务没有利用起来。

### 方案 C：Supervisor 多阶段编排

由 Supervisor 控制阶段：先画像和召回，再重排和库存，再生成文案和增长决策。清晰、可测、容易讲。

### 方案 D：LangGraph 状态图编排

图式表达更直观，适合展示复杂 Agent 流程，但对运行环境和类型兼容要求更高。

## 当前选择

主链路采用 **方案 C：Supervisor 多阶段编排**，保留 LangGraph 作为可选演示路径。

原因：

- Supervisor 更容易做单元测试和 API 闭环测试。
- 阶段式并行能平衡可读性和延迟。
- LangGraph 适合展示 Agent 图式编排，但不作为唯一主路径。

## 已有证据

- `python/orchestrator/supervisor.py` 是主推荐编排路径。
- `python/orchestrator/graph.py` 提供 LangGraph 可选路径。
- `python/tests/test_recommendation_graph.py` 修复并覆盖了 Python 3.9 下 LangGraph 类型反射兼容问题。
- 前端 Agent 决策链路展示 UserProfileAgent、ProductRecAgent、InventoryAgent、MarketingCopyAgent、GrowthDecision。

## 后续实验

- 对比 Supervisor 和 LangGraph 在同一输入下的输出结构。
- 记录每个 Agent 的耗时，用于解释并行收益。
- 增加工具调用失败模拟，验证下游 Java 失败时编排层是否降级。

## 面试讲法

> 我没有用一个大 Agent 处理所有事情，而是按职责拆成画像、推荐、库存、文案和增长决策。主链路用 Supervisor，是因为它更稳定、好测试、好解释；LangGraph 作为可选图式编排，用来展示复杂 Agent DAG 的能力。
