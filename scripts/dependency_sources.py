"""主机侧隔离环境的依赖镜像来源；保持已知内容摘要与应用目标。"""

import re
import subprocess
import sys

SOURCES = {
    "mysql": ("public.ecr.aws/docker/library/mysql:", "library/mysql:"),
    "qdrant": ("qdrant/qdrant:", "qdrant/qdrant:"),
    "gateway": ("nginx:", "library/nginx:"),
    "browser": ("public.ecr.aws/docker/library/node:", "library/node:"),
    "kafka": ("apache/kafka:", "apache/kafka:"),
    "kafka-topics": ("apache/kafka:", "apache/kafka:"),
}
CI_MIRROR = "docker.m.daocloud.io"


def resolve_test_mirror(environment):
    explicit = environment.get("CAMPUSCLAW_TEST_DOCKER_MIRROR")
    if explicit:
        return explicit
    return CI_MIRROR if environment.get("CI") == "true" else None


def mirrored_dependencies(configuration, mirror, services=("mysql", "qdrant")):
    return {
        "services": {
            service: {
                "image": mirrored_image(
                    service, configuration["services"][service]["image"], mirror
                )
            }
            for service in services
        }
    }


def mirrored_image(service, original, mirror):
    if not re.fullmatch(r"[a-z0-9]+(?:[.-][a-z0-9]+)+(?::[0-9]{1,5})?", mirror):
        raise ValueError("测试镜像来源必须是无路径和凭据的仓库主机名")
    prefix, path = SOURCES[service]
    if not original.startswith(prefix) or not re.search(
        r"@sha256:[0-9a-f]{64}$", original
    ):
        raise ValueError("测试镜像必须保留已锁定来源与完整摘要")
    return f"{mirror}/{path}{original.removeprefix(prefix)}"


def resolve_ci_dependencies(configuration, mirror, env):
    """自动选择 CI 来源时，优先复用任一仓库下已锁定的本机镜像。"""
    override = mirrored_dependencies(configuration, mirror)
    for service, settings in override["services"].items():
        replica = settings["image"]
        original = configuration["services"][service]["image"]
        for source in (replica, original):
            cached = subprocess.run(
                ["docker", "image", "inspect", source],
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=30,
            )
            if cached.returncode == 0:
                settings["image"] = source
                break
        else:
            try:
                subprocess.run(
                    ["docker", "pull", replica], env=env, check=True, timeout=120
                )
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                print(
                    f"{service} 默认测试镜像站不可用，拉取原仓库同一摘要",
                    file=sys.stderr,
                )
                subprocess.run(
                    ["docker", "pull", original], env=env, check=True, timeout=120
                )
                settings["image"] = original
    return override
