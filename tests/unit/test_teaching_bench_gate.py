import pytest

from tests.bench.test_teaching_bench import check_query_budget


@pytest.mark.parametrize(
    "change",
    [
        {"samples": 119},
        {"errors": 1},
        {"p95_ms": 300.01},
        {"throughput": 39.99},
    ],
)
def test_gate_rejects_failed_query_budget(change):
    with pytest.raises(AssertionError):
        check_query_budget(summary(change))


def test_fast_sql_cannot_mask_slow_list_api():
    result = summary({"p95_ms": 350})
    sql = {"samples": 120, "errors": 0, "p95_ms": 5, "throughput": 100}
    result["rows"].insert(0, (10, "query_sql", sql))

    with pytest.raises(AssertionError):
        check_query_budget(result)


def test_gate_accepts_budget_boundaries():
    check_query_budget(summary({}))


def summary(change):
    row = {"samples": 120, "errors": 0, "p95_ms": 300, "throughput": 40, **change}
    return {
        "levels": [1, 4, 10],
        "samples": 12,
        "quizzes_per_class": 1000,
        "rows": [(10, "query", row)],
    }
