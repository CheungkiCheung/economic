import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import main as main_app


def test_growth_iteration_timeline_documents_problem_solution_eval_story():
    timeline_path = main_app.BASE_DIR.parent / "docs" / "growth-iteration-timeline.md"

    content = timeline_path.read_text(encoding="utf-8")

    required_sections = [
        "# AI 电商增长平台迭代时间线",
        "## 0. 初始状态",
        "## 1. 统一增长决策合同",
        "## 2. Java 聚合业务快照",
        "## 3. 反馈归因闭环",
        "## 4. Agent 决策评测",
        "## 4.1 固定规则 vs 增长决策对比",
        "## 5. 低资源与下游韧性",
        "## 6. API 级闭环验证",
        "## 面试讲法",
    ]
    for section in required_sections:
        assert section in content

    required_evidence = [
        "问题",
        "换方案",
        "复测",
        "提升",
        "PYTHONPYCACHEPREFIX=/tmp /tmp/economic-venv/bin/python -m pytest python/tests -q",
        "/api/v1/growth/decision",
        "/api/v1/recommend/feedback",
        "/api/v1/activity/participate",
        "/api/v1/metrics",
        "/api/v1/growth/evaluate",
        "compare_growth_strategies",
        "fixed_rule",
        "growth_decision",
        "score_lift",
    ]
    for evidence in required_evidence:
        assert evidence in content


def test_interview_demo_script_documents_live_presentation_path():
    script_path = main_app.BASE_DIR.parent / "docs" / "interview-demo-script.zh-CN.md"

    content = script_path.read_text(encoding="utf-8")

    required_sections = [
        "# AI 电商增长平台面试演示讲稿",
        "## 1 分钟项目介绍",
        "## 3 分钟架构讲解",
        "## 5 分钟现场演示路径",
        "## 高频追问回答",
        "## 演示前检查清单",
    ]
    for section in required_sections:
        assert section in content

    required_keywords = [
        "scripts/start-demo.sh --check-only",
        "AI Commerce Growth Command Center",
        "Java big-market",
        "Python AI 决策层",
        "Agent 评测",
        "高并发",
        "熔断",
        "幂等",
    ]
    for keyword in required_keywords:
        assert keyword in content
