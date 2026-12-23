"""官方启动器需人工确认弹窗与更新卡滞快速失败契约。"""

import asyncio
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from app.task.history_core import TaskHistorySession
from auto_mas_core.host.core import Config
from tests.support.scheduler import create_runtime_tree

from okww_adapter import AutoProxy
from okww_adapter.config import OkwwConfig, OkwwUserConfig
from okww_adapter.expander import OkwwExpander
from okww_adapter.tools import launcher_start
from okww_adapter.tools.installation import NativeSnapshot


def _stub_launcher_env(monkeypatch, tmp_path, *, read_texts):
    monkeypatch.chdir(tmp_path)
    clock = SimpleNamespace(now=0.0)
    clicks: list[tuple[int, tuple[int, int, int, int]]] = []
    screenshots: list[int | None] = []

    def sleep(seconds: float) -> None:
        clock.now += seconds

    monkeypatch.setattr(launcher_start, "IS_WINDOWS", True)
    monkeypatch.setattr(launcher_start, "pyautogui", SimpleNamespace(), raising=False)
    monkeypatch.setattr(
        launcher_start,
        "win32gui",
        SimpleNamespace(error=OSError, GetForegroundWindow=lambda: 10),
        raising=False,
    )
    monkeypatch.setattr(
        launcher_start,
        "win32process",
        SimpleNamespace(GetWindowThreadProcessId=lambda hwnd: (0, hwnd + 100)),
        raising=False,
    )
    monkeypatch.setattr(
        launcher_start,
        "time",
        SimpleNamespace(monotonic=lambda: clock.now, sleep=sleep),
    )
    monkeypatch.setattr(launcher_start, "dismiss_screensaver", lambda **_: None)
    monkeypatch.setattr(launcher_start, "_activate_window", lambda _hwnd, **_: None)
    monkeypatch.setattr(launcher_start, "_describe_window", lambda _hwnd: "")
    monkeypatch.setattr(launcher_start, "_find_launcher_hwnd", lambda _path: 10)
    monkeypatch.setattr(launcher_start, "_read_texts", read_texts)
    monkeypatch.setattr(
        launcher_start, "read_wuthering_waves_launcher_selection", lambda _path: None
    )
    monkeypatch.setattr(
        launcher_start,
        "_click_box",
        lambda hwnd, box, **_: clicks.append((hwnd, box)),
    )
    monkeypatch.setattr(
        launcher_start,
        "_save_error_screenshot",
        lambda hwnd: screenshots.append(hwnd),
    )
    monkeypatch.setattr(launcher_start, "find_client_pids", lambda *_: set())
    monkeypatch.setattr(launcher_start, "_find_game_hwnd", lambda pids=None: None)
    return clock, clicks, screenshots


def test_update_choice_popup_reports_immediately_without_auto_confirm(
    monkeypatch, tmp_path
):
    """点击「更新」后弹出「更新游戏提醒」时，不代用户点「开始更新」，立即报错并留图。"""
    update_box = (1627, 940, 64, 34)
    start_update_box = (1249, 752, 81, 27)
    popup_items = [
        ("更新游戏提醒", (565, 316, 160, 26)),
        ("全量", (588, 512, 51, 26)),
        ("精简", (990, 510, 55, 30)),
        ("开始更新", start_update_box),
        ("更新", update_box),
    ]

    def read_texts(_hwnd):
        return [("更新", update_box)] if not clicks else popup_items

    clock, clicks, screenshots = _stub_launcher_env(
        monkeypatch, tmp_path, read_texts=read_texts
    )

    with pytest.raises(
        launcher_start.LauncherManualActionRequired,
        match="更新游戏提醒.*重新打开官方启动器，完成更新后再运行",
    ):
        launcher_start.start_game_via_launcher(
            launcher_path=Path("launcher.exe"),
            update_only=True,
            on_log=lambda _: None,
        )

    assert clicks == [(10, update_box)]
    assert clock.now < 10
    assert screenshots == [10]


