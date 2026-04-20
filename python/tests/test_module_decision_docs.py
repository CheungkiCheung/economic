from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
DOCS_DIR = ROOT_DIR / "docs"
MODULE_DIR = DOCS_DIR / "module-decisions"


EXPECTED_MODULE_DOCS = [
    "00-模块决策总览.zh-CN.md",
    "01-上下文工程模块.zh-CN.md",
    "02-模型选择模块.zh-CN.md",
    "03-Agent编排模式.zh-CN.md",
    "04-记忆系统模块.zh-CN.md",
    "05-推荐决策模块.zh-CN.md",
    "06-Java业务快照模块.zh-CN.md",
    "07-反馈归因与指标模块.zh-CN.md",
    "08-Agent评测模块.zh-CN.md",
    "09-高并发与韧性模块.zh-CN.md",
    "10-前端增长指挥舱模块.zh-CN.md",
]


def test_project_goals_and_roadmap_are_chinese_and_current():
    content = (DOCS_DIR / "project-goals-and-roadmap.zh-CN.md").read_text(encoding="utf-8")

    assert "# AI 电商增长平台总体目标与路线图" in content
    assert "秋招项目" in content
    assert "Python AI 决策层" in content
    assert "Java big-market 业务执行层" in content
    assert "模块决策档案" in content
    assert "先证据，后结论" in content


def test_module_decision_docs_exist_with_required_sections():
    for filename in EXPECTED_MODULE_DOCS:
        content = (MODULE_DIR / filename).read_text(encoding="utf-8")

        assert "## 面试官可能追问" in content
        assert "## 候选方案" in content
        assert "## 当前选择" in content
        assert "## 已有证据" in content
        assert "## 后续实验" in content
        assert "## 面试讲法" in content


def test_agent_interview_coverage_matrix_in_overview():
    content = (MODULE_DIR / "00-模块决策总览.zh-CN.md").read_text(encoding="utf-8")

    required_topics = [
        "上下文工程",
        "模型选择",
        "Prompt 设计",
        "工具调用",
        "状态管理",
        "记忆系统",
        "Agent 编排",
        "Agent 评测",
        "可观测性",
        "成本与延迟",
        "安全边界",
    ]
    for topic in required_topics:
        assert topic in content
