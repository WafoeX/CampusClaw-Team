"""AC：去内容运维接收的授权、幂等、失败与恢复。"""

import json
import secrets
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from scripts.alert_console import storage
from scripts.alert_console.config import Config
from scripts.alert_console.contracts import identity
from scripts.alert_console.service import Samples, snapshot
from scripts.alert_console.web import COOKIE, create_app
from scripts.observability_dashboard import utc_label

VERSION = "a" * 40
SKILLS = [f"00000000-0000-0000-0000-{i:012d}" for i in range(1, 4)]


@pytest.fixture
def context(tmp_path):
    tmp_path.chmod(0o700)
    now = [datetime(2026, 12, 1, 1, 0, tzinfo=UTC)]
    config = Config(
        "https://localhost:9443",
        tmp_path,
        "合成负责人",
        secrets.token_urlsafe(48),
        secrets.token_urlsafe(48),
    )
    app = create_app(config, clock=lambda: now[0])
    return app, config, now


def event(config, now, **changes):
    row = {
        "version": VERSION,
        "skill_id": SKILLS[0],
        "at": utc_label(now - timedelta(seconds=1)),
        "state": "firing",
        "panel": config.origin,
        **changes,
    }
    return {"event_id": identity(row), **row}


def send(client, config, row, **options):
    return client.post(
        "/api/v1/alerts",
        base_url=config.origin,
        json=row,
        headers={
            "Authorization": "Bearer " + config.receiver_token,
            "Idempotency-Key": row["event_id"],
        },
        **options,
    )


def login(client, config):
    return client.post(
        "/api/v1/sessions",
        base_url=config.origin,
        json={"password": config.panel_password},
        headers={"Origin": config.origin, "X-CampusClaw-Request": "same-origin"},
    )


def get(client, config, path="/api/v1/dashboard"):
    return client.get(path, base_url=config.origin)


def test_AC_N01_concurrent_replay_survives_restart(context):
    app, config, now = context
    store = app.extensions["alert_store"]
    row = event(config, now[0])
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: store.accept(row), range(20)))
    assert sum(created for _, created in results) == 1
    assert len({json.dumps(receipt) for receipt, _ in results}) == 1
    original = results[0][0]
    now[0] += timedelta(seconds=3)
    restored = create_app(config, clock=lambda: now[0]).test_client()
    assert send(restored, config, row).json == original
    resolved = event(config, now[0], state="resolved")
    assert send(restored, config, resolved).status_code == 201
    assert login(restored, config).status_code == 200
    data = get(restored, config).json["data"]
    assert data["active"] == 0 and data["total"] == 2
    assert [r["event"]["state"] for r in data["events"]] == ["resolved", "firing"]


@pytest.mark.parametrize(
    "changes",
    [
        {"extra": "secret"},
        {"at": "no"},
        {"at": "2026-12-01T01:00:01Z"},
        {"skill_id": "no"},
        {"version": "main"},
        {"state": "normal"},
        {"panel": "https://other.test"},
        {"version": 1},
    ],
)
def test_AC_F01_invalid_input_has_no_write(context, changes):
    app, config, now = context
    row = {**event(config, now[0]), **changes}
    response = send(app.test_client(), config, row)
    assert (response.status_code, response.json["code"]) == (400, 1000)
    assert app.extensions["alert_store"].list() == []


def test_AC_F01_conflict_key_duplicate_fields_and_size(context):
    app, config, now = context
    client = app.test_client()
    row = event(config, now[0])
    first = send(client, config, row)
    conflict = send(client, config, {**row, "state": "resolved"})
    assert (conflict.status_code, conflict.json["code"]) == (409, 1400)
    headers = {
        "Authorization": "Bearer " + config.receiver_token,
        "Idempotency-Key": "bad",
        "Content-Type": "application/json",
    }
    assert (
        client.post(
            "/api/v1/alerts", base_url=config.origin, json=row, headers=headers
        ).status_code
        == 400
    )
    headers["Idempotency-Key"] = row["event_id"]
    assert (
        client.post(
            "/api/v1/alerts",
            base_url=config.origin,
            data='{"a":1,"a":2}',
            headers=headers,
        ).status_code
        == 400
    )
    response = client.post(
        "/api/v1/alerts", base_url=config.origin, data="x" * 8193, headers=headers
    )
    assert (response.status_code, response.json["code"]) == (413, 1000)
    assert app.extensions["alert_store"].list() == [
        {"event": row, "receipt": first.json}
    ]


