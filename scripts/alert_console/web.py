"""只供本机负责人使用的 HTTPS HTTP 边界。"""

import hmac
import json
import secrets
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path
from time import monotonic

from flask import Flask, g, jsonify, render_template, request
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge

from scripts.alert_console.config import Config
from scripts.alert_console.contracts import validate_event
from scripts.alert_console.service import Samples, snapshot
from scripts.alert_console.storage import Capacity, Conflict, Store, atomic_write
from scripts.observability_dashboard import utc

COOKIE = "__Host-campus-alert-session"
MAX_BODY = 8192


class Identity:
    def __init__(self, clock):
        self.clock = clock
        self.token = None
        self.expires = clock()
        self.lock = threading.Lock()
        self.budgets = {}

    def limited(self, key, limit):
        with self.lock:
            now = monotonic()
            start, count = self.budgets.get(key, (now, 0))
            if now - start >= 60:
                start, count = now, 0
            self.budgets[key] = (start, count + 1)
            return count >= limit

    def _matches(self, value):
        return bool(
            self.token
            and self.clock() < self.expires
            and hmac.compare_digest(self.token.encode(), (value or "").encode())
        )

    def valid(self, value):
        with self.lock:
            return self._matches(value)

    def login(self):
        with self.lock:
            self.token = secrets.token_urlsafe(32)
            self.expires = self.clock() + timedelta(hours=8)
            return self.token

    def logout(self, value):
        with self.lock:
            if not self._matches(value):
                return False
            self.token = None
            return True


