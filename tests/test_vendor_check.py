import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "vendor_check.sh"
SUB = "vendor/up"
# A git hook's GIT_DIR would point these scratch repos' commands at the real one.
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def git(repo: Path, *args: str) -> None:
    ident = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "-C", str(repo), *ident, *args], check=True, capture_output=True, env=ENV)


def commit(repo: Path, msg: str) -> None:
    git(repo, "add", "-A")
    git(repo, "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", msg)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A repo whose gitlink at vendor/up records the nested repo's only commit."""
    sub = tmp_path / SUB
    sub.mkdir(parents=True)
    (tmp_path / "scripts").mkdir()
    shutil.copy(SCRIPT, tmp_path / "scripts")
    git(sub, "init", "-q")
    (sub / "lib.py").write_text("x = 1\n")
    (sub / ".gitignore").write_text("*.pyc\n")
    commit(sub, "upstream")
    git(tmp_path, "init", "-q")
    commit(tmp_path, "pin")
    return tmp_path


def check(repo: Path, **env: str) -> subprocess.CompletedProcess[str]:
    cmd = [str(repo / "scripts" / SCRIPT.name), SUB]
    return subprocess.run(cmd, cwd="/", capture_output=True, text=True, check=False, env={**ENV, **env})


def test_clean_submodule_at_the_recorded_commit_passes(repo: Path):
    r = check(repo)
    assert (r.returncode, r.stderr) == (0, "")


def test_hook_git_dir_does_not_redirect_the_check(repo: Path):
    assert check(repo, GIT_DIR=str(repo / ".git")).returncode == 0


@pytest.mark.parametrize("name", ["lib.py", "added.py", "ignored.pyc"])
def test_edited_added_or_ignored_file_fails_and_is_named(repo: Path, name: str):
    (repo / SUB / name).write_text("x = 2\n")
    r = check(repo)
    assert r.returncode == 1
    assert name in r.stderr and "clean -ffdx" in r.stderr


def test_untracked_files_hidden_by_git_config_still_fail(repo: Path):
    git(repo / SUB, "config", "status.showUntrackedFiles", "no")
    (repo / SUB / "added.py").write_text("x = 2\n")
    assert check(repo).returncode == 1


def test_other_commit_fails(repo: Path):
    (repo / SUB / "lib.py").write_text("x = 2\n")
    commit(repo / SUB, "newer")
    r = check(repo)
    assert r.returncode == 1
    assert "the reviewed commit is" in r.stderr


def test_uninitialised_submodule_fails_with_the_init_command(repo: Path):
    shutil.rmtree(repo / SUB)
    (repo / SUB).mkdir()
    r = check(repo)
    assert r.returncode == 1
    assert "is not checked out" in r.stderr and f"git submodule update --init {SUB}" in r.stderr
