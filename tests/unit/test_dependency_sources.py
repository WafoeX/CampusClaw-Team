"""隔离集成可改变镜像来源，但不允许解除内容摘要锁定。"""

import subprocess

import pytest

from scripts.dependency_sources import (
    mirrored_dependencies,
    mirrored_image,
    resolve_test_mirror,
)
from tests.integration.test_compose import (
    pull_dependencies,
    start_stack,
)


def configuration():
    return {
        "services": {
            "mysql": {
                "image": "public.ecr.aws/docker/library/mysql:8.4@sha256:" + "a" * 64
            },
            "qdrant": {"image": "qdrant/qdrant:v1.15.3@sha256:" + "b" * 64},
            "kafka": {"image": "apache/kafka:4.1.2@sha256:" + "c" * 64},
            "kafka-topics": {"image": "apache/kafka:4.1.2@sha256:" + "c" * 64},
            "app": {"image": "local-app:fixture"},
        }
    }


def test_mirror_preserves_both_digests_and_does_not_override_application():
    original = configuration()
    override = mirrored_dependencies(original, "mirror.example")
    assert override == {
        "services": {
            "mysql": {"image": "mirror.example/library/mysql:8.4@sha256:" + "a" * 64},
            "qdrant": {
                "image": "mirror.example/qdrant/qdrant:v1.15.3@sha256:" + "b" * 64
            },
        }
    }
    assert original == configuration()


def test_mirror_preserves_gateway_digest_for_direct_runtime():
    original = "nginx:1.30-alpine@sha256:" + "c" * 64
    assert mirrored_image("gateway", original, "mirror.example") == (
        "mirror.example/library/nginx:1.30-alpine@sha256:" + "c" * 64
    )


def test_mirror_preserves_browser_base_digest():
    original = "public.ecr.aws/docker/library/node:22-alpine@sha256:" + "d" * 64
    assert mirrored_image("browser", original, "mirror.example") == (
        "mirror.example/library/node:22-alpine@sha256:" + "d" * 64
    )


def test_ci_uses_locked_test_mirror_without_changing_local_default():
    assert resolve_test_mirror({"CI": "true"}) == "docker.m.daocloud.io"
    assert resolve_test_mirror({}) is None
    assert (
        resolve_test_mirror(
            {"CI": "true", "CAMPUSCLAW_TEST_DOCKER_MIRROR": "mirror.example"}
        )
        == "mirror.example"
    )


@pytest.mark.parametrize(
    ("services", "teaching"), [(("mysql", "qdrant"), False), (("kafka",), True)]
)
def test_dependency_pull_retries_transient_registry_failure(
    monkeypatch, services, teaching
):
    calls = []

    def compose(*args, **kwargs):
        calls.append((args, kwargs))
        if len(calls) < 3:
            raise subprocess.CalledProcessError(1, args)

    monkeypatch.setattr("tests.integration.test_compose.time.sleep", lambda _: None)
    pull_dependencies(compose, *services, teaching=teaching)

    assert calls == [
        (
            ("pull", "--quiet", "--policy", "missing", *services),
            {"timeout": 120, "teaching": teaching},
        )
        for _ in range(3)
    ]


def test_dependency_pull_keeps_final_failure(monkeypatch):
    def compose(*args, **kwargs):
        raise subprocess.CalledProcessError(1, args)

    monkeypatch.setattr("tests.integration.test_compose.time.sleep", lambda _: None)
    with pytest.raises(subprocess.CalledProcessError):
        pull_dependencies(compose, "mysql", "qdrant")


def test_stack_start_retries_transient_build_service_failure(monkeypatch):
    calls = []

    def compose(*args):
        calls.append(args)
        if len(calls) == 1:
            raise subprocess.CalledProcessError(1, args)

    monkeypatch.setattr("tests.integration.test_compose.time.sleep", lambda _: None)
    start_stack(compose)

    assert calls == [("up", "--build", "-d"), ("up", "--build", "-d")]


def test_mirror_preserves_teaching_kafka_digest():
    override = mirrored_dependencies(
        configuration(), "mirror.example", ("kafka", "kafka-topics")
    )
    image = "mirror.example/apache/kafka:4.1.2@sha256:" + "c" * 64
    assert override == {
        "services": {
            "kafka": {"image": image},
            "kafka-topics": {"image": image},
        }
    }


@pytest.mark.parametrize(
    "mirror",
    [
        "https://mirror.example",
        "a:b@mirror.example",
        "mirror.example/path",
        "mirror.example?x=1",
        "mirror.example\n",
    ],
)
def test_mirror_rejects_credentials_paths_and_invalid_host(mirror):
    with pytest.raises(ValueError):
        mirrored_dependencies(configuration(), mirror)