def test_unknown_translucent_popup_fails_fast_after_update_retries(
    monkeypatch, tmp_path
):
    """未知半透明弹窗遮挡导致「更新」补点耗尽仍未下载时，立即报错而不干等 2 小时。"""
    update_box = (1627, 940, 64, 34)
    clock, clicks, screenshots = _stub_launcher_env(
        monkeypatch,
        tmp_path,
        read_texts=lambda _hwnd: [
            ("未知提醒弹窗", (720, 340, 160, 26)),
            ("更新", update_box),
        ],
    )

    with pytest.raises(
        launcher_start.LauncherManualActionRequired,
        match="仍未开始下载.*重新打开官方启动器，完成更新后再运行",
    ):
        launcher_start.start_game_via_launcher(
            launcher_path=Path("launcher.exe"),
            update_only=True,
            on_log=lambda _: None,
        )

    assert len(clicks) == 1 + launcher_start._UPDATE_CLICK_RETRY_LIMIT
    assert clock.now < launcher_start._UPDATE_START_TIMEOUT
    assert screenshots == [10]


def test_unknown_opaque_popup_blocking_action_roi_times_out_within_start_window(
    monkeypatch, tmp_path
):
    """未知不透明弹窗完全遮住右下角动作区时，在启动下载时限内报错，不干等 2 小时。"""
    update_box = (1627, 940, 64, 34)

    def read_texts(_hwnd):
        return (
            [("更新", update_box)]
            if not clicks
            else [("请确认磁盘空间", (700, 420, 200, 26))]
        )

    clock, clicks, screenshots = _stub_launcher_env(
        monkeypatch, tmp_path, read_texts=read_texts
    )

    with pytest.raises(
        launcher_start.LauncherManualActionRequired,
        match="长时间未进入下载状态.*重新打开官方启动器，完成更新后再运行",
    ):
        launcher_start.start_game_via_launcher(
            launcher_path=Path("launcher.exe"),
            update_only=True,
            on_log=lambda _: None,
        )

    assert clicks == [(10, update_box)]
    assert clock.now <= launcher_start._UPDATE_START_TIMEOUT + 5
    assert screenshots == [10]


def test_normal_download_extends_deadline_past_start_window(monkeypatch, tmp_path):
    """点击「更新」后正常进入下载/校验态时，超过 120s 仍可动态续延直至完成。"""
    update_box = (1627, 940, 64, 34)
    start_box = (1598, 942, 121, 31)

    def read_texts(_hwnd):
        if not clicks:
            return [("更新", update_box)]
        if clock.now < 200:
            pct = int(clock.now / 2)
            return [
                ("下载中", (1620, 940, 90, 30)),
                (f"{pct}%", (1500, 900, 60, 20)),
            ]
        return [("进入游戏", start_box)]

    clock, clicks, screenshots = _stub_launcher_env(
        monkeypatch, tmp_path, read_texts=read_texts
    )

    result = launcher_start.start_game_via_launcher(
        launcher_path=Path("launcher.exe"),
        update_only=True,
        on_log=lambda _: None,
    )

    assert result is None
    assert clicks == [(10, update_box)]
    assert clock.now >= 200
    assert screenshots == []


def test_update_ready_near_start_deadline_completes_stable_window(
    monkeypatch, tmp_path
):
    """接近 120s 截止时间才首次看到「进入游戏」时，允许跑完 10s 稳定观察。"""
    update_box = (1627, 940, 64, 34)
    start_box = (1598, 942, 121, 31)

    def read_texts(_hwnd):
        if not clicks:
            return [("更新", update_box)]
        if clock.now < 115:
            return []
        return [("进入游戏", start_box)]

    clock, clicks, screenshots = _stub_launcher_env(
        monkeypatch, tmp_path, read_texts=read_texts
    )

    result = launcher_start.start_game_via_launcher(
        launcher_path=Path("launcher.exe"),
        update_only=True,
        on_log=lambda _: None,
    )

    assert result is None
    assert clicks == [(10, update_box)]
    assert clock.now >= 125
    assert screenshots == []


