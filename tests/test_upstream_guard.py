import subprocess
from pathlib import Path

import pytest
from conftest import stray_vendor_pyc

import plans
import sandbox

pytestmark = pytest.mark.ftb

PYTHON = str(plans.ROOT / ".venv" / "bin" / "python")
SCRIPTS = plans.ROOT / "scripts"


@pytest.mark.parametrize("script", ["ftb_generate.py", "ftb_probe.py"])
def test_upstream_script_refuses_a_writable_repo(script: str, tmp_path: Path):
    # bwrap (no network, no home) with the repo bound rw: a guard regression runs upstream here, not on the host.
    cmd = sandbox.bwrap_cmd([PYTHON, "-I", str(SCRIPTS / script), "x.ini"], [tmp_path, plans.ROOT], tmp_path)
    before = stray_vendor_pyc()
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    assert res.returncode != 0
    assert "only via scripts/sandbox.py" in res.stderr
    assert stray_vendor_pyc() == before  # exited before any upstream import
