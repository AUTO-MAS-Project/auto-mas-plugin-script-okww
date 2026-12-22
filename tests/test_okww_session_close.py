import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, Mock, call

import pytest

from okww_adapter import ScriptConfig


@pytest.fixture
def session(monkeypatch):
    task = object.__new__(ScriptConfig.ScriptConfigTask)
    task.root_path = Path("install")
    task.exe_path = task.root_path / "ok-ww.exe"
    task.process_manager = AsyncMock()
    task.expander = Mock()
    process = AsyncMock()
    monkeypatch.setattr(ScriptConfig, "process", process)
    return task, process.is_process_stopped


@pytest.mark.asyncio
async def test_delayed_pythonw_exit(session):
    task, stopped = session
    stopped.side_effect = [True, False, True, False, True, True]

    await task._kill_processes()

    checks = [
        call(task.exe_path, all_sessions=True),
        call(task.root_path / ScriptConfig._OKWW_REL_PYTHONW, all_sessions=True),
    ]
    assert stopped.await_args_list == checks * 3
    task.expander.hold_snapshot.assert_not_called()


@pytest.mark.asyncio
async def test_process_still_running_at_timeout(session, monkeypatch):
    task, stopped = session
    stopped.return_value = False
    monkeypatch.setattr(ScriptConfig, "_STOP_TIMEOUT", 0.05)
    monkeypatch.setattr(ScriptConfig, "_STOP_POLL_INTERVAL", 0.005)

    with pytest.raises(RuntimeError, match="保留原始快照") as error:
        await task._kill_processes()

    assert isinstance(error.value.__cause__, TimeoutError)
    task.expander.hold_snapshot.assert_called_once_with()


@pytest.mark.asyncio
async def test_unknown_process_state(session):
    task, stopped = session
    stopped.side_effect = OSError()

    with pytest.raises(RuntimeError, match="保留原始快照"):
        await task._kill_processes()

    task.expander.hold_snapshot.assert_called_once_with()


@pytest.mark.asyncio
async def test_cancel_while_waiting_for_exit(session):
    task, stopped = session
    stopped.return_value = False
    closing = asyncio.create_task(task._kill_processes())
    await asyncio.sleep(0)
    closing.cancel()

    with pytest.raises(asyncio.CancelledError):
        await closing

    stopped.assert_awaited()
    task.expander.hold_snapshot.assert_called_once_with()
