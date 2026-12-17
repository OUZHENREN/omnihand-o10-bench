"""脚本冒烟：保证所有 shell 脚本语法正确、关键脚本参数行为不变（无需真机）。"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "scripts"

SHELL_SCRIPTS = sorted(SCRIPTS.glob("*.sh"))


def _bash_n(script: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", "-n", str(script)],
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.skipif(shutil.which("bash") is None, reason="需要 bash")
@pytest.mark.parametrize("script", SHELL_SCRIPTS, ids=lambda p: p.name)
def test_shell_scripts_parse(script: Path):
    result = _bash_n(script)
    assert result.returncode == 0, f"{script.name} 语法错误：\n{result.stderr}"


@pytest.mark.skipif(shutil.which("bash") is None, reason="需要 bash")
def test_bringup_help_and_bad_arg():
    helper = SCRIPTS / "bringup_can.sh"
    help_result = subprocess.run(
        ["bash", str(helper), "--help"], capture_output=True, text=True, check=False
    )
    assert help_result.returncode == 0
    assert "--attach-only" in help_result.stdout

    bad_result = subprocess.run(
        ["bash", str(helper), "--bogus"], capture_output=True, text=True, check=False
    )
    assert bad_result.returncode == 2