def test_AC_F02_credentials_cannot_cross_roles(context):
    app, config, now = context
    client = app.test_client()
    row = event(config, now[0])
    malformed = client.post(
        "/api/v1/sessions",
        base_url=config.origin,
        json={"password": "\ud800"},
        headers={"Origin": config.origin, "X-CampusClaw-Request": "same-origin"},
    )
    assert (malformed.status_code, malformed.json["code"]) == (401, 1101)
    for authorization in ("", "Bearer wrong", "Bearer " + config.panel_password):
        response = client.post(
            "/api/v1/alerts",
            base_url=config.origin,
            json=row,
            headers={"Authorization": authorization},
        )
        assert (response.status_code, response.json["code"]) == (401, 1100)
    assert (
        client.get(
            "/api/v1/dashboard",
            base_url=config.origin,
            headers={"Authorization": "Bearer " + config.receiver_token},
        ).status_code
        == 401
    )
    assert login(client, config).status_code == 200
    assert (
        client.post("/api/v1/alerts", base_url=config.origin, json=row).status_code
        == 401
    )
    assert app.extensions["alert_store"].list() == []
    rendered = get(client, config, "/").data + get(client, config).data
    assert (
        config.receiver_token.encode() not in rendered
        and config.panel_password.encode() not in rendered
    )


def test_AC_F03_unknown_paths_methods_and_http(context):
    app, config, _ = context
    client = app.test_client()
    for path, status, code in (("/absent", 404, 1300), ("/api/v1/alerts", 405, 1000)):
        response = get(client, config, path)
        assert (response.status_code, response.json["code"]) == (status, code)
    assert client.get("/api/v1/dashboard").status_code == 403
    assert client.get("/", base_url="https://evil.test").status_code == 400


def test_AC_F04_atomic_failure_corruption_and_recovery(context, monkeypatch):
    app, config, now = context
    client, store = app.test_client(), app.extensions["alert_store"]
    original = storage.os.replace

    def fail(*args):
        raise OSError("synthetic sensitive detail")

    monkeypatch.setattr(storage.os, "replace", fail)
    response = send(client, config, event(config, now[0]))
    assert (response.status_code, response.json["code"]) == (503, 1500)
    assert b"sensitive" not in response.data and not store.path.exists()
    assert get(client, config, "/health").status_code == 503
    assert get(client, config, "/live").status_code == 200
    monkeypatch.setattr(storage.os, "replace", original)
    row = event(config, now[0])
    assert send(client, config, row).status_code == 201
    saved = store.path.read_bytes()
    store.path.write_text('{"schema":7,"events":{}}')
    assert send(client, config, row).status_code == 503
    assert get(client, config, "/health").status_code == 503
    store.path.write_bytes(saved)
    assert send(client, config, row).status_code == 200
    assert get(client, config, "/health").status_code == 200
    assert len(store.list()) == 1 and list(config.directory.glob(".pending-*")) == []


def test_AC_F05_sessions_sources_expiry_and_budgets(context):
    app, config, now = context
    client = app.test_client()
    assert (
        client.post(
            "/api/v1/sessions",
            base_url=config.origin,
            json={"password": config.panel_password},
        ).status_code
        == 403
    )
    first = login(client, config)
    cookie = first.headers["Set-Cookie"]
    assert all(
        value in cookie for value in ("Secure", "HttpOnly", "SameSite=Strict", "Path=/")
    )
    old = client.get_cookie(COOKIE).value
    assert login(client, config).status_code == 200
    client.set_cookie(COOKIE, old)
    assert get(client, config).status_code == 401
    login(client, config)
    assert (
        client.delete("/api/v1/sessions/current", base_url=config.origin).status_code
        == 403
    )
    now[0] += timedelta(hours=8)
    assert get(client, config).status_code == 401
    login(client, config)
    current = client.get_cookie(COOKIE).value
    assert (
        client.delete(
            "/api/v1/sessions/current",
            base_url=config.origin,
            headers={"Origin": config.origin, "X-CampusClaw-Request": "same-origin"},
        ).status_code
        == 200
    )
    client.set_cookie(COOKIE, current)
    assert get(client, config).status_code == 401
    for _ in range(7):
        response = login(client, config)
    assert (
        response.status_code,
        response.json["code"],
        response.headers["Retry-After"],
    ) == (429, 1600, "60")
    row = event(config, now[0])
    for _ in range(61):
        response = send(client, config, row)
    assert (
        response.status_code == 429 and len(app.extensions["alert_store"].list()) == 1
    )


