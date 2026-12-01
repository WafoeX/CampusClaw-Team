"""管理本机告警服务；秘密只从私有文件注入环境，不打印。"""

import argparse
import json
import os
import secrets
import signal
import ssl
import subprocess
import sys
import time
from datetime import UTC, datetime
from http.client import HTTPSConnection
from pathlib import Path
from urllib.parse import urlsplit

from scripts.alert_console.config import Config, private_path
from scripts.alert_console.service import Samples
from scripts.alert_console.storage import atomic_write, locked

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DIRECTORY = ROOT / "runtime/alerts"


def initialize(directory, port, owner):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    private_path(directory, directory=True)
    with locked(directory, ".config.lock"):
        path = directory / "config.json"
        if path.exists():
            load(directory)
            return
        key, cert = directory / "server.key", directory / "server.pem"
        if key.exists() or cert.exists():
            raise ValueError("已有证书但配置不完整，请检查目录后重试")
        # umask 在 CLI 单线程初始化时生效；证书与私钥不进入终端输出。
        previous = os.umask(0o077)
        try:
            subprocess.run(
                [
                    "openssl",
                    "req",
                    "-x509",
                    "-newkey",
                    "rsa:2048",
                    "-nodes",
                    "-days",
                    "365",
                    "-subj",
                    "/CN=localhost",
                    "-addext",
                    "subjectAltName=DNS:localhost,IP:127.0.0.1",
                    "-addext",
                    "extendedKeyUsage=serverAuth",
                    "-keyout",
                    str(key),
                    "-out",
                    str(cert),
                ],
                check=True,
                capture_output=True,
                timeout=30,
            )
        finally:
            os.umask(previous)
        origin = f"https://localhost:{port}"
        values = {
            "ALERT_OWNER": owner,
            "ALERT_PANEL_URL": origin,
            "ALERT_RECEIVER_URL": origin + "/api/v1/alerts",
            "ALERT_RECEIVER_TOKEN": secrets.token_urlsafe(48),
            "ALERT_PANEL_PASSWORD": secrets.token_urlsafe(48),
            "ALERT_DATA_DIR": str(directory),
            "SSL_CERT_FILE": str(cert),
        }
        Config.from_env(values)
        atomic_write(
            path, json.dumps(values, ensure_ascii=False, indent=2).encode() + b"\n"
        )


def load(directory):
    private_path(directory, directory=True)
    path = private_path(directory / "config.json")
    values = json.loads(path.read_text())
    config = Config.from_env(values)
    if config.directory.resolve() != directory.resolve():
        raise ValueError("配置与运行目录不一致")
    if values.get("ALERT_RECEIVER_URL") != config.origin + "/api/v1/alerts":
        raise ValueError("收件地址配置不一致")
    for name in ("server.pem", "server.key"):
        private_path(directory / name)
    if values.get("SSL_CERT_FILE") != str(directory / "server.pem"):
        raise ValueError("证书配置不一致")
    return values, config


def probe(directory, config):
    parts = urlsplit(config.origin)
    connection = HTTPSConnection(
        parts.hostname,
        parts.port,
        timeout=2,
        context=ssl.create_default_context(cafile=directory / "server.pem"),
    )
    try:
        connection.request("GET", "/health")
        response = connection.getresponse()
        data = json.loads(response.read(4096))
        return (
            response.status == 200
            and data.get("service") == "campusclaw-alert-console"
            and data.get("status") == "ready"
            and data.get("instance") == config.instance
        )
    except (OSError, ValueError):
        return False
    finally:
        connection.close()