def test_ready_flicker_near_deadline_restores_original_deadline(monkeypatch, tmp_path):
    """接近截止时间闪现「进入游戏」后又失去就绪态时，立即恢复原截止时间而非无限续时。"""
    update_box = (1627, 940, 64, 34)
    start_box = (1598, 942, 121, 31)

    def read_texts(_hwnd):
        if not clicks:
            return [("更新", update_box)]
        if 115 <= clock.now < 121:
            return [("进入游戏", start_box)]
        return []

    clock, clicks, screenshots = _stub_launcher_env(
        monkeypatch, tmp_path, read_texts=read_texts
    )

    with pytest.raises(
        launcher_start.LauncherManualActionRequired,
        match="长时间未进入下载状态.*重新打开官方启动器，完成更新后再运行",
    ):
        launcher_start.start_game_via_launcher(
            launcher_path=Path("launcher.exe"),
            update_only=True,
            on_log=lambda _: None,
        )

    assert clicks == [(10, update_box)]
    assert clock.now <= launcher_start._UPDATE_START_TIMEOUT + 3
    assert screenshots == [10]


def test_plain_tip_overlay_without_close_button_times_out_at_deadline(
    monkeypatch, tmp_path
):
    """普通「提示」遮罩未识别到关闭按钮时，不得穿透用底层「进入游戏」反复续期。"""
    start_box = (1598, 942, 121, 31)
    clock, clicks, screenshots = _stub_launcher_env(
        monkeypatch,
        tmp_path,
        read_texts=lambda _hwnd: [
            ("提示", (900, 360, 60, 26)),
            ("进入游戏", start_box),
        ],
    )

    with pytest.raises(RuntimeError, match="等待鸣潮启动器确认更新完成超时"):
        launcher_start.start_game_via_launcher(
            launcher_path=Path("launcher.exe"),
            update_only=True,
            on_log=lambda _: None,
        )

    assert clicks == []
    assert clock.now <= launcher_start._FIND_BUTTON_TIMEOUT + 2
    assert screenshots == [10]


@pytest.mark.asyncio
async def test_auto_proxy_does_not_retry_on_manual_launcher_action(
    tmp_path, monkeypatch
):
    """遇到需人工确认的启动器弹窗时，AutoProxy 直接标异常退出，不再白跑重试。"""
    uid = uuid.uuid4()
    root, script, user = await create_runtime_tree(user_id=str(uid))
    install = tmp_path / "install"
    (install / "data/apps/ok-ww/working/configs").mkdir(parents=True)
    (install / "ok-ww.exe").touch()
    (install / "data/apps/ok-ww/app.json").write_text(
        '{"current_version":"v3.8.0"}', encoding="utf-8"
    )
    (tmp_path / "mas").mkdir()
    monkeypatch.chdir(tmp_path / "mas")
    monkeypatch.setattr(Config, "data_path", tmp_path / "data")
    config = OkwwConfig()
    await config.activate()
    config.info.root_path = install
    config.run.run_times_limit = 3
    config.game_options.enabled = True
    await config.commit()
    account = OkwwUserConfig()
    await account.activate()
    account.info.mode = "native"
    account.notify.push_log_mode = "关闭"
    await account.commit()
    expander = OkwwExpander(script, config)
    expander.snapshot = NativeSnapshot(install)
    expander.history = TaskHistorySession(root)
    proxy = AutoProxy.AutoProxyTask(expander, user, account, device=SimpleNamespace())
    proxy.game_manager = object()

    attempts = 0

    async def fail_with_popup():
        nonlocal attempts
        attempts += 1
        raise launcher_start.LauncherManualActionRequired(
            "鸣潮官方启动器弹出「更新游戏提醒」，请先在官方启动器中手动确认后再运行"
        )

    monkeypatch.setattr(proxy, "_mas_launch_game_before_task", fail_with_popup)
    monkeypatch.setattr(proxy, "_confirm_stopped", AsyncMock())
    monkeypatch.setattr(AutoProxy.Notify, "send_notice", AsyncMock())

    await asyncio.wait_for(proxy.main_task(), timeout=5)

    assert attempts == 1
    assert user.status == "异常"
    assert len(user.logs) == 1
    assert "更新游戏提醒" in next(iter(user.logs.values())).status