def test_AC_N02_AC_B01_three_skill_counts_projection_and_empty(context):
    app, config, now = context
    store, samples = app.extensions["alert_store"], app.extensions["alert_samples"]
    empty = snapshot(store, samples, config)
    assert empty["version"] is None and empty["sampled_at"] is None
    lines = []
    stamp = utc_label(now[0] - timedelta(minutes=1))
    for index, skill in enumerate(SKILLS):
        for count in range(20 + index):
            lines.append(
                json.dumps(
                    {
                        "module": "skill_execution",
                        "version": VERSION,
                        "skill_id": skill,
                        "status": "failed" if count == 0 else "succeeded",
                        "completed_at": stamp,
                        "prompt": "PRIVATE SENTINEL",
                    }
                )
            )
    lines += [
        json.dumps(
            {
                "module": "http",
                "version": VERSION,
                "ts": stamp,
                "route": "/api/v1/PRIVATE SENTINEL",
                "duration_ms": value,
            }
        )
        for value in range(1, 101)
    ]
    lines.append(
        json.dumps(
            {
                "module": "teaching_backlog",
                "version": VERSION,
                "ts": stamp,
                "states": {"pending": 7},
                "password": "PRIVATE SENTINEL",
            }
        )
    )
    assert samples.ingest(lines) == {"accepted": 164, "rejected": 0}
    assert "PRIVATE SENTINEL" not in samples.path.read_text()
    result = snapshot(store, samples, config)["metrics"]["windows"][-1]
    assert result["api_p95_ms"] == 95 and result["pending"] == 7
    for index, skill in enumerate(SKILLS):
        assert result["skills"][skill] == {
            "calls": 20 + index,
            "failed": 1,
            "interrupted": 0,
            "error_percent": 100 / (20 + index),
        }
    client = app.test_client()
    login(client, config)
    assert (
        get(client, config, "/api/v1/dashboard?version=" + "b" * 40).status_code == 404
    )
    assert get(client, config, "/api/v1/dashboard?unknown=1").status_code == 400
    assert get(client, config, "/api/v1/dashboard?state=wrong").status_code == 400
    now[0] += timedelta(days=15)
    assert samples.read() == [] and samples.path.read_bytes() == b""


def test_AC_B02_retention_capacity_and_restored_copy(context, monkeypatch):
    app, config, now = context
    store = app.extensions["alert_store"]
    first = event(config, now[0])
    store.accept(first)
    backup = store.path.read_bytes()
    now[0] += timedelta(days=89)
    second = event(config, now[0], skill_id=SKILLS[1])
    saved, _ = store.accept(second)
    monkeypatch.setattr(storage, "MAX_EVENTS", 2)
    with pytest.raises(storage.Capacity):
        store.accept(event(config, now[0], skill_id=SKILLS[2]))
    assert len(store.list()) == 2
    now[0] += timedelta(days=1)
    assert store.list() == [{"event": second, "receipt": saved}]
    store.path.write_bytes(backup)
    assert store.list() == [] and json.loads(store.path.read_text())["events"] == {}
    sample = {
        "version": VERSION,
        "module": "skill_execution",
        "skill_id": SKILLS[0],
        "status": "failed",
        "completed_at": utc_label(now[0]),
    }
    from scripts.alert_console import service

    monkeypatch.setattr(service, "MAX_SAMPLES_BYTES", 1024)
    samples = Samples(config.directory, lambda: now[0])
    samples.ingest([json.dumps(sample)] * 2000)
    assert 0 < samples.path.stat().st_size <= 1024


def test_AC_F06_configuration_rejects_missing_secret_permissions_and_duplicates(
    context,
):
    _, config, _ = context
    env = {
        "ALERT_PANEL_URL": config.origin,
        "ALERT_DATA_DIR": str(config.directory),
        "ALERT_OWNER": config.owner,
        "ALERT_RECEIVER_TOKEN": config.receiver_token,
        "ALERT_PANEL_PASSWORD": config.panel_password,
    }
    assert Config.from_env(env) == config
    for key in env:
        with pytest.raises(ValueError, match="配置缺失或无效"):
            Config.from_env({k: v for k, v in env.items() if k != key})
    for key, value in (
        ("ALERT_PANEL_PASSWORD", config.receiver_token),
        ("ALERT_PANEL_URL", "http://localhost:9443"),
        ("ALERT_PANEL_URL", "https://example.com:9443"),
        ("ALERT_RECEIVER_TOKEN", "short"),
    ):
        with pytest.raises(ValueError):
            Config.from_env({**env, key: value})
    Path(config.directory).chmod(0o755)
    with pytest.raises(ValueError):
        Config.from_env(env)
