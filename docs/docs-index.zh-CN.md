# 项目文档索引（中文版）

这份索引用来回答两个问题：

1. 现在项目里有哪些文档？
2. 面试复习时应该先看哪几份？

后续新增或更新的项目文档默认使用中文。

## 一、最推荐先看的文档

| 顺序 | 文档 | 用途 | 语言状态 |
| --- | --- | --- | --- |
| 1 | `docs/interview-demo-script.zh-CN.md` | 面试现场讲稿：1 分钟介绍、3 分钟架构、5 分钟演示、高频追问 | 中文 |
| 2 | `docs/demo-runbook.zh-CN.md` | 演示启动手册：一键启动、端口、日志、常见问题 | 中文 |
| 3 | `docs/project-goals-and-roadmap.zh-CN.md` | 当前项目总体目标、边界、路线图 | 中文 |
| 4 | `docs/module-decisions/00-模块决策总览.zh-CN.md` | 模块决策档案总览，覆盖 Agent 面试追问矩阵 | 中文 |
| 5 | `docs/growth-iteration-timeline.md` | 项目真实迭代时间线：问题、换方案、复测、提升 | 中文为主 |
| 6 | `docs/ai-commerce-growth-platform.md` | 当前项目主叙事：AI 电商增长平台总体说明 | 中文为主 |
| 7 | `docs/architecture.md` | 系统架构设计：多 Agent、Supervisor、数据流 | 中文为主 |
| 8 | `docs/big-market-integration.md` | Python AI 与 Java big-market 集成说明 | 中文为主，但有旧端口描述需要后续统一 |

## 二、根目录文档

| 文档 | 当前用途 | 语言状态 | 备注 |
| --- | --- | --- | --- |
| `docs/ai-commerce-growth-platform.md` | 统一项目主叙事，解释为什么是“AI 电商增长平台” | 中文为主 | 推荐保留并继续更新 |
| `docs/architecture.md` | 原多 Agent 推荐系统架构说明 | 中文为主 | 需要后续补充当前 Java + Python 增长闭环架构 |
| `docs/big-market-integration.md` | AI 与 big-market 集成说明 | 中文为主 | 部分内容仍是早期 MVP，端口 `8091` 需要统一到当前 `8099` |
| `docs/code-walkthrough.md` | 逐文件代码讲解 | 中文为主 | 适合面试前读代码用 |
| `docs/demo-runbook.zh-CN.md` | 演示运行手册 | 中文 | 当前新增，建议面试前必看 |
| `docs/growth-iteration-timeline.md` | 真实迭代叙述 | 中文为主 | 当前最适合讲“项目怎么一步步做出来” |
| `docs/interview-demo-script.zh-CN.md` | 面试演示讲稿 | 中文 | 当前新增，建议照这个练习 |
| `docs/project-goals-and-roadmap.zh-CN.md` | 当前总体目标和路线图 | 中文 | 后续规划以它为准 |
| `docs/docs-index.zh-CN.md` | 文档索引 | 中文 | 用来查找阅读顺序和文档用途 |
| `docs/interview-guide.md` | 老版多 Agent 推荐系统面试指南 | 中文为主 | 内容有价值，但项目定位偏旧，后续建议改成增长平台版 |
| `docs/project-plan.md` | 老版项目计划 | 中文为主 | 内容偏早期规划，后续可降级为历史文档 |
| `docs/resume-template.md` | 简历模板 | 中文为主 | 后续建议改成当前“AI 电商增长平台”版本 |

## 三、Superpowers 计划文档

这些文档主要给 Agent 执行任务用，不是面试时优先阅读的材料。

| 文档 | 当前用途 | 语言状态 | 建议 |
| --- | --- | --- | --- |
| `docs/superpowers/plans/2026-04-10-python-feedback-attribution-hardening.md` | 反馈归因加固实施计划 | 英文为主 | 可保留为执行记录，后续补中文摘要即可 |
| `docs/superpowers/plans/2026-04-11-big-market-demo-hardening.md` | big-market demo 加固计划 | 英文为主 | 可保留为执行记录，后续补中文摘要即可 |
| `docs/superpowers/plans/2026-04-11-product-activity-page.md` | 商品活动页计划 | 英文 | 已被当前企业增长指挥舱方案取代 |
| `docs/superpowers/plans/2026-04-19-ai-commerce-growth-platform.md` | AI 电商增长平台实施计划 | 英文为主 | 重要，建议补中文摘要版 |
| `docs/superpowers/plans/2026-04-20-enterprise-growth-dashboard-frontend.md` | 企业级前端指挥舱实施计划 | 英文为主 | 重要，建议补中文摘要版 |

