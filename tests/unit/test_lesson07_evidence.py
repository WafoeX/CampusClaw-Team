"""核对第 7 课验收汇总引用的历史门禁结果。"""

from pathlib import Path

import pytest

DOCS = Path(__file__).resolve().parents[2] / "docs"
SUMMARY = DOCS / "lesson-07" / "acceptance.md"
FOUNDATION = DOCS / "changes" / "2026-11-04-add-skeleton.md"


@pytest.mark.parametrize(
    ("scenario", "source", "observations"),
    [
        ("CK-F01", FOUNDATION, ("pytest 退出 1，未创建测试项目",)),
        ("CK-F04", FOUNDATION, ("原断言使 `make check` 退出 2", "同一断言通过")),
        ("CK-F05", FOUNDATION, ("合成秘密退出 1，输出未回显合成值",)),
        ("CK-F06", SUMMARY, ("并退出 2。恢复原字节后 `make check-specs` 退出 0",)),
        (
            "CK-B01",
            FOUNDATION,
            ("种子 `1702` 乱序复跑通过", "无容器、网络和卷残留"),
        ),
    ],
)
def test_lesson07_gate_evidence_links(scenario, source, observations):
    summary = SUMMARY.read_text(encoding="utf-8")
    current = summary.split("\n## 2026-12-05 成员启动与交叉评审汇总\n", 1)[1]
    row = next(
        line for line in current.splitlines() if line.startswith(f"| {scenario} |")
    )
    expected_link = (
        "](#2026-12-04-ck-f06-业务增量红绿复验)"
        if source == SUMMARY
        else "](../changes/2026-11-04-add-skeleton.md)"
    )
    assert expected_link in row
    historical = source.read_text(encoding="utf-8")
    for observation in observations:
        assert observation in historical, scenario
