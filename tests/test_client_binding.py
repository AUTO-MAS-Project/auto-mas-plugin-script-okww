import pytest
from auto_mas_core import GameEntry
from auto_mas_core.host.config import RefField

from okww_adapter.client_binding import AccountClientBinding, ClientBinding


@pytest.mark.asyncio
async def test_client_options_and_account_inheritance():
    client = GameEntry.build(payload={"info": {"type": "client"}})
    emulator = GameEntry.build(payload={"info": {"type": "emulator"}})
    await client.activate()
    await emulator.activate()
    for binding in (ClientBinding, AccountClientBinding):
        spec = next(
            item
            for item in binding.model_fields["game_id"].metadata
            if isinstance(item, RefField)
        )
        assert spec.accepts(client)
        assert not spec.accepts(emulator)
        assert spec.default == "-"
        assert ("@parent" in spec.allow_values) == (binding is AccountClientBinding)
        assert spec.on_delete_callback is not None


@pytest.mark.asyncio
async def test_missing_device_never_closes_game():
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from okww_adapter.AutoProxy import AutoProxyTask
    from okww_adapter.expander import OkwwExpander

    worker = SimpleNamespace(
        device=None,
        user_info=object(),
        _kill_okww_process=AsyncMock(return_value=True),
        _game_management_enabled=lambda: True,
        _kill_game_process=AsyncMock(),
    )
    await AutoProxyTask._confirm_stopped(worker)
    worker._kill_game_process.assert_not_awaited()
    expander = SimpleNamespace(
        script_config=SimpleNamespace(game_options=SimpleNamespace(enabled=True)),
        record_user_state=AsyncMock(),
    )
    await OkwwExpander._run_proxy(expander, worker)
    worker.participants = [worker.user_info, object()]
    await OkwwExpander._run_proxy(expander, worker)
    assert expander.record_user_state.await_count == 3


def _make_check_account_worker(tmp_path):
    from types import SimpleNamespace

    root = tmp_path / "ok-ww"
    config_dir = root / "data/apps/ok-ww/working/configs"
    config_dir.mkdir(parents=True)
    (root / "ok-ww.exe").touch()
    (root / "data/apps/ok-ww/app.json").write_text("{}", encoding="utf-8")
    (config_dir / "DailyTask.json").write_text("{}", encoding="utf-8")
    return SimpleNamespace(
        device=None,
        script_config=SimpleNamespace(
            info=SimpleNamespace(root_path=root),
            game_options=SimpleNamespace(enabled=True),
        ),
        cur_user_config=SimpleNamespace(
            info=SimpleNamespace(
                remained_day=-1,
                plan_mode="Fixed",
                mode="native",
                server="国服",
            )
        ),
        expander=SimpleNamespace(daily_limit_skip_reason=lambda _user: None),
        _build_run_arguments=lambda: [],
        _game_launch_type=lambda: "Client",
        game_process_path=None,
        launcher_path=None,
        _fallback_notice=None,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "exe_name",
    ["Wuthering Waves.exe", "launcher.exe", "client-win64-shipping.exe"],
)
async def test_check_account_rejects_non_client_executable(
    tmp_path, monkeypatch, exe_name
):
    from okww_adapter import AutoProxy as auto_proxy

    wrong_exe = tmp_path / exe_name
    wrong_exe.touch()
    monkeypatch.setattr(
        auto_proxy, "client_executable_path", lambda *_a, **_kw: str(wrong_exe)
    )
    monkeypatch.setattr(auto_proxy, "client_launcher_path", lambda *_a, **_kw: "")
    worker = _make_check_account_worker(tmp_path)

    reason = await auto_proxy.AutoProxyTask.check_account(worker)

    assert "游戏管理" in reason
    assert r"Client\Binaries\Win64\Client-Win64-Shipping.exe" in reason
    assert "launcher.exe" in reason
    assert "启动器栏" in reason
    assert worker.game_process_path is None


@pytest.mark.asyncio
async def test_check_account_rejects_missing_client_executable(tmp_path, monkeypatch):
    from okww_adapter import AutoProxy as auto_proxy

    missing_exe = (
        tmp_path / "Client" / "Binaries" / "Win64" / "Client-Win64-Shipping.exe"
    )
    monkeypatch.setattr(
        auto_proxy, "client_executable_path", lambda *_a, **_kw: str(missing_exe)
    )
    monkeypatch.setattr(auto_proxy, "client_launcher_path", lambda *_a, **_kw: "")
    worker = _make_check_account_worker(tmp_path)

    reason = await auto_proxy.AutoProxyTask.check_account(worker)

    assert "不存在" in reason
    assert "游戏管理" in reason
    assert r"Client\Binaries\Win64\Client-Win64-Shipping.exe" in reason
    assert worker.game_process_path is None


@pytest.mark.asyncio
async def test_check_account_accepts_exact_client_executable(tmp_path, monkeypatch):
    from okww_adapter import AutoProxy as auto_proxy

    client_exe = (
        tmp_path / "Client" / "Binaries" / "Win64" / "Client-Win64-Shipping.exe"
    )
    client_exe.parent.mkdir(parents=True)
    client_exe.touch()
    monkeypatch.setattr(
        auto_proxy, "client_executable_path", lambda *_a, **_kw: str(client_exe)
    )
    monkeypatch.setattr(auto_proxy, "client_launcher_path", lambda *_a, **_kw: "")
    worker = _make_check_account_worker(tmp_path)

    reason = await auto_proxy.AutoProxyTask.check_account(worker)

    assert reason == "Pass"
    assert worker.game_process_path == client_exe