def own_pid(directory):
    path = directory / "server.pid"
    if not path.exists():
        return None
    private_path(path)
    pid = int(path.read_text().strip())
    if pid <= 1:
        raise ValueError("进程标识无效")
    command = subprocess.run(
        ["ps", "-p", str(pid), "-o", "command="],
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    if not command:
        return None
    # 不按端口杀进程；仅操作携带本私有 pid 路径的 Gunicorn 主进程。
    if "gunicorn" not in command or str(path) not in command:
        raise ValueError("进程身份不符，未执行停止")
    return pid


def start(directory, values, config):
    with locked(directory, ".process.lock"):
        if own_pid(directory):
            if not probe(directory, config):
                raise ValueError("服务进程存在但未就绪，请检查本机服务日志")
            return
        port = urlsplit(config.origin).port
        environment = {**os.environ, **values}
        subprocess.run(
            [
                sys.executable,
                "-m",
                "gunicorn",
                "scripts.alert_console.web:create_app()",
                "--chdir",
                str(ROOT),
                "--bind",
                f"127.0.0.1:{port}",
                "--certfile",
                str(directory / "server.pem"),
                "--keyfile",
                str(directory / "server.key"),
                "--workers",
                "1",
                "--threads",
                "4",
                "--timeout",
                "15",
                "--graceful-timeout",
                "15",
                "--pid",
                str(directory / "server.pid"),
                "--error-logfile",
                str(directory / "service.log"),
                "--access-logfile",
                "/dev/null",
                "--umask",
                "0077",
                "--daemon",
                "--no-control-socket",
            ],
            env=environment,
            umask=0o077,
            check=True,
            capture_output=True,
            timeout=20,
        )
        for _ in range(50):
            pid_path = directory / "server.pid"
            if pid_path.exists():
                pid_path.chmod(0o600)
            if probe(directory, config) and own_pid(directory):
                return
            time.sleep(0.1)
        raise ValueError("服务未就绪，请检查本机 service.log")


def stop(directory):
    with locked(directory, ".process.lock"):
        pid = own_pid(directory)
        if pid:
            os.kill(pid, signal.SIGTERM)
            for _ in range(180):
                if own_pid(directory) is None:
                    return
                time.sleep(0.1)
            raise ValueError("服务仍在排空请求，未强制结束")


def write_environment(values):
    path = ROOT / ".env"
    previous = path.read_text() if path.exists() else ""
    if path.exists():
        private_path(path)
    # 仅写告警发送器所需键，不覆盖其他业务配置，不持久面板会话。
    selected = {
        key: values[key]
        for key in ("ALERT_RECEIVER_URL", "ALERT_RECEIVER_TOKEN", "ALERT_PANEL_URL")
    }
    lines = [
        line for line in previous.splitlines() if line.split("=", 1)[0] not in selected
    ]
    lines.extend(f"{key}={value}" for key, value in selected.items())
    atomic_write(path, ("\n".join(lines) + "\n").encode())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DEFAULT_DIRECTORY)
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init")
    init.add_argument("--port", type=int, default=9443)
    init.add_argument("--owner", default="用户本人（本会话确认）")
    init.add_argument("--write-env", action="store_true")
    for command in ("start", "stop", "status", "ingest", "send"):
        commands.add_parser(command)
    args = parser.parse_args(argv)
    directory = args.directory.resolve()
    try:
        if args.command == "init":
            if not 1024 <= args.port <= 65535:
                raise ValueError("端口须为 1024–65535")
            initialize(directory, args.port, args.owner)
        values, config = load(directory)
        if args.command == "init" and args.write_env:
            write_environment(values)
        if args.command == "start":
            start(directory, values, config)
        elif args.command == "stop":
            stop(directory)
        elif args.command == "ingest":
            # readline 有上限；超长原始行整体丢弃，避免截断后重新解析其尾部。
            def bounded_lines():
                while line := sys.stdin.readline(8193):
                    if not line.endswith("\n") and len(line) > 8192:
                        while tail := sys.stdin.readline(8193):
                            if tail.endswith("\n"):
                                break
                        yield ""
                    else:
                        yield line

            print(
                json.dumps(
                    Samples(directory, lambda: datetime.now(UTC)).ingest(
                        bounded_lines()
                    )
                )
            )
            return 0
        elif args.command == "send":
            from scripts.deliver_skill_alerts import deliver, notifications

            report = json.load(sys.stdin)
            events = notifications(report, config.origin)
            context = ssl.create_default_context(cafile=directory / "server.pem")
            records = deliver(
                events,
                destination=values["ALERT_RECEIVER_URL"],
                token=config.receiver_token,
                connection_factory=lambda *a, **kw: HTTPSConnection(
                    *a, context=context, **kw
                ),
            )
            print(json.dumps(records))
            return int(any(row["status"] != "delivered" for row in records))
        ready = probe(directory, config)
        print(
            json.dumps(
                {
                    "command": args.command,
                    "ready": ready,
                    "panel": config.origin,
                    "receiver": values["ALERT_RECEIVER_URL"],
                    "private_config": str(directory / "config.json"),
                },
                ensure_ascii=False,
            )
        )
        return int(args.command == "status" and not ready)
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        print(
            "告警服务操作失败；请核对私有配置、权限、端口和本机服务日志。",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
