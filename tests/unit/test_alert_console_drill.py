"""L10-N05/F05、AC-B01：真实日志衔接不得漏掉零积压或重复累计。"""

import json
from datetime import UTC, datetime

import pytest

from scripts.alert_console.service import Samples, project_sample
from tests.drills.console_bridge import append_snapshot


def test_AC_B01_empty_backlog_is_measured_zero():
    now = datetime(2026, 12, 1, tzinfo=UTC)
    row = {
        "version": "a" * 40,
        "module": "teaching_backlog",
        "ts": now.isoformat(),
        "states": {},
    }
    assert project_sample(row, now)["states"] == {"pending": 0}
    assert project_sample(row | {"states": {"running": 2}}, now)["states"] == {
        "pending": 0
    }
    for invalid in ([], None, 0, "", {"pending": -1}, {"pending": True}):
        assert project_sample(row | {"states": invalid}, now) is None
    assert (
        project_sample(
            {key: value for key, value in row.items() if key != "states"}, now
        )
        is None
    )


def test_L10_N05_L10_F05_append_only_complete_lines(tmp_path):
    tmp_path.chmod(0o700)
    now = datetime(2026, 12, 1, tzinfo=UTC)
    samples = Samples(tmp_path, lambda: now)
    path = tmp_path / "source.jsonl"
    line = (
        json.dumps(
            {
                "version": "a" * 40,
                "module": "http",
                "ts": now.isoformat(),
                "route": "/api/v1/example",
                "duration_ms": 13,
            }
        )
        + "\n"
    )
    append_snapshot(path, line + "{", samples)
    append_snapshot(path, line, samples)
    assert len(samples.read()) == 1 and path.read_text() == line
    append_snapshot(path, line * 2, samples)
    assert len(samples.read()) == 2
    for invalid in ("", line, line.replace("13", "14") * 2):
        with pytest.raises(ValueError, match="截短或替换"):
            append_snapshot(path, invalid, samples)
    assert len(samples.read()) == 2 and path.read_text() == line * 2
