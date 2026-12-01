"""输入契约、最小日志投影与观测快照。"""

import json
import math
from datetime import timedelta
from uuid import UUID

from scripts.alert_console.config import private_path
from scripts.alert_console.contracts import HEX40
from scripts.alert_console.storage import atomic_write, locked
from scripts.observability_dashboard import SKILL_RESULTS, summarize, utc, utc_label

MAX_SAMPLES_BYTES = 4 * 1024 * 1024


def project_sample(row, now):
    """丢弃正文、身份、原始 URL 等一切非指标字段。"""
    if not isinstance(row, dict) or not isinstance(row.get("version"), str):
        return None
    if not HEX40.fullmatch(row["version"]):
        return None
    module = row.get("module")
    field = "completed_at" if module == "skill_execution" else "ts"
    try:
        stamp = utc(row.get(field))
        if not now - timedelta(days=14) < stamp <= now:
            return None
        result = {"version": row["version"], "module": module, field: utc_label(stamp)}
        if module == "skill_execution":
            result.update(skill_id=str(UUID(row["skill_id"])), status=row["status"])
            if result["status"] not in SKILL_RESULTS:
                return None
        elif module == "http":
            duration = row["duration_ms"]
            if (
                type(duration) not in (int, float)
                or not math.isfinite(duration)
                or duration < 0
            ):
                return None
            if not isinstance(row.get("route"), str) or not row["route"].startswith(
                "/api/v1/"
            ):
                return None
            # 聚合只需判定为业务 API，不保留路径中的任何潜在资源标识。
            result.update(route="/api/v1/", duration_ms=duration)
        elif module == "teaching_backlog":
            states = row["states"]
            if not isinstance(states, dict):
                return None
            # 仓储按已有状态分组，空表或仅有其他状态表示 pending 为零。
            pending = states.get("pending", 0)
            if type(pending) is not int or not 0 <= pending <= 10**9:
                return None
            result["states"] = {"pending": pending}
        else:
            return None
        return result
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


class Samples:
    def __init__(self, directory, clock):
        self.directory, self.clock = directory, clock
        self.path = directory / "samples.jsonl"

    def _read(self):
        if not self.path.exists():
            return []
        private_path(self.path)
        if self.path.stat().st_size > MAX_SAMPLES_BYTES:
            raise ValueError("采样文件超限")
        values = []
        for line in self.path.read_text().splitlines():
            row = project_sample(json.loads(line), self.clock())
            if row:
                values.append(row)
        return values

    def _write(self, rows):
        rows = sorted(rows, key=lambda row: row.get("completed_at", row.get("ts")))
        lines, size = [], 0
        for row in reversed(rows):
            line = (
                json.dumps(row, sort_keys=True, separators=(",", ":")).encode() + b"\n"
            )
            if size + len(line) > MAX_SAMPLES_BYTES:
                break
            lines.append(line)
            size += len(line)
        content = b"".join(reversed(lines))
        if not self.path.exists() or self.path.read_bytes() != content:
            atomic_write(self.path, content)

    def read(self):
        with locked(self.directory, ".samples.lock"):
            rows = self._read()
            self._write(rows)  # 恢复旧副本后，同样先删除到期数据。
            return rows

    def ingest(self, lines):
        # 有界分批；重复日志行本身可能是真实多次调用，不按内容去重。
        accepted = rejected = 0
        batch = []
        for line in lines:
            try:
                row = (
                    project_sample(json.loads(line), self.clock())
                    if len(line) <= 8192
                    else None
                )
            except (ValueError, RecursionError):
                row = None
            if row:
                batch.append(row)
                accepted += 1
            else:
                rejected += 1
            if len(batch) == 500:
                self.append(batch)
                batch = []
        if batch:
            self.append(batch)
        return {"accepted": accepted, "rejected": rejected}

    def append(self, batch):
        with locked(self.directory, ".samples.lock"):
            self._write([*self._read(), *batch])


def snapshot(store, samples, config, *, version=None, state=None):
    events, rows = store.list(), samples.read()
    versions = sorted(
        {row["event"]["version"] for row in events} | {row["version"] for row in rows}
    )
    if version is not None and (
        not HEX40.fullmatch(version) or version not in versions
    ):
        raise ValueError("候选不存在")
    if state not in {None, "firing", "resolved"}:
        raise ValueError("状态无效")
    latest = sorted(
        events,
        key=lambda row: (row["event"]["at"], row["event"]["event_id"]),
        reverse=True,
    )
    version = version or (
        latest[0]["event"]["version"]
        if latest
        else rows[-1]["version"]
        if rows
        else None
    )
    selected = [row for row in latest if row["event"]["version"] == version]
    current = {}
    for row in selected:
        current.setdefault(row["event"]["skill_id"], row["event"]["state"])
    selected_rows = [row for row in rows if row["version"] == version]
    skills = sorted(
        {row["skill_id"] for row in selected_rows if row["module"] == "skill_execution"}
    )[:100]
    now = store.clock()
    report = summarize(
        [json.dumps(row) for row in selected_rows],
        version=version,
        skills=skills or ["未采样"],
        start=now - timedelta(hours=1),
        end=now,
    )
    return {
        "owner": config.owner,
        "versions": versions,
        "version": version,
        "now": utc_label(now),
        "sampled_at": max(
            (row.get("completed_at", row.get("ts")) for row in selected_rows),
            default=None,
        ),
        "active": sum(value == "firing" for value in current.values()),
        "total": len(selected),
        "metrics": report,
        "events": [
            row for row in selected if state is None or row["event"]["state"] == state
        ][:100],
    }
