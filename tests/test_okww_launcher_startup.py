"""上游启动器写出终态错误后，本次任务立即结束等待。"""

import asyncio
from unittest.mock import AsyncMock

import pytest
from auto_mas_core.host.utils import ProcessInfo, ProcessManager

from okww_adapter.tools.startup import start_okww


@pytest.mark.asyncio
@pytest.mark.parametrize("value", ["one&two", "%PATH%", 'a"b', "a\nb"])
async def test_portable_refuses_shell_syntax_before_start(tmp_path, value):
    manager = AsyncMock(spec=ProcessManager)
    with pytest.raises(ValueError, match="特殊字符"):
        await start_okww(
            manager,
            tmp_path / "ok-ww.cmd",
            ["--extra", value],
            target=ProcessInfo(name="pythonw.exe"),
            on_log=AsyncMock(),
        )
    manager.open_process.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "terminal,detail",
    [
        (
            "Update to version v1.5.10 failed: Command failed (python.exe -m pip install -r requirements.txt): exit code: 2",
            "2",
        ),
        (
            "Update completed, but its state could not be saved: access denied",
            "无法保存升级结果",
        ),
    ],
)
async def test_launcher_failure_stops_waiting(tmp_path, monkeypatch, terminal, detail):
    logs = tmp_path / "logs"
    logs.mkdir()
    manager = ProcessManager()
    target = ProcessInfo(name="okww-test-does-not-exist.exe")

    async def launch(*args):
        (logs / "app.2026-11-24").write_text(
            f"pyappify_lib::emitter: ERROR [ok-ww]: {terminal}\n", encoding="utf-8"
        )

    async def waiting(*args, **kwargs):
        await asyncio.Event().wait()

    monkeypatch.setattr(manager, "open_process", launch)
    monkeypatch.setattr(manager, "search_process", waiting)
    with pytest.raises(RuntimeError, match=detail):
        await asyncio.wait_for(
            start_okww(
                manager, tmp_path / "ok-ww.exe", [], target=target, on_log=waiting
            ),
            timeout=2,
        )
