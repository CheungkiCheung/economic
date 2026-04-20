# Java 业务快照模块

## 面试官可能追问

- 为什么 Python 不直接查数据库？
- Java big-market 在系统里承担什么角色？
- AI 决策怎么保证不违反业务规则？
- 聚合快照接口为什么必要？
- Java 下游不可用怎么办？

## 候选方案

### 方案 A：Python 直接维护活动数据

实现快，但会破坏业务边界，AI 层容易越权。

### 方案 B：Python 调 Java 多个细粒度接口

边界清晰，但调用链长，失败点多，延迟更高。

### 方案 C：Java 提供聚合业务快照

Java 保持业务权威，Python 一次读取活动、SKU、积分、额度等上下文。

## 当前选择

当前采用 **Java 聚合业务快照**。

Python 读取：

```text
GET /api/v1/raffle/erp/query_growth_scene
```

快照包含：

- activityId
- remainingQuota
- creditBalance
- skuCount
- skuProducts

## 已有证据

- Java 真实接口返回活动 `100401`、SKU `9901/9902/9903`。
- Python `BigMarketService` 优先读取聚合快照，不可用时回退旧链路。
- 真实联调中 Python 根据 Java 快照生成增长决策，并调用 Java 完成兑换抽奖。

## 后续实验

- 测试聚合快照超时后的 fallback。
- 测试 Java 返回空 SKU、无额度、积分不足场景。
- 记录聚合接口相比多接口读取的调用次数和失败点减少情况。

## 面试讲法

> Java big-market 是业务执行权威，Python AI 层只消费业务快照做决策，不直接改积分、库存和抽奖状态。这样既能让 AI 参与增长决策，又不会破坏 Java DDD 领域边界。