def create_app(config=None, *, clock=lambda: datetime.now(UTC)):
    config = config or Config.from_env()
    app = Flask(__name__)
    app.config.update(
        MAX_CONTENT_LENGTH=MAX_BODY + 1, TRUSTED_HOSTS=["localhost", "127.0.0.1"]
    )
    store, samples, auth = (
        Store(config.directory, clock),
        Samples(config.directory, clock),
        Identity(clock),
    )
    app.extensions.update(alert_store=store, alert_samples=samples, alert_identity=auth)

    def response(code=0, message="成功", data=None, status=200):
        result = jsonify(code=code, message=message, data=data, request_id=g.request_id)
        result.status_code = status
        if status == 429:
            result.headers["Retry-After"] = "60"
        return result

    def denied():
        return response(1100, "登录状态无效，请重新登录", status=401)

    def same_origin():
        return (
            request.headers.get("Origin") == config.origin
            and request.headers.get("X-CampusClaw-Request") == "same-origin"
        )

    def body():
        if request.mimetype != "application/json":
            raise ValueError("参数不合法")

        def unique(pairs):
            values = {}
            for key, value in pairs:
                if key in values:
                    raise ValueError("重复字段")
                values[key] = value
            return values

        data = request.get_data()
        if len(data) > MAX_BODY:
            raise RequestEntityTooLarge()
        try:
            return json.loads(data.decode("utf-8"), object_pairs_hook=unique)
        except (ValueError, RecursionError):
            raise ValueError("参数不合法") from None

    @app.before_request
    def boundary():
        g.request_id = secrets.token_hex(12)
        if not request.is_secure:
            return response(1200, "仅允许 HTTPS", status=403)

    @app.after_request
    def headers(result):
        result.headers.update(
            {
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "X-Frame-Options": "DENY",
                "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
                "X-Request-ID": getattr(g, "request_id", ""),
            }
        )
        return result

    @app.errorhandler(Exception)
    def failure(error):
        g.request_id = getattr(g, "request_id", secrets.token_hex(12))
        if isinstance(error, HTTPException):
            status = error.code
            return response(
                1300 if status == 404 else 1000, "资源不存在或请求无效", status=status
            )
        if isinstance(error, Conflict):
            return response(1400, "事件内容冲突", status=409)
        if isinstance(error, Capacity):
            return response(1600, "存储容量已满，请联系负责人", status=429)
        # 不输出异常文本、请求正文、URL、凭据或堆栈。
        return response(1500, "依赖服务暂不可用，请稍后重试", status=503)

    @app.get("/live")
    def live():
        return jsonify(status="alive")

    @app.get("/health")
    def health():
        atomic_write(config.directory / ".ready", b"")
        store.list()
        samples.read()
        return jsonify(
            status="ready", service="campusclaw-alert-console", instance=config.instance
        )

    @app.get("/")
    def panel():
        return render_template("panel.html")

    @app.get("/static/shared.css")
    def shared_style():
        template = (
            Path(__file__).resolve().parents[2] / "app/templates/_page_styles.html"
        )
        css = template.read_text().split(">", 1)[1].rsplit("</style>", 1)[0]
        return app.response_class(css, mimetype="text/css")

    @app.post("/api/v1/sessions")
    def login():
        if not same_origin():
            return response(1200, "请求来源不允许", status=403)
        if auth.limited("login", 10):
            return response(1600, "请求过于频繁，请稍后重试", status=429)
        try:
            value = body()
            password = value["password"]
            if (
                set(value) != {"password"}
                or not isinstance(password, str)
                or len(password) > 128
            ):
                raise ValueError
        except (KeyError, TypeError, ValueError):
            return response(1000, "参数不合法", status=400)
        if not password.isascii() or not hmac.compare_digest(
            config.panel_password.encode(), password.encode()
        ):
            return response(1101, "口令不正确", status=401)
        result = response(data={"owner": config.owner})
        result.set_cookie(
            COOKIE,
            auth.login(),
            secure=True,
            httponly=True,
            samesite="Strict",
            path="/",
            max_age=8 * 3600,
        )
        return result

    @app.delete("/api/v1/sessions/current")
    def logout():
        if not same_origin():
            return response(1200, "请求来源不允许", status=403)
        if not auth.logout(request.cookies.get(COOKIE)):
            return denied()
        result = response()
        result.delete_cookie(
            COOKIE, secure=True, httponly=True, samesite="Strict", path="/"
        )
        return result

    @app.post("/api/v1/alerts")
    def receive():
        expected = "Bearer " + config.receiver_token
        if not hmac.compare_digest(
            expected.encode(), request.headers.get("Authorization", "").encode()
        ):
            return denied()
        if auth.limited("receiver", 60):
            return response(1600, "请求过于频繁，请稍后重试", status=429)
        try:
            event = body()
            validate_event(
                event, request.headers.get("Idempotency-Key"), check_identity=False
            )
            if (
                event["panel"] != config.origin
                or not clock() - timedelta(days=90) < utc(event["at"]) <= clock()
            ):
                raise ValueError
        except (ValueError, TypeError, AttributeError):
            return response(1000, "告警参数不合法", status=400)
        # 区分坏输入与坏存储：后者必须 503，不能伪装为请求参数错误。
        from scripts.alert_console.contracts import identity

        if identity(event) != event["event_id"]:
            previous = next(
                (
                    row
                    for row in store.list()
                    if row["event"]["event_id"] == event["event_id"]
                ),
                None,
            )
            if previous and previous["event"] != event:
                raise Conflict
            return response(1000, "告警参数不合法", status=400)
        receipt, created = store.accept(event)
        return jsonify(receipt), 201 if created else 200

    @app.get("/api/v1/dashboard")
    def dashboard():
        if not auth.valid(request.cookies.get(COOKIE)):
            return denied()
        if set(request.args) - {"version", "state"} or any(
            len(request.args.getlist(key)) != 1 for key in request.args
        ):
            return response(1000, "筛选参数不合法", status=400)
        version, state = request.args.get("version"), request.args.get("state")
        # 先检查查询形状，存储或采样损坏继续按依赖故障报告。
        from scripts.alert_console.contracts import HEX40

        if (version is not None and not HEX40.fullmatch(version)) or state not in {
            None,
            "firing",
            "resolved",
        }:
            return response(1000, "筛选参数不合法", status=400)
        data = snapshot(store, samples, config)
        if version is not None and version not in data["versions"]:
            return response(1300, "资源不存在或不可访问", status=404)
        if version or state:
            data = snapshot(store, samples, config, version=version, state=state)
        return response(data=data)

    return app