## 四、Superpowers 设计文档

| 文档 | 当前用途 | 语言状态 | 建议 |
| --- | --- | --- | --- |
| `docs/superpowers/specs/2026-04-11-ai-reward-orchestrator-design.md` | 早期 AI reward orchestrator 设计 | 英文 | 已不是当前主线，后续可归档或补中文摘要 |
| `docs/superpowers/specs/2026-04-19-ai-commerce-growth-platform-design.md` | AI 电商增长平台英文设计 | 英文 | 已有中文版本，可保留为历史版本 |
| `docs/superpowers/specs/2026-04-19-ai-commerce-growth-platform-design.zh-CN.md` | AI 电商增长平台中文设计 | 中文 | 推荐阅读 |
| `docs/superpowers/specs/2026-04-19-autumn-recruiting-interviewer-lens.zh-CN.md` | 秋招面试官视角约束清单 | 中文 | 推荐阅读 |

## 五、模块决策档案

这些文档用于面试时回答“你为什么这么设计、有哪些方案、怎么实验验证”。

| 文档 | 重点回答 |
| --- | --- |
| `docs/module-decisions/00-模块决策总览.zh-CN.md` | Agent 面试考点覆盖矩阵 |
| `docs/module-decisions/01-上下文工程模块.zh-CN.md` | 上下文来源、Java 快照、FeatureStore、是否需要 RAG |
| `docs/module-decisions/02-模型选择模块.zh-CN.md` | MiMo 模型、OpenAI-compatible 接口、规则降级、成本延迟 |
| `docs/module-decisions/03-Agent编排模式.zh-CN.md` | 单 Agent、Supervisor、LangGraph、状态管理、工具调用 |
| `docs/module-decisions/04-记忆系统模块.zh-CN.md` | 无记忆、FeatureStore、Redis、向量记忆 |
| `docs/module-decisions/05-推荐决策模块.zh-CN.md` | fixed_rule、规则打分、LLM rerank、growth_decision |
| `docs/module-decisions/06-Java业务快照模块.zh-CN.md` | Python 与 Java 边界、业务快照、AI 不越权 |
| `docs/module-decisions/07-反馈归因与指标模块.zh-CN.md` | 曝光、点击、转化、CTR、CVR、去重 |
| `docs/module-decisions/08-Agent评测模块.zh-CN.md` | 规则 eval、baseline 对比、线上漏斗 |
| `docs/module-decisions/09-高并发与韧性模块.zh-CN.md` | timeout、fallback、circuit breaker、幂等、并发 |
| `docs/module-decisions/10-前端增长指挥舱模块.zh-CN.md` | 为什么做企业指挥舱，不先做聊天窗口或 React |

## 六、推荐阅读路线

### 面试前 30 分钟速读

1. `docs/interview-demo-script.zh-CN.md`
2. `docs/demo-runbook.zh-CN.md`
3. `docs/project-goals-and-roadmap.zh-CN.md`
4. `docs/growth-iteration-timeline.md`

### 想讲清楚架构

1. `docs/ai-commerce-growth-platform.md`
2. `docs/architecture.md`
3. `docs/big-market-integration.md`

### 想讲清楚代码

1. `docs/code-walkthrough.md`
2. `python/orchestrator/supervisor.py`
3. `python/services/big_market.py`
4. `python/services/growth_decision.py`
5. `python/services/growth_evaluation.py`

### 想讲清楚 Agent 设计

1. `docs/module-decisions/00-模块决策总览.zh-CN.md`
2. `docs/module-decisions/01-上下文工程模块.zh-CN.md`
3. `docs/module-decisions/02-模型选择模块.zh-CN.md`
4. `docs/module-decisions/03-Agent编排模式.zh-CN.md`
5. `docs/module-decisions/08-Agent评测模块.zh-CN.md`

## 七、下一步文档整理建议

为了让全部文档都更适合你中文复习，后续建议按这个顺序整理：

1. 把 `docs/interview-guide.md` 改写成当前“AI 电商增长平台”版本。
2. 把 `docs/resume-template.md` 改写成当前项目的简历版本。
3. 更新 `docs/architecture.md`，补充当前 Python + Java + 前端指挥舱架构。
4. 更新 `docs/big-market-integration.md`，统一当前端口和真实联调结果。
5. 给英文 plans/specs 增加中文摘要，不必逐字翻译执行细节。
