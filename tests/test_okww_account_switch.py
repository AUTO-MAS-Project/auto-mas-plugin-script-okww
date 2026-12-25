"""用独立的截图序号和采样像素回放鸣潮切号过程。"""

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from okww_adapter.tools import account_switch as switch

_TITLE = ("130＊***6220 进入游戏", (700, 60, 300, 40))
_MASK = ("130****6220", (700, 60, 150, 40))
_ENTER = ("进 入游戏", (900, 60, 100, 40))
_LOGIN = ("其他 登录方式", (850, 740, 200, 32))
_MENU = ("点击连接", (850, 920, 160, 40))
_NEWS = ("推荐公告资讯", (450, 170, 260, 32))
_PROMPT = ("更新完成，游戏即将重启。", (720, 490, 480, 40))
_CONFIRM = ("确 认", (1080, 610, 80, 40))
_OVERLAY = (1660, 910, 200, 40)
_ACCOUNT = ("130****6220", (830, 420, 200, 40))
_TARGET = ("131****7389", (830, 510, 200, 40))


@pytest.fixture
def replay(monkeypatch):
    def setup(frames, *, static=False):
        run = SimpleNamespace(now=0.0, captures=[], reads=[], clicks=[], escapes=[])

        def sleep(seconds):
            run.now += seconds

        def capture(hwnd, *, activate):
            assert not activate
            index = len(run.captures)
            run.captures.append(hwnd)
            # 第二个像素编码帧号，不参与 40 像素步长的签名。
            return np.array([[0 if static else index, index]])

        def ocr(frame, roi=None):
            index = int(frame[0, 1])
            run.reads.append((index, roi, run.now))
            # 故意保留框外干扰项，验证按全帧坐标过滤。
            return frames[min(index, len(frames) - 1)]

        def click(hwnd, box, *, after_sleep):
            x, y, w, h = box
            run.clicks.append((hwnd, x + w / 2, y + h / 2, len(run.captures)))
            sleep(after_sleep)

        monkeypatch.setattr(
            switch, "time", SimpleNamespace(monotonic=lambda: run.now, sleep=sleep)
        )
        monkeypatch.setattr(switch, "_capture_window", capture)
        monkeypatch.setattr(switch, "_tool_ocr", SimpleNamespace(ocr_image=ocr))
        monkeypatch.setattr(switch, "_click_box", click)
        monkeypatch.setattr(switch, "_activate_window", lambda hwnd: None)
        monkeypatch.setattr(
            switch, "_press_escape", lambda hwnd: run.escapes.append(len(run.captures))
        )
        monkeypatch.setattr(
            switch, "_wait_game_restart", lambda hwnd, log, *, client_path: hwnd + 1
        )
        return run

    return setup


def wait():
    return switch._wait_for_actionable_state(
        1, lambda _: None, client_path=Path("client.exe")
    )


@pytest.mark.parametrize(
    "items",
    [
        [_MASK, ("进入游戏模式", _ENTER[1])],
        [_MASK, ("进入游戏", _OVERLAY)],
        [_ENTER, ("130****6220", (700, 180, 120, 30))],
        [_ENTER, ("130****6220", (1050, 60, 120, 30))],
        [("130****6220进入游戏模式", _TITLE[1])],
        [_ENTER],
        [_TITLE, ("健康游戏忠告", _MENU[1])],
        [_TITLE, ("请在游戏前详阅", _MENU[1])],
        [_PROMPT, ("确认", _OVERLAY), ("确认操作", _CONFIRM[1]), _TITLE, _LOGIN],
        [
            ("登录状态异常", _MENU[1]),
            ("点击连接", _OVERLAY),
            ("资讯", _OVERLAY),
            ("其他登录方式", _OVERLAY),
        ],
    ],
)
def test_invalid_frames_never_trigger_actions(replay, items):
    run = replay([items, items, [_LOGIN], [_LOGIN]])
    assert wait() == (1, "login_page")
    assert len(run.captures) == 4
    assert not run.clicks and not run.escapes


