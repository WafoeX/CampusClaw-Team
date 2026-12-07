"""Scan reachable Git history and working files eligible for version control."""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HISTORY_LOG_OPTIONS = "--log-opts=--all --full-history -m"


def scan(image, folder, mode, *options):
    subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--mount",
            f"type=bind,src={folder},dst=/repo,readonly",
            "--env",
            "GIT_CONFIG_COUNT=1",
            "--env",
            "GIT_CONFIG_KEY_0=safe.directory",
            "--env",
            "GIT_CONFIG_VALUE_0=/repo",
            image,
            mode,
            "--no-banner",
            "--redact",
            *options,
            "/repo",
        ],
        check=True,
    )


def prepare_history_mirror(root, scratch):
    def git(folder, *args):
        return subprocess.check_output(
            ["git", "-C", str(folder), *args], text=True, timeout=90
        ).strip()

    if git(root, "rev-parse", "--is-shallow-repository") != "false":
        raise ValueError("凭据历史扫描需要完整 Git 历史。")
    expected = set(git(root, "rev-list", "--all").splitlines())
    common = Path(git(root, "rev-parse", "--git-common-dir"))
    if not common.is_absolute():
        common = (root / common).resolve()
    mirror = scratch / "history.git"
    subprocess.run(
        [
            "git",
            "clone",
            "--quiet",
            "--mirror",
            "--no-local",
            str(common),
            str(mirror),
        ],
        check=True,
        timeout=90,
    )
    worktree_heads = [
        line.removeprefix("HEAD ")
        for line in git(root, "worktree", "list", "--porcelain").splitlines()
        if line.startswith("HEAD ")
    ]
    for index, head in enumerate(worktree_heads):
        subprocess.run(
            [
                "git",
                "-C",
                str(mirror),
                "fetch",
                "--quiet",
                "--no-tags",
                str(common),
                f"{head}:refs/campusclaw-worktrees/{index}",
            ],
            check=True,
            timeout=90,
        )
    if not expected or set(git(mirror, "rev-list", "--all").splitlines()) != expected:
        raise ValueError("凭据历史扫描副本未包含全部可达提交。")
    return mirror


def scan_history(image, root, scratch):
    scan(image, prepare_history_mirror(root, scratch), "git", HISTORY_LOG_OPTIONS)


def main():
    image = sys.argv[1]
    root = Path(__file__).resolve().parents[1]
    entries = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=root,
    )
    with tempfile.TemporaryDirectory(prefix="campusclaw-secrets-") as directory:
        scratch = Path(directory)
        try:
            scan_history(image, root, scratch)
        except ValueError as error:
            raise SystemExit(str(error)) from None
        target = scratch / "working-files"
        target.mkdir()
        for entry in entries.split(b"\0"):
            if not entry:
                continue
            relative = Path(entry.decode())
            source = root / relative
            if source.is_file() and not source.is_symlink():
                output = target / relative
                output.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, output)
        scan(image, target, "dir")


if __name__ == "__main__":
    main()
