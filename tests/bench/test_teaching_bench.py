"""显式执行的隔离压测，复用真实 Compose 夹具。"""

import json
import os
from pathlib import Path

from tests.integration.test_compose import eventually
from tests.integration.test_compose import stack as stack


def test_L10_N06_teaching_benchmark(stack):
    compose, _, status, _ = stack
    status("ready")
    compose("up", "-d", "kafka-topics", teaching=True)
    eventually(
        lambda: (
            compose("logs", "--no-log-prefix", "kafka-topics", teaching=True).count(
                "Created topic"
            )
            == 2
        )
    )
    settings = [
        item
        for name in ("LEVELS", "SAMPLES", "QUIZZES")
        if (value := os.getenv(f"CAMPUSCLAW_BENCH_{name}")) is not None
        for item in ("-e", f"CAMPUSCLAW_BENCH_{name}={value}")
    ]
    output = compose(
        "exec",
        "-T",
        *settings,
        "app",
        "python",
        "-c",
        Path(__file__).with_name("teaching_bench.py").read_text(),
    )
    assert "teaching_benchmark " in output
    print(output)
    if os.getenv("CAMPUSCLAW_BENCH_GATE") == "1":
        (summary,) = [
            json.loads(line.removeprefix("teaching_benchmark "))
            for line in output.splitlines()
            if line.startswith("teaching_benchmark ")
        ]
        check_query_budget(summary)


def check_query_budget(summary):
    assert summary["levels"] == [1, 4, 10] and summary["quizzes_per_class"] == 1000
    assert summary["samples"] == 12
    plan = summary["explain"]
    assert plan["access_type"] in {"const", "eq_ref", "ref", "range"}, plan
    assert plan["key"], plan
    assert plan["filesort"] is False, plan

    queries = [(level, row) for level, name, row in summary["rows"] if name == "query"]
    assert sorted(level for level, _ in queries) == summary["levels"]
    for level, query in queries:
        assert query["samples"] == 120 and query["errors"] == 0, (level, query)
        if level == 10:
            assert 0 < query["p95_ms"] <= 300, query
            assert query["throughput"] >= 40, query