@pytest.mark.parametrize(("second", "x"), [([_TITLE], 940), ([_ENTER, _MASK], 950)])
def test_static_title_refresh_uses_second_box_and_fresh_login_reads(replay, second, x):
    overlay = [("进入游戏模式", _OVERLAY), ("适龄提示", (30, 30, 80, 20))]
    run = replay(
        [[], [], [], [_TITLE, *overlay], [*overlay, *second], [_LOGIN], [_LOGIN]],
        static=True,
    )
    assert (
        switch._switch_to_login(1, lambda _: None, client_path=Path("client.exe")) == 1
    )
    assert run.clicks == [(1, x, 80, 5)]
    for roi in (None, switch._LOGIN_ROI):
        assert [t for _, region, t in run.reads if region == roi] == pytest.approx(
            [0, 9, 9.6, 12.6, 13.2]
        )


def test_static_stall_ignores_ocr_refresh(replay):
    run = replay([[]], static=True)
    assert wait() == (1, "unknown")
    assert run.now == 60
    assert [t for _, roi, t in run.reads if roi is None] == list(range(0, 60, 9))


def test_interrupted_candidates_do_not_trigger_actions(replay):
    run = replay(
        [
            [_TITLE],
            [_NEWS],
            [_PROMPT, _CONFIRM],
            [_LOGIN],
            [_MENU],
            [("登录 状态", (460, 200, 160, 30))],
        ],
        static=True,
    )
    assert wait() == (1, "logged_in_menu")
    assert len(run.captures) == 6
    assert not run.clicks and not run.escapes


def test_restart_requires_own_samples_in_new_window(replay):
    first = [_PROMPT, ("确认", (710, 610, 80, 40)), _NEWS, _LOGIN]
    run = replay(
        [
            first,
            [*first, _CONFIRM, ("确认", _OVERLAY)],
            [_NEWS, _LOGIN],
            [_NEWS, _LOGIN],
            [_LOGIN, _MENU],
            [_LOGIN],
        ],
        static=True,
    )
    assert wait() == (2, "login_page")
    assert run.captures == [1, 1, 2, 2, 2, 2]
    assert run.clicks == [(1, 1120, 630, 2)]
    assert run.escapes == [4]


def test_busy_suppresses_escape_and_survives_stall(replay):
    download = [("正在下载：1/3", _MENU[1]), _NEWS, _LOGIN]
    compile_frame = [("正在编译着色器 10%", _MENU[1]), _NEWS]
    run = replay([download] * 21 + [compile_frame] * 3 + [[_LOGIN]] * 2, static=True)
    assert wait() == (1, "login_page")
    assert run.now == pytest.approx(72.6)
    assert not run.escapes


def test_title_click_after_long_download_allows_static_transition(replay):
    download = [("正在下载：1/3", _MENU[1])]
    run = replay([download] * 24 + [[_TITLE], [_TITLE], [], [_LOGIN]], static=True)
    assert wait() == (1, "login_page")
    assert run.clicks == [(1, 940, 80, 26)]
    assert run.now == pytest.approx(85.2)


def test_busy_single_miss_survives_static_stall(replay):
    download = [("正在下载：1/3", _MENU[1])]
    # 0..69s 静止下载，第 72s 漏读一帧后恢复下载，再进登录页不应在 72s 误判卡死。
    run = replay(
        [download] * 24 + [[], [], []] + [download] * 3 + [[_LOGIN], [_LOGIN]],
        static=True,
    )
    assert wait() == (1, "login_page")
    assert not run.escapes


def test_long_download_after_title_click_does_not_swallow_login(replay):
    download = [("正在下载：1/3", _MENU[1])]
    run = replay(
        [[_TITLE], [_TITLE]] + [download] * 31 + [[_LOGIN], [_LOGIN]],
        static=True,
    )
    assert wait() == (1, "login_page")
    assert len(run.clicks) == 1


def test_alternating_busy_and_unknown_still_hits_hard_limit(replay, monkeypatch):
    monkeypatch.setattr(switch, "_IN_GAME_BUSY_LIMIT_SECONDS", 12.0)
    monkeypatch.setattr(switch, "_IN_GAME_UPDATE_TIMEOUT", 1800.0)
    download = [("正在下载：1/3", _MENU[1])]
    run = replay([download, []] * 10)
    assert wait() == (1, "unknown")
    assert run.now == pytest.approx(12.0)


def test_console_busy_log_does_not_block_login_while_bottom_progress_still_waits(
    replay,
):
    # 边缘及底栏位置出现调度台自身日志时不得压住真实登录页；底部真实下载进度仍优先等待。
    top_log = ("游戏内「正在下载」进行中，等待完成...", (200, 80, 500, 30))
    bottom_log = ("检测到游戏内「正在下载」，将持续等待...", _MENU[1])
    real_busy = ("正在下载：1/3", _MENU[1])
    run = replay(
        [[real_busy, _LOGIN], [top_log, bottom_log, _LOGIN], [top_log, _LOGIN]]
    )
    assert wait() == (1, "login_page")
    assert len(run.captures) == 3
    assert not run.escapes


