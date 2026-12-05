import json
import math
from time import monotonic
from uuid import uuid4

from flask import g, jsonify, request
from werkzeug.exceptions import BadRequest, HTTPException, RequestEntityTooLarge

from app.observability import log_event, utc_time
from app.services.access import AccessDenied, authorize

PUBLIC_PROBES = {"live": "/live", "health": "/health"}
MAX_JSON_DEPTH = 32


def _unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError
    return obj


def _finite_number(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError
    return number


def _validate_json(value, depth=0):
    if depth > MAX_JSON_DEPTH:
        raise ValueError
    if isinstance(value, dict):
        for key, child in value.items():
            key.encode("utf-8")
            _validate_json(child, depth + 1)
    elif isinstance(value, list):
        for child in value:
            _validate_json(child, depth + 1)
    elif isinstance(value, str):
        value.encode("utf-8")


def read_json(limit):
    if request.content_length is not None and request.content_length > limit:
        raise RequestEntityTooLarge()
    # 多读一个字节，以区分刚好到达上限和识别不了长度的超限请求体。
    request.max_content_length = limit + 1
    data = request.get_data()
    if len(data) > limit:
        raise RequestEntityTooLarge()
    try:
        value = json.loads(
            data.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_float=_finite_number,
            parse_constant=_finite_number,
        )
        _validate_json(value)
        return value
    except (ValueError, RecursionError):
        raise BadRequest() from None


def success(data):
    return jsonify(code=0, message="成功", data=data, request_id=g.request_id)


def install_http(
    app,
    *,
    version,
    health,
    resolve_identity,
    policies,
    public_routes,
    draining,
    page_login=None,
    on_denied=None,
):
    @app.before_request
    def prepare_request():
        g.request_id = uuid4().hex
        g.started_at = monotonic()
        if request.routing_exception is not None:
            return None
        key = (request.endpoint, request.method)
        if request.method in {
            "GET",
            "HEAD",
        } and request.url_rule.rule == PUBLIC_PROBES.get(request.endpoint):
            return None
        if (
            request.endpoint,
            request.url_rule.rule,
            request.method,
        ) not in public_routes:
            permission = policies.get(key)
            if not permission:
                raise AccessDenied(403, 1200, "当前账号无此操作权限")
            g.identity = authorize(resolve_identity, permission)
        if draining():
            raise AccessDenied(503, 1500, "依赖服务暂不可用，请稍后重试")

    @app.get("/live", provide_automatic_options=False)
    def live():
        return jsonify(status="alive", request_id=g.request_id)

    @app.get("/health", endpoint="health", provide_automatic_options=False)
    def health_route():
        http_status, status, dependencies = health.sample()
        return jsonify(
            status=status,
            version=version,
            time=utc_time(),
            dependencies=dependencies,
            request_id=g.request_id,
        ), http_status

    @app.errorhandler(AccessDenied)
    def refused(error):
        if error.status == 401 and page_login is not None:
            redirect_response = page_login()
            if redirect_response is not None:
                return redirect_response
        response = jsonify(
            code=error.code, message=error.message, data=None, request_id=g.request_id
        )
        if on_denied is not None and error.status == 403:
            on_denied()
        if error.retry_after is not None:
            response.headers["Retry-After"] = str(error.retry_after)
        return response, error.status

    @app.errorhandler(HTTPException)
    def http_error(error):
        if error.code == 404:
            return refused(AccessDenied(404, 1300, "资源不存在或不可访问"))
        response = error.get_response()
        status = "method_not_allowed" if error.code == 405 else "request_failed"
        response.set_data(
            app.json.dumps({"status": status, "request_id": g.request_id})
        )
        response.mimetype = "application/json"
        return response

    @app.errorhandler(Exception)
    def unexpected_error(_error):
        return jsonify(status="internal_error", request_id=g.request_id), 500

    @app.after_request
    def finish_request(response):
        response.headers["X-Request-ID"] = g.request_id
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        rule = request.url_rule.rule if request.url_rule is not None else ""
        log_event(
            "http",
            version,
            level="ERROR" if response.status_code >= 500 else "INFO",
            request_id=g.request_id,
            status=response.status_code,
            duration_ms=round((monotonic() - g.started_at) * 1000, 2),
            **({"route": rule} if rule.startswith("/api/v1/") else {}),
        )
        return response
