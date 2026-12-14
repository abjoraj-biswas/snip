"""Runs a file of real-window test cases in its own Python process.

The windows those cases open (and what Tk and AppKit keep running for them)
then can't slow down or disturb the tests that come after. If the process
hangs, every thread's stack is printed (faulthandler) and the test fails.
"""
import os
import signal
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent


def run(filename: str, timeout: float = 120) -> None:
    proc = subprocess.Popen(
        [sys.executable, "-X", "faulthandler", "-m", "pytest", "-v", "-s", "-p", "no:cacheprovider",
         str(HERE / filename)],
        cwd=HERE.parents[1], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        if hasattr(signal, "SIGABRT") and sys.platform != "win32":
            proc.send_signal(signal.SIGABRT)  # faulthandler prints all stacks
        else:
            proc.kill()
        out, _ = proc.communicate()
        pytest.fail(f"{filename} hung:\n{out[-8000:]}")
    if proc.returncode == 0 and " passed" not in out:  # every case skipped
        pytest.skip(f"no display for {filename}:\n{out[-3000:]}")
    assert proc.returncode == 0, out[-6000:]
