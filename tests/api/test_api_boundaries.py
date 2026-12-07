import re
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from dataclasses import replace
from datetime import UTC, datetime
from io import BytesIO
from threading import Barrier, Event
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app import create_app
from app.api.auth import COOKIE
from scripts.alert_console.config import Config
from scripts.alert_console.web import COOKIE as ALERT_COOKIE
from scripts.alert_console.web import create_app as create_alert_app

ORIGIN = "https://campusclaw.test"
WRITE_HEADERS = {"Origin": ORIGIN, "X-CampusClaw-Request": "same-origin"}
RESOURCE = "00000000-0000-0000-0000-000000000001"
PUBLIC_READS = {"/health", "/live", "/login"}
LOGIN = "/api/v1/auth/sessions"


@pytest.fixture
def boundary(settings):
    services = {
        name: Mock()
        for name in (
            "auth",
            "materials",
            "limiter",
            "chapters",
            "indexing",
            "retrieval",
            "answers",
            "ai_apps",
            "teaching",
            "candidate_jobs",
            "tool_connectors",
        )
    }
    expires = datetime(2030, 1, 1)
    services["auth"].current.side_effect = lambda cookie: (
        SimpleNamespace(
            id=f"synthetic-{cookie}",
            class_id="class-a",
            class_name="A 班",
            role=cookie,
            login_name=cookie,
            expires_at=expires,
        )
        if cookie in ("teacher", "student")
        else None
    )
    services["auth"].login.return_value = ("synthetic-session", expires)
    app = create_app(
        replace(settings, public_origin=ORIGIN, teaching_jobs_enabled=True),
        health=Mock(sample=Mock(return_value=(200, "ready", {}))),
        draining=lambda: False,
        **services,
    )
    return app, services


def client_for(app, role):
    client = app.test_client()
    client.set_cookie(COOKIE, role, domain="campusclaw.test")
    return client


def test_AB_N01_shared_response_headers(boundary):
    app, _ = boundary
    client = client_for(app, "student")
    for path, status in (
        ("/login", 200),
        ("/health", 200),
        ("/live", 200),
        (LOGIN + "/current", 200),
        ("/api/v1/openapi.json", 200),
        ("/unregistered", 404),
    ):
        response = client.get(path, base_url=ORIGIN)
        assert response.status_code == status
        assert response.cache_control.no_store
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert response.headers["Referrer-Policy"] == "no-referrer"
        assert response.headers["X-Frame-Options"] == "DENY"


def test_AB_F02_all_registered_web_methods_require_identity_and_write_origin(
    boundary, monkeypatch
):
    app, _ = boundary
    anonymous = app.test_client()
    actors = [client_for(app, role) for role in ("teacher", "student")]
    handlers = {}
    for rule in app.url_map.iter_rules():
        if rule.rule not in PUBLIC_READS and rule.endpoint not in handlers:
            handler = Mock(side_effect=AssertionError("业务处理器应保持未执行"))
            handlers[rule.endpoint] = handler
            monkeypatch.setitem(app.view_functions, rule.endpoint, handler)

    total = 0
    for rule in app.url_map.iter_rules():
        path = re.sub(r"<[^>]+>", RESOURCE, rule.rule)
        for method in sorted(rule.methods):
            total += 1
            response = anonymous.open(path, method=method, base_url=ORIGIN)
            assert response.cache_control.no_store, (method, rule.rule)
            if rule.rule in PUBLIC_READS:
                assert response.status_code == 200, (method, rule.rule)
            elif rule.rule == LOGIN:
                assert response.status_code == 403
            elif rule.rule.startswith("/api/v1/"):
                assert response.status_code == 401, (method, rule.rule)
            else:
                assert response.status_code in (401, 303), (method, rule.rule)
            if method not in {"GET", "HEAD"}:
                attempts = [
                    client.open(path, method=method, base_url=ORIGIN)
                    for client in actors
                ]
                assert all(response.status_code == 403 for response in attempts)
                assert any(
                    response.json["message"] == "请从本系统页面重新操作"
                    for response in attempts
                ), (method, rule.rule)
    assert all(not handler.called for handler in handlers.values())
    print(f"主应用登记并检查 {total} 个路径与方法组合（含 HEAD）")


@pytest.mark.parametrize(
    "data",
    [
        b'{"query":"q","query":"different"}',
        b'{"query":"q","mode":NaN}',
        b'{"query":"q","mode":1e400}',
        b'{"query":"\\ud800"}',
        b'{"query":"\xff"}',
        b'{"query":' + b"[" * 40 + b"0" + b"]" * 40 + b"}",
        b'{"query":' + b"[" * 1200 + b"0" + b"]" * 1200 + b"}",
    ],
)
def test_AB_F01_json_validation_rejects_before_service(boundary, data):
    app, services = boundary
    client = client_for(app, "student")
    for path in (LOGIN, "/api/v1/searches", "/api/v1/sessions"):
        result = client.post(
            path,
            base_url=ORIGIN,
            headers=WRITE_HEADERS,
            content_type="application/json",
            data=data,
        )
        assert result.status_code == 400 and result.json["code"] == 1000
    services["auth"].login.assert_not_called()
    services["retrieval"].search.assert_not_called()
    assert not services["ai_apps"].mock_calls


