"""The make targets name a missing tool before doing any work."""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MAKE = shutil.which("make") or "make"


def make(path: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """PATH holds only what `path` holds, so every other tool is missing."""
    env = {"PATH": str(path), "HOME": str(path)}
    return subprocess.run(
        [MAKE, "--no-print-directory", "-C", str(ROOT), *args], capture_output=True, text=True, env=env, check=False
    )


def tool(path: Path, name: str, body: str) -> None:
    (path / name).write_text(f"#!/bin/sh\n{body}\n")
    (path / name).chmod(0o755)


@pytest.mark.parametrize("target", ["demo", "models", "convert", "export"])
def test_missing_blender_is_named_first(tmp_path: Path, target: str):
    ran = tmp_path / "ran"
    tool(tmp_path, "uv", f"echo > {ran}")
    r = make(tmp_path, target)
    assert r.returncode != 0
    assert "Blender not found: 'blender'" in r.stderr
    assert "vendor" not in r.stdout + r.stderr and not ran.exists()


def test_blender_folder_is_refused(tmp_path: Path):
    r = make(tmp_path, "export", f"BLENDER={tmp_path}")
    assert r.returncode != 0 and "Blender not found" in r.stderr


@pytest.mark.parametrize("target", ["demo", "models", "convert"])
def test_missing_or_blocked_bwrap_is_named_before_upstream_runs(tmp_path: Path, target: str):
    ran = tmp_path / "ran"
    tool(tmp_path, "uv", f"echo > {ran}")
    tool(tmp_path, "blender", "exit 0")
    r = make(tmp_path, target)
    assert r.returncode != 0 and "bwrap not found" in r.stderr
    tool(tmp_path, "bwrap", "exit 1")
    r = make(tmp_path, target)
    assert r.returncode != 0 and "cannot start a sandbox" in r.stderr
    assert "vendor" not in r.stdout + r.stderr and not ran.exists()


@pytest.mark.parametrize(
    ("args", "path"),
    [(["push", "NAME=x"], "homes/x.sh3d"), (["window-lib"], "output/sh3d/coupled-windows.sh3f")],
)
def test_printed_path_is_windows_only_where_wslpath_exists(tmp_path: Path, args: list[str], path: str):
    tool(tmp_path, "uv", "exit 0")
    tool(tmp_path, "realpath", f'echo "{ROOT}/$1"')
    r = make(tmp_path, *args, "SH3D=uv")
    assert (r.returncode, r.stdout.splitlines()[-1]) == (0, f"{ROOT}/{path}")
    tool(tmp_path, "wslpath", 'echo "win:$2"')
    assert make(tmp_path, *args, "SH3D=uv").stdout.splitlines()[-1] == f"win:{ROOT}/{path}"
