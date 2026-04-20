# Agent 评测模块

## 面试官可能追问

- Agent 输出怎么判断好坏？
- 为什么不用人工肉眼看推荐？
- 如何防止推荐不可兑换或无法归因的商品？
- 离线评测和线上指标怎么结合？
- fixed_rule 和 growth_decision 怎么比较？

## 候选方案

### 方案 A：人工看输出

最简单，但不可复现、不可自动化。

### 方案 B：只看线上 CTR/CVR

贴近业务结果，但反馈慢，且无法提前发现业务约束错误。

### 方案 C：确定性规则评测

能快速检查库存、归因、积分、激励、实验组等业务底线。

### 方案 D：规则评测 + baseline 对比 + 线上漏斗

既有离线质量闸门，也有线上效果指标。

## 当前选择

当前采用 **方案 D：规则评测 + baseline 对比 + 线上漏斗**。

## 已有证据

- `/api/v1/growth/evaluate` 返回 `decision + evaluation`。
- `evaluate_growth_decision` 检查推荐存在、商品可归因、库存、积分、激励、实验组。
- `compare_growth_strategies` 对比 `fixed_rule` 和 `growth_decision`，输出 `score_lift`。
- 前端“Agent 评测矩阵”展示规则检查结果。

## 后续实验

- 增加更多 bad case，例如无库存、无 product_id、积分不足。
- 将 baseline 对比结果展示到前端。
- 设计小样本人工标注集，对比规则评测和人工判断。

## 面试讲法

> 我把 Agent 评测分成两层：离线规则评测保证不违反业务底线，线上漏斗指标验证真实效果。这样不是说“模型看起来不错”，而是有可复现的评测接口和 baseline 对比。
