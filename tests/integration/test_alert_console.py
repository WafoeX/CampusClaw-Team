"""真实 HTTPS、证书校验和本机进程生命周期。"""

import json
import os
import socket
import ssl
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from http.client import HTTPSConnection
from pathlib import Path

import pytest

from scripts.alert_console.__main__ import initialize, load, own_pid, probe, start, stop
from scripts.deliver_skill_alerts import deliver, notifications


def free_port():
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        return server.getsockname()[1]


def test_AC_N02_AC_B01_real_browser_four_states_and_widths():
    root = Path(__file__).resolve().parents[2]
    result = subprocess.run(
        [sys.executable, str(root / "tests/browser/run_alert_console.py")],
        cwd=root,
        env={
            **os.environ,
            "ALERT_BROWSER_ARTIFACTS": str(root / "reports/alert-console-browser"),
        },
        capture_output=True,
        text=True,
        timeout=1200,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "ALERT_CONSOLE_BROWSER_OK" in result.stdout


def test_AC_N03_real_tls_start_stop_and_persistent_receipt(tmp_path):
    directory = tmp_path / "console"
    port = free_port()
    initialize(directory, port, "合成运维负责人")
    values, config = load(directory)
    saved = (directory / "config.json").read_bytes()
    initialize(directory, port, "不得覆盖原负责人")
    assert (directory / "config.json").read_bytes() == saved
    assert directory.stat().st_mode & 0o777 == 0o700
    for name in ("config.json", "server.key", "server.pem"):
        assert (directory / name).stat().st_mode & 0o777 == 0o600
    context = ssl.create_default_context(cafile=directory / "server.pem")

    def connection(*args, **kwargs):
        return HTTPSConnection(*args, context=context, **kwargs)

    now = datetime.now(UTC)
    events = notifications(
        {
            "version": "d" * 40,
            "transitions": [
                {
                    "skill_id": "00000000-0000-0000-0000-000000000001",
                    "state": state,
                    "at": (now - timedelta(seconds=3 - index)).isoformat(),
                }
                for index, state in enumerate(("firing", "normal"))
            ],
        },
        config.origin,
    )
    try:
        start(directory, values, config)
        assert probe(directory, config) and own_pid(directory)
        start(directory, values, config)  # 启动重跑不另起重复服务。
        another = tmp_path / "another"
        initialize(another, port, "另一隔离实例")
        other_values, other_config = load(another)
        assert not probe(another, other_config)
        # 同类服务占用了端口，也不得将其探针成功当成本实例启动成功。
        try:
            with pytest.raises(ValueError, match="未就绪"):
                start(another, other_values, other_config)
        finally:
            stop(another)
        assert probe(directory, config)
        untrusted = HTTPSConnection("localhost", port, timeout=3)
        with pytest.raises(ssl.SSLCertVerificationError):
            untrusted.request("GET", "/health")
        untrusted.close()
        for host in ("localhost", "127.0.0.1"):
            client = HTTPSConnection(host, port, context=context, timeout=3)
            client.request("GET", "/health")
            response = client.getresponse()
            assert (
                response.status == 200
                and json.loads(response.read())["status"] == "ready"
            )
            client.close()
        kwargs = {
            "destination": values["ALERT_RECEIVER_URL"],
            "token": config.receiver_token,
            "connection_factory": connection,
        }
        first = deliver(events, **kwargs)
        assert [row["status"] for row in first] == ["delivered", "delivered"]
        stop(directory)
        assert not probe(directory, config) and own_pid(directory) is None
        start(directory, values, config)
        assert deliver(events, **kwargs) == first
        assert len(json.loads((directory / "events.json").read_text())["events"]) == 2
        log = (directory / "service.log").read_text()
        assert config.receiver_token not in log and config.panel_password not in log
        assert config.receiver_token not in subprocess.check_output(
            ["ps", "-p", str(own_pid(directory)), "-o", "command="], text=True
        )
    finally:
        stop(directory)
    assert own_pid(directory) is None
