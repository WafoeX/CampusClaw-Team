"""隔离 HTTPS 运维面板的真实 Chromium 回归；不接触正式告警目录。"""

import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.alert_console.__main__ import initialize, load, start, stop  # noqa: E402
from scripts.alert_console.service import Samples  # noqa: E402
from scripts.alert_console.storage import Store  # noqa: E402
from scripts.deliver_skill_alerts import notifications  # noqa: E402
from scripts.dependency_sources import mirrored_image, resolve_test_mirror  # noqa: E402
from tests.browser.run_teaching import NODE_IMAGE  # noqa: E402
from tests.integration.test_alert_console import free_port  # noqa: E402


def run():
    with tempfile.TemporaryDirectory(prefix="campusclaw-alert-browser-") as name:
        root = Path(name)
        directory, fixture = root / "console", root / "fixture"
        fixture.mkdir(mode=0o700)
        initialize(directory, free_port(), "合成运维负责人")
        values, config = load(directory)
        now = datetime.now(UTC)
        skills = [f"00000000-0000-0000-0000-{index:012d}" for index in range(1, 4)]
        version = "e" * 40
        store = Store(fixture, lambda: now)
        for event in notifications(
            {
                "version": version,
                "transitions": [
                    {
                        "skill_id": skills[0],
                        "state": "firing",
                        "at": (now - timedelta(seconds=4)).isoformat(),
                    },
                    {
                        "skill_id": skills[0],
                        "state": "normal",
                        "at": (now - timedelta(seconds=2)).isoformat(),
                    },
                ],
            },
            config.origin,
        ):
            store.accept(event)
        rows = []
        for index, skill in enumerate(skills):
            for count in range(20 + index):
                rows.append(
                    {
                        "version": version,
                        "module": "skill_execution",
                        "skill_id": skill,
                        "status": "failed" if count == 0 else "succeeded",
                        "completed_at": (now - timedelta(seconds=30)).isoformat(),
                        "prompt": "PRIVATE_SENTINEL_<script>alert(1)</script>",
                    }
                )
        rows.extend(
            {
                "version": version,
                "module": "http",
                "route": "/api/v1/sessions",
                "duration_ms": n,
                "ts": (now - timedelta(seconds=30)).isoformat(),
            }
            for n in range(1, 101)
        )
        rows.append(
            {
                "version": version,
                "module": "teaching_backlog",
                "states": {"pending": 7},
                "ts": (now - timedelta(seconds=30)).isoformat(),
            }
        )
        Samples(fixture, lambda: now).ingest(json.dumps(row) for row in rows)
        # 只在一次性测试浏览器中信任该隔离证书的公钥，不关闭全局 TLS 校验。
        public = subprocess.check_output(
            [
                "openssl",
                "x509",
                "-in",
                str(directory / "server.pem"),
                "-pubkey",
                "-noout",
            ]
        )
        der = subprocess.run(
            ["openssl", "pkey", "-pubin", "-outform", "DER"],
            input=public,
            check=True,
            capture_output=True,
        ).stdout
        pin = base64.b64encode(hashlib.sha256(der).digest()).decode()
        # Linux 始终使用仓库已有镜像，避免 CI 预装的浏览器启动包装差异。
        executable = (
            shutil.which("chromium") or shutil.which("google-chrome")
            if sys.platform != "linux"
            else None
        )
        mac = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
        executable = executable or (str(mac) if mac.is_file() else None)
        browser = None
        artifacts = None
        container = "campusclaw-alert-browser-" + root.name.rsplit("-", 1)[-1]
        try:
            start(directory, values, config)
            profile = root / "profile"
            arguments = [
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-background-networking",
                "--remote-debugging-port=0",
                f"--user-data-dir={profile}",
                f"--ignore-certificate-errors-spki-list={pin}",
                "about:blank",
            ]
            environment = {
                **os.environ,
                "ALERT_TEST_PANEL_PASSWORD": config.panel_password,
            }
            # 宿主 UID 在容器中不一定有 passwd/home；Crashpad 仍需可写配置目录。
            # 仅传给本次浏览器子进程，不读写开发者的浏览器配置或缓存。
            for key, name in (
                ("XDG_CONFIG_HOME", "browser-config"),
                ("XDG_CACHE_HOME", "browser-cache"),
            ):
                location = root / name
                location.mkdir(mode=0o700)
                environment[key] = str(location)
            artifacts = Path(
                os.environ.get("ALERT_BROWSER_ARTIFACTS", root / "screenshots")
            ).resolve()
            artifacts.mkdir(parents=True, exist_ok=True)
            if executable:
                with (artifacts / "browser.log").open("w") as browser_log:
                    browser = subprocess.Popen(
                        [executable, *arguments],
                        stdout=browser_log,
                        stderr=browser_log,
                        env=environment,
                    )
                for _ in range(100):
                    if (profile / "DevToolsActivePort").exists():
                        break
                    if browser.poll() is not None:
                        raise RuntimeError("隔离浏览器提前退出，检查browser.log")
                    time.sleep(0.1)
                command = [
                    "node",
                    str(ROOT / "tests/browser/alert_console.mjs"),
                    config.origin,
                    str(root),
                    str(artifacts),
                ]
            else:
                # 复用仓库已有浏览器镜像，host 网络只用于隔离测试。
                build = ["docker", "build", "-t", "campusclaw-teaching-browser:local"]
                mirror = resolve_test_mirror(os.environ)
                if mirror:
                    build.extend(
                        [
                            "--build-arg",
                            f"NODE_IMAGE={mirrored_image('browser', NODE_IMAGE, mirror)}",
                        ]
                    )
                subprocess.run(
                    [*build, str(ROOT / "tests/browser")],
                    check=True,
                    timeout=900,
                    stdout=subprocess.DEVNULL,
                )
                shell = 'chromium --headless --no-sandbox --disable-gpu --remote-debugging-port=0 --user-data-dir="$1/profile" --ignore-certificate-errors-spki-list="$2" about:blank >"$4/browser.log" 2>&1 &\nnode /workspace/tests/browser/alert_console.mjs "$3" "$1" "$4"'
                command = [
                    "docker",
                    "run",
                    "--rm",
                    "--name",
                    container,
                    "--user",
                    f"{os.getuid()}:{os.getgid()}",
                    "--network",
                    "host",
                    "-v",
                    f"{ROOT}:/workspace:ro",
                    "-v",
                    f"{root}:{root}",
                    "-v",
                    f"{artifacts}:{artifacts}",
                    "-e",
                    "ALERT_TEST_PANEL_PASSWORD",
                    "-e",
                    "XDG_CONFIG_HOME",
                    "-e",
                    "XDG_CACHE_HOME",
                    "--entrypoint",
                    "sh",
                    "campusclaw-teaching-browser:local",
                    "-c",
                    shell,
                    "alert-browser",
                    str(root),
                    pin,
                    config.origin,
                    str(artifacts),
                ]
            subprocess.run(command, env=environment, check=True, timeout=90)
        except (OSError, RuntimeError, subprocess.SubprocessError):
            # CI 失败时保留浏览器自身的原因，不能只剩 DevTools 等待超时。
            if artifacts and (artifacts / "browser.log").is_file():
                details = (artifacts / "browser.log").read_text(errors="replace")
                for secret in (config.panel_password, config.receiver_token):
                    details = details.replace(secret, "[已脱敏]")
                print("隔离浏览器失败日志：\n" + details[-8192:], file=sys.stderr)
            raise
        finally:
            if browser:
                browser.terminate()
                try:
                    browser.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    browser.kill()
                    browser.wait(timeout=5)
            elif not executable:
                subprocess.run(
                    ["docker", "rm", "-f", container], capture_output=True, check=False
                )
            stop(directory)


if __name__ == "__main__":
    run()