def test_AB_F01_body_limit_checks_unknown_length_before_decoding(boundary):
    app, services = boundary
    client = client_for(app, "teacher")
    valid = b'{"query":"q"}'
    body = valid.ljust(32768, b" ")
    services["retrieval"].search.return_value = {"items": []}
    for data, status, used in ((body, 200, 32768), (body + b" " * 30, 400, 32769)):
        stream = BytesIO(data)
        result = client.post(
            "/api/v1/searches",
            base_url=ORIGIN,
            headers=WRITE_HEADERS,
            content_type="application/json",
            environ_overrides={
                "wsgi.input": stream,
                "wsgi.input_terminated": True,
                "CONTENT_LENGTH": "",
            },
        )
        assert result.status_code == status
        assert stream.tell() == used
    services["retrieval"].search.assert_called_once()


def test_AB_B01_expensive_routes_share_capacity_with_streams(boundary):
    app, services = boundary
    client = client_for(app, "teacher")
    capacity = app.extensions["long_request_capacity"]
    services["retrieval"].search.return_value = {"items": []}
    services["answers"].answer.return_value = {"answer": "合成结果"}

    def post(path, payload):
        return client.post(
            path,
            base_url=ORIGIN,
            headers={**WRITE_HEADERS, "Idempotency-Key": "synthetic"},
            json=payload,
        )

    with ExitStack() as stack:
        for _ in range(capacity.limit):
            stack.enter_context(capacity.reserve())
        expensive = (
            ("/api/v1/material-answers", {"question": "q"}),
            ("/api/v1/searches", {"query": "q", "mode": "vector"}),
            ("/api/v1/searches", {"query": "q", "mode": "hybrid"}),
            (f"/api/v1/materials/{RESOURCE}/index-builds", {}),
            (f"/api/v1/tool-connectors/{RESOURCE}/connections", {}),
        )
        for path, payload in expensive:
            result = post(path, payload)
            assert result.status_code == 429 and result.json["code"] == 1600, path
            assert result.headers["Retry-After"] == "1"
        for name, method in (
            ("answers", "answer"),
            ("retrieval", "search"),
            ("indexing", "run"),
            ("tool_connectors", "connect"),
        ):
            getattr(services[name], method).assert_not_called()
        assert post("/api/v1/searches", {"query": "q"}).status_code == 200
        assert client.get("/health", base_url=ORIGIN).status_code == 200
    assert post(expensive[0][0], expensive[0][1]).status_code == 200
    assert capacity.active == 0


def test_AB_B02_alert_logout_does_not_revoke_replacement_session(tmp_path):
    now = datetime(2030, 1, 1, tzinfo=UTC)
    origin = "https://localhost:8443"
    config = Config(origin, tmp_path, "fixture", "receiver-fixture", "panel-fixture")
    app = create_alert_app(config, clock=lambda: now)
    old_client, new_client = app.test_client(), app.test_client()
    headers = {**WRITE_HEADERS, "Origin": origin}
    for client in (old_client, new_client):
        assert (
            client.post(
                "/api/v1/sessions",
                base_url=origin,
                headers=headers,
                json={"password": config.panel_password},
            ).status_code
            == 200
        )
    identity = app.extensions["alert_identity"]
    old_token = old_client.get_cookie(ALERT_COOKIE).value
    assert identity.logout(old_token) is False
    path = "/api/v1/sessions/current"
    assert old_client.delete(path, base_url=origin, headers=headers).status_code == 401
    assert new_client.get("/api/v1/dashboard", base_url=origin).status_code == 200
    assert new_client.delete(path, base_url=origin, headers=headers).status_code == 200
    assert new_client.get("/api/v1/dashboard", base_url=origin).status_code == 401


def test_AB_F02_alert_routes_require_https_and_check_write_authority(tmp_path):
    origin = "https://localhost:8443"
    config = Config(origin, tmp_path, "fixture", "receiver-fixture", "panel-fixture")
    app = create_alert_app(config)
    client = app.test_client()
    public = {"/", "/health", "/live", "/static/shared.css", "/static/<path:filename>"}
    writes = {"/api/v1/sessions", "/api/v1/sessions/current", "/api/v1/alerts"}
    assert {rule.rule for rule in app.url_map.iter_rules()} == (
        public | writes | {"/api/v1/dashboard"}
    )
    for rule in app.url_map.iter_rules():
        path = rule.rule.replace("<path:filename>", "panel.js")
        for method in rule.methods:
            assert (
                client.open(
                    path, method=method, base_url="http://localhost"
                ).status_code
                == 403
            )
            response = client.open(path, method=method, base_url=origin)
            assert response.cache_control.no_store
            if method == "OPTIONS":
                assert "Access-Control-Allow-Origin" not in response.headers
            elif rule.rule in public:
                assert response.status_code == 200
            else:
                assert response.status_code == (
                    403 if path in writes - {"/api/v1/alerts"} else 401
                )


def test_AB_B03_password_verification_has_a_separate_capacity(boundary):
    app, services = boundary
    ready = Barrier(3, timeout=5)
    release = Event()
    auth = services["auth"]

    def verify(*_):
        ready.wait()
        assert release.wait(5)
        return auth.login.return_value

    def login():
        return app.test_client().post(
            LOGIN,
            base_url=ORIGIN,
            headers=WRITE_HEADERS,
            json={"login_name": "student", "password": "fixture"},
        )

    auth.login.side_effect = verify
    with ThreadPoolExecutor(max_workers=2) as pool:
        active = [pool.submit(login) for _ in range(2)]
        try:
            ready.wait()
            denied = login()
            assert denied.status_code == 429 and denied.headers["Retry-After"] == "1"
            assert auth.login.call_count == 2
            assert app.test_client().get("/health", base_url=ORIGIN).status_code == 200
        finally:
            release.set()
        assert all(job.result().status_code == 200 for job in active)
    auth.login.side_effect = None
    assert login().status_code == 200
