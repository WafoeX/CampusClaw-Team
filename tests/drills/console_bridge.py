"""L10-N05/F05：显式把隔离演练日志接入获准的本机收件端。"""

import json
import ssl
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from http.client import HTTPSConnection
from urllib.parse import urlsplit

from scripts.alert_console.__main__ import DEFAULT_DIRECTORY, ROOT, load, probe
from scripts.alert_console.service import Samples
from scripts.deliver_skill_alerts import deliver
from scripts.observability_dashboard import utc
from scripts.watch_skill_alerts import watch

# 仅从隔离容器读取固定路径；私有配置和令牌不进入 Docker 参数或环境。
READ_SOURCE = """
import json
from pathlib import Path
folder = Path('/tmp/alert-drill')
metadata = folder / 'metadata.json'
source = folder / 'events.jsonl'
if metadata.exists():
    assert source.stat().st_size <= 2 * 1024 * 1024
    print(json.dumps({'metadata': json.loads(metadata.read_text()),
                      'source': source.read_text()}))
else:
    print('null')
"""


def append_snapshot(path, text, samples):
    """只导入尚未见过的完整行；截短或替换日志必须阻断。"""
    complete = text[: text.rfind("\n") + 1]
    previous = path.read_text() if path.exists() else ""
    if not complete.startswith(previous):
        raise ValueError("演练日志被截短或替换")
    tail = complete[len(previous) :]
    with path.open("a") as output:
        output.write(tail)
    samples.ingest(tail.splitlines())


def read_dashboard(config, values, trust, version):
    parts = urlsplit(config.origin)
    connection = HTTPSConnection(parts.hostname, parts.port, timeout=5, context=trust)
    headers = {
        "Origin": config.origin,
        "X-CampusClaw-Request": "same-origin",
        "Content-Type": "application/json",
    }
    try:
        connection.request(
            "POST",
            "/api/v1/sessions",
            json.dumps({"password": values["ALERT_PANEL_PASSWORD"]}),
            headers,
        )
        response = connection.getresponse()
        assert response.status == 200 and json.loads(response.read())["code"] == 0
        headers["Cookie"] = response.getheader("Set-Cookie").split(";", 1)[0]
        try:
            connection.request(
                "GET", "/api/v1/dashboard?version=" + version, headers=headers
            )
            response = connection.getresponse()
            assert response.status == 200
            body = json.loads(response.read())
            assert body["code"] == 0
            return body["data"]
        finally:
            connection.request("DELETE", "/api/v1/sessions/current", headers=headers)
            response = connection.getresponse()
            assert response.status == 200 and json.loads(response.read())["code"] == 0
    finally:
        connection.close()


def run_with_console(compose, execute, folder, version):
    values, config = load(DEFAULT_DIRECTORY)
    assert probe(DEFAULT_DIRECTORY, config), "获准的本机告警实例未就绪"
    trust = ssl.create_default_context(cafile=values["SSL_CERT_FILE"])
    samples = Samples(config.directory, lambda: datetime.now(UTC))
    source = folder / "console-events.jsonl"
    stopping = threading.Event()
    polls = []

    def capture():
        return json.loads(
            compose("exec", "-T", "app", "python", "-c", READ_SOURCE, timeout=15)
        )

    def send(events, **options):
        return deliver(
            events,
            **options,
            connection_factory=lambda host, port, timeout: HTTPSConnection(
                host, port, timeout=timeout, context=trust
            ),
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        execution = pool.submit(execute)
        try:
            deadline = time.monotonic() + 150
            while (captured := capture()) is None:
                if execution.done():
                    execution.result()
                    raise AssertionError("演练没有生成元数据")
                assert time.monotonic() < deadline, "等待演练启动超时"
                time.sleep(1)
            metadata = captured["metadata"]
            assert metadata["version"] == version and len(metadata["skills"]) == 3
            append_snapshot(source, captured["source"], samples)

            def mirror():
                while not stopping.wait(3):
                    captured = capture()
                    assert captured and captured["metadata"] == metadata
                    append_snapshot(source, captured["source"], samples)

            observer = pool.submit(mirror)

            def clock():
                if observer.done():
                    observer.result()
                    raise AssertionError("日志采集意外停止")
                return datetime.now(UTC)

            result = watch(
                source,
                version=version,
                skills=metadata["skills"],
                start=utc(metadata["start"]),
                until=utc(metadata["until"]),
                destination=values["ALERT_RECEIVER_URL"],
                panel=config.origin,
                token=values["ALERT_RECEIVER_TOKEN"],
                sender=send,
                clock=clock,
                emit=polls.append,
            )
            assert result == 0
            output = execution.result(timeout=180)
        finally:
            stopping.set()
        observer.result(timeout=20)
    dashboard = read_dashboard(config, values, trust, version)
    deliveries = [row for poll in polls for row in poll["deliveries"]]
    assert [row["state"] for row in deliveries] == ["firing", "resolved"]
    assert all(row["status"] == "delivered" for row in deliveries)
    ids = {row["event_id"] for row in deliveries}
    received = [row for row in dashboard["events"] if row["event"]["event_id"] in ids]
    assert len(received) == 2 and dashboard["active"] == 0
    assert all(row["event"]["panel"] == config.origin for row in received)
    windows = dashboard["metrics"]["windows"]
    totals = {
        skill: sum(window["skills"][skill]["calls"] for window in windows)
        for skill in metadata["skills"]
    }
    assert all(count > 0 for count in totals.values())
    assert any(window["api_p95_ms"] is not None for window in windows)
    assert any(window["pending"] is not None for window in windows)
    report = {
        "version": version,
        "owner": config.owner,
        "receiver": values["ALERT_RECEIVER_URL"],
        "panel": config.origin,
        "metadata": metadata,
        "watcher_exit": result,
        "deliveries": deliveries,
        "received": received,
        "skill_calls": totals,
        "dashboard": dashboard,
    }
    target = ROOT / "reports/observability"
    target.mkdir(parents=True, exist_ok=True)
    (target / "console-drill-report.json").write_text(
        json.dumps(report, ensure_ascii=False)
    )
    (target / "console-drill-watch.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in polls)
    )
    print(
        "ALERT_CONSOLE_DRILL "
        + json.dumps(
            {
                "version": version,
                "states": [row["state"] for row in deliveries],
                "skill_calls": totals,
            }
        )
    )
    return output
