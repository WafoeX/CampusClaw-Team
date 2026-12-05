"""核对 PSC 课程人工复验所引用的仓库证据。"""

from pathlib import Path

REPORTS = Path(__file__).resolve().parents[2] / "reports"


def test_PSC_N03_independent_review_and_evidence_bundle():
    for name in (
        "security-precheck.md",
        "risk-authz.md",
        "risk-concurrency.md",
        "risk-transaction.md",
        "security-baseline.md",
        "review-01.md",
    ):
        assert (REPORTS / name).read_text(encoding="utf-8").startswith("# "), name

    review = (REPORTS / "review-01.md").read_text(encoding="utf-8")
    independent = review.split("\n## ricemin0216 的个人电脑复验\n", 1)[1]
    assert "`ricemin0216` 在个人电脑本地启动 `827a6ff`" in independent
    assert "| 跨班资料可见性 | 跨班资料无法显示。 | 符合预期 |" in independent
    assert "| MCP 工具调用 | 调用正常，结果检查正常。 | 符合预期 |" in independent
    for evidence in (
        "risk-concurrency.md",
        "risk-transaction.md",
        "manual-acceptance.md#",
    ):
        assert f"]({evidence}" in independent


def test_PSC_F10_retains_incomplete_review_and_repeat():
    review = (REPORTS / "review-01.md").read_text(encoding="utf-8")
    shared, independent = review.split("\n## ricemin0216 的个人电脑复验\n", 1)
    assert "首次只取得共享测试站的浏览器观察，4.1 当时保持待验收" in shared
    assert "结果与 Safari 访问 Tencent 时一致" in independent


def test_PSC_B01_preserves_real_red_instead_of_all_green():
    precheck = (REPORTS / "security-precheck.md").read_text(encoding="utf-8")
    decision = next(
        line for line in precheck.splitlines() if line.startswith("| SEC-07 |")
    )
    assert "用量无法关联到请求。红" in decision
    review = (REPORTS / "review-01.md").read_text(encoding="utf-8")
    assert "真实红项，全绿分支未触发" in review
    assert "](security-fix-log.md)" in review
