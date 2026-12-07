"""PSC-N02/F06/F07/F09：扫描失败仍保留其他范围的判定。"""

import subprocess
from argparse import Namespace
from pathlib import Path

import pytest

from scripts import check_secrets
from scripts import check_security as gate


def test_PSC_N02_PSC_F06_PSC_F07_PSC_F09_scans_continue_and_redact(
    tmp_path, monkeypatch, capsys
):
    revision = "a" * 40
    assets = tmp_path / "assets"
    assets.mkdir()
    (assets / "revision").write_text(revision)
    (assets / "app.tar").write_bytes(b"synthetic image fixture")
    for scope, names in gate.FILES.items():
        (assets / scope).mkdir()
        for name in names:
            (assets / scope / name).write_text("synthetic test fixture")
    # 保留目录及其他产物，但故意缺一件页面。
    (assets / "frontend" / "openapi.json").unlink()
    cache = tmp_path / "cache"
    (cache / "db").mkdir(parents=True)
    (cache / "db" / "metadata.json").write_text(
        '{"Version":2,"UpdatedAt":"fixture","NextUpdate":"2099-01-01T00:00:00Z"}'
    )
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    commands = []

    def fake_git(*args):
        return {
            "rev-parse": b"false" if "shallow" in args[-1] else revision.encode(),
            "rev-list": b"12",
            "show": b"fixture lock",
            "ls-files": b"",
            "cat-file": b"",
        }[args[0]]

    def scanner(image, mounts, args, output):
        commands.append(args[0])
        if args[0] == "git":
            return 0, [{"Secret": "SYNTHETIC_NEVER_PRINT"}]
        if args[0] == "dir":
            return 0, []
        if args[0] == "fs":
            return 0, {
                "ArtifactName": "lock",
                "Results": [{"Vulnerabilities": [{"Severity": "HIGH"}]}],
            }
        return 125, None

    monkeypatch.setattr(gate, "git", fake_git)
    monkeypatch.setattr(gate, "docker_json", scanner)
    monkeypatch.setattr(gate, "image_matches", lambda path, candidate: True)
    monkeypatch.setattr(gate, "prepare_history_mirror", lambda root, temp: temp)
    options = Namespace(
        assets=assets,
        cache=cache,
        candidate=revision,
        gitleaks="fixture",
        trivy="fixture",
    )
    assert gate.run_checks(options, scratch) == 1
    assert commands == ["git", "dir", "dir", "fs", "image"]
    stdout = capsys.readouterr().out
    assert "SYNTHETIC_NEVER_PRINT" not in stdout
    for result in (
        '"scope": "history", "exit": 1, "secrets": 1',
        '"scope": "frontend", "exit": 2',
        '"scope": "dependencies", "exit": 1, "high": 1, "critical": 0',
        '"scope": "app.tar", "exit": 2, "tool_exit": 125',
        '"scope": "mcp-server.tar", "exit": 2',
    ):
        assert result in stdout


@pytest.fixture
def git_history(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(folder, *args):
        return subprocess.check_output(
            ["git", "-C", str(folder), "-c", "commit.gpgsign=false", *args], text=True
        ).strip()

    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.name", "Fixture")
    git(repo, "config", "user.email", "fixture@example.invalid")
    (repo / "uv.lock").write_text("fixture lock\n")
    git(repo, "add", "uv.lock")
    git(repo, "commit", "-qm", "base")
    git(repo, "switch", "-qc", "topic")
    (repo / "topic.txt").write_text("topic\n")
    git(repo, "add", "topic.txt")
    git(repo, "commit", "-qm", "topic")
    git(repo, "switch", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "--no-commit", "topic")
    (repo / "resolution.txt").write_text("merge-only fixture\n")
    git(repo, "add", "resolution.txt")
    git(repo, "commit", "-qm", "merge")

    other = tmp_path / "linked"
    git(repo, "worktree", "add", "-q", "--detach", str(other))
    (other / "detached.txt").write_text("detached fixture\n")
    git(other, "add", "detached.txt")
    git(other, "commit", "-qm", "detached")
    return repo


@pytest.mark.parametrize("entry", ["check-secrets", "check-security"])
def test_git_history_includes_detached_and_merge_only_changes(
    entry, git_history, tmp_path, monkeypatch
):
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    patches = []

    def inspect_history(folder, options):
        (log_options,) = [arg for arg in options if arg.startswith("--log-opts=")]
        patches.append(
            subprocess.check_output(
                [
                    "git",
                    "-C",
                    folder,
                    "log",
                    "-p",
                    *log_options.split("=", 1)[1].split(),
                ],
                text=True,
            )
        )

    if entry == "check-secrets":

        def scan(image, folder, mode, *options):
            assert mode == "git"
            inspect_history(folder, options)

        monkeypatch.setattr(check_secrets, "scan", scan)
        check_secrets.scan_history("fixture", git_history, scratch)
    else:

        def scanner(image, mounts, args, output):
            if args[0] == "git":
                mount = next(value for value in mounts if "dst=/asset," in value)
                folder = Path(mount.split("src=", 1)[1].split(",dst=", 1)[0])
                inspect_history(folder, args)
            return (0, []) if args[0] in {"dir", "git"} else (2, None)

        monkeypatch.setattr(gate, "ROOT", git_history)
        monkeypatch.setattr(gate, "docker_json", scanner)
        head = gate.git("rev-parse", "HEAD").decode().strip()
        options = Namespace(
            candidate=head,
            assets=tmp_path,
            cache=tmp_path / "cache",
            gitleaks="fixture",
            trivy="fixture",
        )
        gate.run_checks(options, scratch)

    (patch,) = patches
    assert "+detached fixture" in patch
    assert "+merge-only fixture" in patch


def test_incomplete_history_stops_before_scanning(git_history, tmp_path):
    shallow = tmp_path / "shallow"
    subprocess.run(
        ["git", "clone", "-q", "--depth=1", git_history.as_uri(), shallow], check=True
    )
    with pytest.raises(ValueError, match="完整 Git 历史"):
        check_secrets.prepare_history_mirror(shallow, tmp_path)
