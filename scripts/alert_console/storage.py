"""去内容运维事件的锁定、原子持久与到期清理。"""

import fcntl
import json
import os
import tempfile
from contextlib import contextmanager
from datetime import timedelta

from scripts.alert_console.config import private_path
from scripts.observability_dashboard import utc, utc_label

MAX_EVENTS = 10000
MAX_STORE_BYTES = 16 * 1024 * 1024


class Conflict(ValueError):
    pass


class Capacity(ValueError):
    pass


def atomic_write(path, content):
    descriptor, name = tempfile.mkstemp(prefix=".pending-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if os.path.exists(name):
            os.unlink(name)


@contextmanager
def locked(directory, name):
    private_path(directory, directory=True)
    descriptor = os.open(
        directory / name, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600
    )
    try:
        private_path(directory / name)
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        yield
    finally:
        os.close(descriptor)


class Store:
    def __init__(self, directory, clock):
        self.directory = directory
        self.path = directory / "events.json"
        self.clock = clock

    def _read(self):
        if not self.path.exists():
            return {}
        private_path(self.path)
        if self.path.stat().st_size > MAX_STORE_BYTES:
            raise ValueError("存储超限")
        data = json.loads(self.path.read_text())
        if not isinstance(data, dict) or set(data) != {"schema", "events"}:
            raise ValueError("无效存储")
        if data["schema"] != 1 or not isinstance(data["events"], dict):
            raise ValueError("未知存储版本")
        # 恢复文件必须仍满足完整事件与首次回执约束；不把损坏数据当空集。
        from scripts.alert_console.contracts import validate_event

        for identity, record in data["events"].items():
            if not isinstance(record, dict) or set(record) != {"event", "receipt"}:
                raise ValueError("无效事件记录")
            event, receipt = record["event"], record["receipt"]
            validate_event(event, identity)
            if (
                not isinstance(receipt, dict)
                or set(receipt) != {"event_id", "delivered", "received_at"}
                or receipt["event_id"] != identity
                or receipt["delivered"] is not True
                or utc(receipt["received_at"]) < utc(event["at"])
            ):
                raise ValueError("无效回执")
        return data["events"]

    def _write(self, events):
        content = json.dumps(
            {"schema": 1, "events": events}, separators=(",", ":")
        ).encode()
        if len(content) > MAX_STORE_BYTES:
            raise Capacity("存储容量不足")
        atomic_write(self.path, content)

    def _prune(self, events):
        cutoff = self.clock() - timedelta(days=90)
        return {
            key: row
            for key, row in events.items()
            if utc(row["receipt"]["received_at"]) > cutoff
        }

    def list(self):
        with locked(self.directory, ".events.lock"):
            previous = self._read()
            events = self._prune(previous)
            if events != previous or not self.path.exists():
                self._write(events)
            return list(events.values())

    def accept(self, event):
        with locked(self.directory, ".events.lock"):
            events = self._prune(self._read())
            previous = events.get(event["event_id"])
            if previous:
                if previous["event"] != event:
                    raise Conflict("事件内容冲突")
                return previous["receipt"], False
            from scripts.alert_console.contracts import validate_event

            validate_event(event, event["event_id"])
            if len(events) >= MAX_EVENTS:
                raise Capacity("事件容量不足")
            receipt = {
                "event_id": event["event_id"],
                "delivered": True,
                "received_at": utc_label(self.clock()),
            }
            events[event["event_id"]] = {"event": event, "receipt": receipt}
            self._write(events)
            return receipt, True