def test_confirmation_checks_maintenance_before_click(replay):
    run = replay([[_TITLE], [_TITLE, ("服务器未开放", _MENU[1])]], static=True)
    with pytest.raises(switch.GameMaintenanceDetected):
        wait()
    assert not run.clicks


def test_stop_during_verification_prevents_action(replay):
    run = replay([[_TITLE]])
    token = switch._stop_event.set(SimpleNamespace(wait=lambda seconds: seconds > 0))
    try:
        with pytest.raises(switch._SwitchStopped):
            wait()
    finally:
        switch._stop_event.reset(token)
    assert run.captures == [1] and not run.clicks


def test_action_limits_and_pending_timeout(replay, monkeypatch):
    run = replay([[_NEWS]], static=True)
    assert wait() == (1, "unknown")
    assert len(run.escapes) == switch._ANNOUNCEMENT_ESCAPE_LIMIT
    run = replay([[_PROMPT, _CONFIRM]], static=True)
    assert wait() == (1 + switch._MAX_GAME_RESTARTS, "unknown")
    assert len(run.clicks) == switch._MAX_GAME_RESTARTS
    monkeypatch.setattr(switch, "_TITLE_FOLLOW_SECONDS", 4)
    run = replay([[_TITLE], [_TITLE], [_TITLE], [_NEWS], [_TITLE]], static=True)
    assert wait() == (1, "unknown")
    assert len(run.clicks) == 1 and run.now < 6


def test_title_follow_timeout_still_accepts_actionable_login_state(replay, monkeypatch):
    monkeypatch.setattr(switch, "_TITLE_FOLLOW_SECONDS", 3.5)
    # 点击标题（0.6s）后 3.6s 首次命中登录页、复核跨过 3.5s 期限，以及 6.6s 才首次出现主菜单均应直接返回。
    run = replay([[_TITLE], [_TITLE], [_LOGIN], [_LOGIN]], static=True)
    assert wait() == (1, "login_page")
    assert len(run.clicks) == 1
    assert run.now == pytest.approx(4.2)
    run = replay([[_TITLE], [_TITLE], [], [_MENU], [_MENU]])
    assert wait() == (1, "logged_in_menu")
    assert len(run.clicks) == 1
    assert run.now == pytest.approx(7.2)


@pytest.mark.parametrize("limit", ["_IN_GAME_STALL_SECONDS", "_IN_GAME_UPDATE_TIMEOUT"])
def test_changing_candidates_cannot_extend_deadlines(replay, monkeypatch, limit):
    monkeypatch.setattr(switch, limit, 3)
    run = replay([[_MENU], [_LOGIN]] * 4, static=True)
    assert wait() == (1, "unknown")
    assert run.now == pytest.approx(3)


def test_selection_filters_overlays_and_waits_for_panel_disappearance(replay):
    overlay = [("131****7389", _OVERLAY), ("登录", _OVERLAY)]
    collapsed = [*overlay, _ACCOUNT]
    expanded = [*collapsed, _TARGET]
    selected = [
        *overlay,
        ("130****6220", _TARGET[1]),
        ("131****7389", _ACCOUNT[1]),
        _LOGIN,
        ("登录失败", _CONFIRM[1]),
        ("登 录", (920, 620, 80, 30)),
    ]
    run = replay(
        [collapsed, expanded, expanded, selected, selected, [], [_ACCOUNT], [], []]
    )
    switch._select_and_login(1, "7389", lambda _: None)
    assert run.clicks == [(1, 930, 440, 1), (1, 930, 530, 3), (1, 960, 635, 5)]
    assert len(run.captures) == 9


def test_logout_requires_exact_dialog_button():
    noise = [
        ("确认登出", _OVERLAY),
        ("确认登出账号？", _PROMPT[1]),
        ("登出", _CONFIRM[1]),
    ]
    assert switch._find_confirm_logout_box(noise) is None
    assert (
        switch._find_confirm_logout_box([*noise, ("确认 登出", _CONFIRM[1])])
        == _CONFIRM[1]
    )