@pytest.mark.parametrize(
    "image",
    [
        "qdrant/qdrant:latest",
        "other/qdrant:v1@sha256:" + "a" * 64,
        "qdrant/qdrant:v1@sha256:abc",
    ],
)
def test_mirror_cannot_substitute_unpinned_or_unexpected_image(image):
    original = configuration()
    original["services"]["qdrant"]["image"] = image
    with pytest.raises(ValueError):
        mirrored_dependencies(original, "mirror.example")


@pytest.mark.parametrize("pull_fails", [False, True])
def test_browser_build_ci_falls_back_only_on_pull_failure(monkeypatch, pull_fails):
    from tests.browser import run_teaching

    calls = []

    def run(*args, **kwargs):
        calls.append(args)
        if args[1] == "pull" and pull_fails:
            raise subprocess.CalledProcessError(1, args)
        if args[1] == "build":
            raise subprocess.CalledProcessError(2, args)

    monkeypatch.setattr(run_teaching, "run", run)
    with pytest.raises(subprocess.CalledProcessError) as failure:
        run_teaching.build_browser_image("browser:test", {"CI": "true"})
    mirror = mirrored_image(
        "browser", run_teaching.NODE_IMAGE, resolve_test_mirror({"CI": "true"})
    )
    source = run_teaching.NODE_IMAGE if pull_fails else mirror
    assert calls[0] == ("docker", "pull", mirror)
    assert len(calls) == 2
    assert f"NODE_IMAGE={source}" in calls[1]
    assert failure.value.returncode == 2


def test_browser_build_respects_explicit_mirror(monkeypatch):
    from tests.browser import run_teaching

    calls = []
    monkeypatch.setattr(run_teaching, "run", lambda *args, **kwargs: calls.append(args))
    run_teaching.build_browser_image(
        "browser:test",
        {"CI": "true", "CAMPUSCLAW_TEST_DOCKER_MIRROR": "mirror.example"},
    )
    source = mirrored_image("browser", run_teaching.NODE_IMAGE, "mirror.example")
    assert len(calls) == 1
    assert f"NODE_IMAGE={source}" in calls[0]


@pytest.mark.parametrize("cached", ["mirror", "original", None])
def test_ci_dependencies_prefer_cache_then_fallback_per_digest(monkeypatch, cached):
    from scripts import dependency_sources

    config = configuration()
    calls = []
    mirror = mirrored_dependencies(config, resolve_test_mirror({"CI": "true"}))[
        "services"
    ]

    def docker(args, **kwargs):
        verb, image = args[-2:]
        calls.append((verb, image))
        if verb == "inspect":
            available = image == mirror["mysql"]["image"]
            if cached == "original":
                available |= image == config["services"]["qdrant"]["image"]
            if cached == "mirror":
                available |= image == mirror["qdrant"]["image"]
            return subprocess.CompletedProcess(args, 0 if available else 1)
        if image == mirror["qdrant"]["image"]:
            raise subprocess.TimeoutExpired(args, 120)
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(subprocess, "run", docker)
    selected = dependency_sources.resolve_test_dependencies(
        config, {"CI": "true"}, env={}
    )
    original = config["services"]["qdrant"]["image"]
    assert selected["services"]["mysql"] == mirror["mysql"]
    assert selected["services"]["qdrant"]["image"] == (
        mirror["qdrant"]["image"] if cached == "mirror" else original
    )
    assert [image for verb, image in calls if verb == "pull"] == (
        [] if cached else [mirror["qdrant"]["image"], original]
    )


def test_ci_dependencies_stop_when_both_sources_fail(monkeypatch):
    from scripts import dependency_sources

    def unavailable(args, **kwargs):
        if args[1] == "image":
            return subprocess.CompletedProcess(args, 1)
        raise subprocess.CalledProcessError(1, args)

    monkeypatch.setattr(subprocess, "run", unavailable)
    with pytest.raises(subprocess.CalledProcessError) as error:
        dependency_sources.resolve_test_dependencies(
            configuration(), {"CI": "true"}, env={}
        )
    assert error.value.cmd[-1] == configuration()["services"]["mysql"]["image"]


def test_gateway_uses_cached_original_and_explicit_mirror_stays_explicit(monkeypatch):
    from scripts.dependency_sources import resolve_test_image
    from tests.integration.streaming_proxy_check import NGINX

    inspected = []

    def inspect(args, **kwargs):
        assert args[:3] == ["docker", "image", "inspect"]
        inspected.append(args[-1])
        return subprocess.CompletedProcess(args, int(args[-1] != NGINX))

    monkeypatch.setattr(subprocess, "run", inspect)
    assert resolve_test_image("gateway", NGINX, {"CI": "true"}) == NGINX
    assert inspected == [
        mirrored_image("gateway", NGINX, resolve_test_mirror({"CI": "true"})),
        NGINX,
    ]
    inspected.clear()
    environment = {"CI": "true", "CAMPUSCLAW_TEST_DOCKER_MIRROR": "mirror.example"}
    assert resolve_test_image("gateway", NGINX, environment) == mirrored_image(
        "gateway", NGINX, "mirror.example"
    )
    assert not inspected
