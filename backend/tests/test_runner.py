"""Subprocess execution: capture, exit codes, timeouts and cancellation.

The real nmap binary is not required. Substituting the Python interpreter as
the executable exercises the same ``create_subprocess_exec`` code path — the
point under test is process handling, not nmap itself.
"""

from __future__ import annotations

import asyncio
import sys

import pytest

from app.scanner import runner
from app.scanner.runner import NmapNotFoundError, run_nmap


@pytest.fixture
def fake_nmap(monkeypatch: pytest.MonkeyPatch):
    """Point the runner at the Python interpreter instead of nmap."""
    monkeypatch.setattr(runner, "resolve_executable", lambda: sys.executable)


@pytest.mark.asyncio
class TestProcessExecution:
    async def test_captures_stdout(self, fake_nmap) -> None:
        result = await run_nmap(["-c", "print('<nmaprun/>')"])
        assert result.succeeded
        assert result.stdout.strip() == "<nmaprun/>"
        assert result.returncode == 0
        assert not result.timed_out

    async def test_captures_stderr_separately(self, fake_nmap) -> None:
        result = await run_nmap(
            ["-c", "import sys; sys.stderr.write('permission denied'); print('out')"]
        )
        assert result.stdout.strip() == "out"
        assert "permission denied" in result.stderr

    async def test_reports_non_zero_exit(self, fake_nmap) -> None:
        result = await run_nmap(["-c", "import sys; sys.exit(3)"])
        assert result.returncode == 3
        assert not result.succeeded

    async def test_records_duration(self, fake_nmap) -> None:
        result = await run_nmap(["-c", "pass"])
        assert result.duration_seconds >= 0
        assert result.command[0] == sys.executable

    async def test_arguments_are_passed_as_argv_not_a_shell_string(self, fake_nmap) -> None:
        """A shell metacharacter must arrive as literal text, not be interpreted."""
        result = await run_nmap(["-c", "import sys; print(sys.argv[1])", "; echo pwned"])
        assert result.stdout.strip() == "; echo pwned"
        assert "pwned\n" not in result.stdout.replace("; echo pwned", "")


@pytest.mark.asyncio
class TestTimeout:
    async def test_terminates_a_process_that_overruns(self, fake_nmap) -> None:
        result = await run_nmap(["-c", "import time; time.sleep(30)"], timeout_seconds=1)
        assert result.timed_out
        assert not result.succeeded

    async def test_returns_promptly_after_the_timeout(self, fake_nmap) -> None:
        result = await run_nmap(["-c", "import time; time.sleep(30)"], timeout_seconds=1)
        # Terminate + grace period; anything near 30s means the kill failed.
        assert result.duration_seconds < 10


@pytest.mark.asyncio
class TestCancellation:
    async def test_cancelling_stops_the_subprocess(self, fake_nmap) -> None:
        task = asyncio.create_task(run_nmap(["-c", "import time; time.sleep(30)"]))
        await asyncio.sleep(0.3)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task


@pytest.mark.asyncio
class TestMissingExecutable:
    async def test_raises_a_clear_error_when_nmap_is_absent(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(
            type(runner.settings), "nmap_executable", property(lambda self: None)
        )
        with pytest.raises(NmapNotFoundError, match="not found on PATH"):
            await run_nmap(["-sV", "10.0.0.1"])

    async def test_get_version_returns_none_when_absent(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(
            type(runner.settings), "nmap_executable", property(lambda self: None)
        )
        assert await runner.get_version() is None
