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


@pytest.mark.parametrize(
    "plan",
    [
        {"access_type": "ALL", "key": None},
        {"access_type": "index"},
        {"key": None},
        {"filesort": True},
    ],
)
def test_fast_list_still_requires_an_indexed_page_lookup(plan):
    result = summary({})
    result["explain"].update(plan)
    with pytest.raises(AssertionError):
        check_query_budget(result)


@pytest.mark.parametrize("change", ["missing", "duplicate", "short", "errors"])
def test_each_concurrency_level_requires_one_complete_api_sample(change):
    result = summary({})
    first = result["rows"][0]
    if change == "missing":
        result["rows"].pop(0)
    elif change == "duplicate":
        result["rows"].append(first)
    elif change == "short":
        first[2]["samples"] = 119
    else:
        first[2]["errors"] = 1
    with pytest.raises(AssertionError):
        check_query_budget(result)


def summary(change):
    row = {"samples": 120, "errors": 0, "p95_ms": 300, "throughput": 40}
    return {
        "levels": [1, 4, 10],
        "samples": 12,
        "quizzes_per_class": 1000,
        "explain": {
            "access_type": "ref",
            "key": "ix_quizzes_class_created_id",
            "filesort": False,
        },
        "rows": [
            (1, "query", row.copy()),
            (4, "query", row.copy()),
            (10, "query", {**row, **change}),
        ],
    }
