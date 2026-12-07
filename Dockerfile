FROM ghcr.io/astral-sh/uv:python3.13-alpine@sha256:7b02bf9f2d812bf1b21b4d790901eb22250523943b82af93e8c543ea54b6b4d5 AS patched-base
# 构建和运行共用已修补的 BusyBox、OpenSSL 与 zlib。
RUN apk add --no-cache \
    busybox=1.37.0-r31 busybox-binsh=1.37.0-r31 ssl_client=1.37.0-r31 \
    libcrypto3=3.5.10-r0 libssl3=3.5.10-r0 zlib=1.4-r0

FROM patched-base AS dependencies
WORKDIR /srv/campusclaw
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project --no-cache

FROM dependencies AS compiled
COPY app app
COPY mcp-server mcp-server
RUN python -m compileall -q -b app mcp-server \
    && find app mcp-server -type f -name '*.py' -delete

FROM patched-base AS runtime-files
RUN python -m pip uninstall --yes pip \
    && rm -rf /usr/local/lib/python3.13/ensurepip \
    && rm -f /usr/local/bin/uv /usr/local/bin/uvx

# 只复制清理后的基础文件系统，避免工具仍可从下层镜像恢复。
FROM scratch AS runtime
COPY --from=runtime-files / /
WORKDIR /srv/campusclaw
COPY --from=dependencies /srv/campusclaw/.venv .venv
ENV PATH="/srv/campusclaw/.venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin" \
    PYTHONDONTWRITEBYTECODE=1

FROM runtime AS mcp-service
ARG APP_BUILD_REVISION
LABEL org.opencontainers.image.revision=$APP_BUILD_REVISION
COPY --from=compiled /srv/campusclaw/mcp-server mcp-server
USER 10001:10001
EXPOSE 8090
# 会话保存在进程内，单 worker 的线程共享会话与锁。
CMD ["gunicorn", "--chdir", "mcp-server", "--workers", "1", "--threads", "4", "--bind", "0.0.0.0:8090", "teaching_server:create_app()"]

FROM runtime AS app
ARG APP_BUILD_REVISION
COPY --from=compiled /srv/campusclaw/app app
RUN python -c 'import re, sys; from pathlib import Path; revision = sys.argv[1]; assert re.fullmatch("[0-9a-f]{40}", revision), "APP_BUILD_REVISION"; Path("app/BUILD_VERSION").write_text(revision + "\n")' "$APP_BUILD_REVISION"
LABEL org.opencontainers.image.revision=$APP_BUILD_REVISION
USER 10001:10001
EXPOSE 8080
CMD ["python", "-m", "app"]
