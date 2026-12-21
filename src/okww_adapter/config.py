"""托管与账号使用原有字段和集合标识。"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Annotated, Any, ClassVar, Literal
from uuid import UUID

from auto_mas_core import (
    Config,
    Plugin,
    ScriptEntry,
    TagItem,
    TaskMode,
    Trigger,
    UserEntry,
)
from auto_mas_core.host.config import (
    ConfigCollection,
    ConfigGroup,
    UiVisibility,
    Virtual,
    collection,
    encrypted,
    legacy,
    ref,
    trigger,
    trigger_field,
    tz,
    ui,
    ui_visibility,
    virtual_field,
)
from auto_mas_core.host.config_types import (
    CliArgumentString,
    FilePath,
    FolderPath,
    WindowsNameString,
)
from auto_mas_core.host.models_config_queue import Webhook
from auto_mas_core.host.models_config_shared import (
    none_as,
    parse_legacy_bool,
)
from auto_mas_core.host.utils import constants as _utils_constants
from pydantic import (
    Field,
    ValidationInfo,
    field_validator,
    model_validator,
)

from .client_binding import AccountClientBinding, ClientBinding
from .plan import OkwwPlanConfig, OkwwTaskFields


# 专项自行生成账号标签，不依赖宿主私有展示函数。
def _tag_last_status(status: object) -> str:
    """「上次」标签文案。存储值的默认是「未知」，但从没跑过的用户显示「未知」很怪，
    页面上写成「未运行」；其余状态（成功 / 失败 / 运行中）原样。"""

    text = str(status or "").strip()
    return "未运行" if text in ("", "未知") else text


def _tag_notes(config: Any) -> dict:
    """备注标签。"""
    notes = config.info.notes
    return {
        "text": (f"备注：{notes}" if len(notes) <= 20 else f"备注：{notes[:20]}..."),
        "color": "default",
    }


def _tag_remained_days(config: Any) -> dict:
    """剩余天数标签。"""
    remained_day = config.info.remained_day
    if remained_day == -1:
        tag_color = "default"
    elif remained_day == 0:
        tag_color = "red"
    elif remained_day <= 3:
        tag_color = "orange"
    elif remained_day <= 7:
        tag_color = "yellow"
    elif remained_day <= 30:
        tag_color = "blue"
    else:
        tag_color = "green"
    return {
        "text": (
            f"剩余天数：{remained_day}天" if remained_day >= 0 else "剩余天数：无期限"
        ),
        "color": tag_color,
    }


class OkwwUserConfig(UserEntry):
    "OK-WW 账号配置（ok-script 线）"

    game: Annotated[
        AccountClientBinding, ui(visibility=lambda entry: entry._game_visibility())
    ] = Field(default_factory=AccountClientBinding)

    def _game_visibility(self) -> UiVisibility:
        script = self.parent.parent if self.parent is not None else None
        return (
            UiVisibility.SHOW
            if script is not None and script.game_options.enabled
            else UiVisibility.HIDE
        )

    @ui_visibility("action.import_native")
    def _import_native_visibility(self) -> UiVisibility:
        return (
            UiVisibility.HIDE
            if self.info.mode == _utils_constants.BASE_NATIVE
            else UiVisibility.SHOW
        )

    @trigger_field("action.import_native", finish_on_cancel=True)
    async def import_native(self) -> None:
        from .tools.config_dir import import_native_config

        await import_native_config(self)

    okww_task_book: ClassVar = {1: "日常"}

    class DataFields(ConfigGroup):
        last_proxy_date: Annotated[
            datetime,
            tz(_utils_constants.UTC4),
            ui(format="date"),
            legacy(group="Data", name="LastProxyDate"),
        ] = Field(
            description="上次代理日期",
            default_factory=lambda: datetime(2000, 1, 1, tzinfo=_utils_constants.UTC4),
        )

        last_proxy_status: Annotated[
            Literal["未知", "成功", "失败", "维护中", "运行中"],
            legacy(group="Data", name="LastProxyStatus"),
        ] = Field(
            description="上次代理状态（未知/成功/失败）", default_factory=lambda: "未知"
        )

        proxy_times: Annotated[
            int, Field(ge=0, le=9999), legacy(group="Data", name="ProxyTimes")
        ] = Field(description="代理次数", default_factory=lambda: 0)

        last_task_name: Annotated[
            Literal["", "DailyTask", "CustomTask", "MultiAccountConfigTask"],
            legacy(group="Data", name="LastTaskName"),
        ] = Field(
            default="", description="上次运行的 ok-ww 任务名称；空值沿用历史任务序号"
        )

        last_task_index: Annotated[
            int, Field(ge=0, le=9999), legacy(group="Data", name="LastTaskIndex")
        ] = Field(
            description="上次运行的 ok-ww 任务序号（-t N）",
            default_factory=lambda: 0,
        )

    data: DataFields = Field(default_factory=DataFields)

    @model_validator(mode="before")
    @classmethod
    def _prepare_input(cls, value):
        """旧版同时保存了基类默认值和专项设置，读取专项实际使用的值。"""
        if isinstance(value, dict) and ("Info" in value or "Notify" in value):
            value = dict(value)
            if isinstance(value.get("Info"), dict) and isinstance(
                value.get("info"), dict
            ):
                metadata = dict(value["info"])
                for old, current in (
                    ("Base", "mode"),
                    ("Mode", "mode"),
                    ("IfQuickConfig", "if_quick_config"),
                ):
                    if old in value["Info"]:
                        metadata.pop(current, None)
                value["info"] = metadata
            if "Notify" in value:
                value.pop("notify", None)
        return super()._prepare_input(value)

    async def _activate_from_payload(self, payload, *, regenerate_uuids=False):
        await super()._activate_from_payload(
            type(self)._prepare_input(payload), regenerate_uuids=regenerate_uuids
        )

    class Action(ConfigGroup):
        import_native: Trigger = trigger(timeout=300, description="导入原生配置")

    action: Action = Field(default_factory=Action)

    class InfoFields(UserEntry.Info):
        plan_id: Virtual[UUID | str] = None
        config_path: Virtual[str] = None
        name: Annotated[WindowsNameString, legacy(group="Info", name="Name")] = Field(
            default_factory=lambda: "新账号", description="账号名称"
        )
        notes: Annotated[
            str, legacy(group="Info", name="Notes"), ui(widget="textarea")
        ] = Field(default_factory=lambda: "无", description="备注")
        remained_day: Annotated[
            int,
            Field(ge=-1, le=9999),
            none_as(-1),
            legacy(group="Info", name="RemainedDay"),
        ] = Field(default_factory=lambda: -1, description="剩余天数")
        enabled: Annotated[bool, legacy(group="Info", name="Status")] = Field(
            default_factory=lambda: True, description="是否启用"
        )
        if_script_after_task: Annotated[
            bool, legacy(group="Info", name="IfScriptAfterTask")
        ] = Field(default_factory=lambda: False, description="是否在任务后执行脚本")
        if_script_before_task: Annotated[
            bool, legacy(group="Info", name="IfScriptBeforeTask")
        ] = Field(default_factory=lambda: False, description="是否在任务前执行脚本")
        script_after_task: Annotated[
            FilePath, legacy(group="Info", name="ScriptAfterTask")
        ] = Field(default_factory=lambda: None, description="任务后脚本路径")
        script_before_task: Annotated[
            FilePath, legacy(group="Info", name="ScriptBeforeTask")
        ] = Field(default_factory=lambda: None, description="任务前脚本路径")
        plan_mode: Annotated[
            UUID | Literal["Fixed"],
            ref(
                "PlanConfig",
                default="Fixed",
                allow_values=("Fixed",),
                entry_types=(OkwwPlanConfig,),
                display_field="info.name",
            ),
            legacy(group="Info", name="PlanMode"),
        ] = Field(default="Fixed", description="固定配置或 Okww 计划表")
        mode: Annotated[
            Literal["shared", "independent", "native"],
            legacy(
                group="Info",
                name="Mode",
                convert=_utils_constants.normalize_base_source,
            ),
            legacy(group="Info", name="Base"),
        ] = Field(
            description="base 来源（shared=共享、independent=独立、native=脚本原生配置）",
            default_factory=lambda: "shared",
        )
        id: Annotated[str, encrypted(), legacy(group="Info", name="Id")] = Field(
            description="账号", default_factory=lambda: ""
        )
        if_quick_config: Annotated[bool, legacy(group="Info", name="IfQuickConfig")] = (
            Field(
                default_factory=lambda: True,
                description="是否启用 MAS 覆写常规配置覆盖高频任务字段",
            )
        )
        server: Annotated[
            Literal["官服", "国际服"], legacy(group="Info", name="Resource")
        ] = Field(default_factory=lambda: "官服", description="游戏服务器")

    info: InfoFields = Field(default_factory=InfoFields)

    class NotifyFields(UserEntry.Notify):
        if_send_statistic: Annotated[
            bool,
            legacy(group="Notify", name="IfSendStatistic"),
            ui(visibility=lambda entry: entry._notify_visibility()),
        ] = Field(default_factory=lambda: False, description="是否发送账号统计信息")
        push_log_mode: Annotated[
            Literal["关闭", "逐条", "汇总"],
            legacy(
                group="Notify",
                name="PushLogEnabled",
                convert=lambda value: "关闭" if value is False else "汇总",
            ),
            legacy(group="Notify", name="PushLogMode"),
            ui(visibility=lambda entry: entry._notify_visibility()),
        ] = Field(
            default_factory=lambda: "汇总",
            description="任务报告节点详情的推送模式（log_box 采集的关键节点）： 关闭 = 不采集；逐条 = 采集并逐条带回时间戳；汇总 = 采集并按状态聚合",
        )

    notify: NotifyFields = Field(default_factory=NotifyFields)

    class TaskFields(OkwwTaskFields):
        native_configs: Annotated[
            dict[str, dict[str, Any]], legacy(group="Task", name="NativeConfigs")
        ] = Field(default_factory=dict, description="专项高级面板的原生配置")

        daily_config: Annotated[
            dict[str, Any], legacy(group="Task", name="DailyConfig")
        ] = Field(default_factory=dict, description="日常任务原生配置面板")

        farm_echo_config: Annotated[
            dict[str, Any], legacy(group="Task", name="FarmEchoConfig")
        ] = Field(
            default_factory=dict, description="4C 声骸原生配置覆写，空值继承来源配置"
        )

        if_custom_arguments: Annotated[
            bool, legacy(group="Task", name="IfCustomArguments")
        ] = Field(default_factory=lambda: False, description="启用自定义启动参数")
        custom_arguments: Annotated[
            str, legacy(group="Task", name="CustomArguments")
        ] = Field(
            default_factory=lambda: "-t DailyTask",
            description="自定义启动参数，开启后原样传递给 ok-ww",
        )

    task: TaskFields = Field(default_factory=TaskFields)
    custom_webhooks: Annotated[
        ConfigCollection[Webhook], legacy(group="", name="Notify_CustomWebhooks")
    ] = collection(Webhook)

    def getTags(self) -> list[dict[str, str]]:
        tags = []
        last_status = self.data.last_proxy_status
        tags.append(
            {
                "text": f"上次：{_tag_last_status(last_status)}",
                "color": "red" if last_status == "失败" else "green",
            }
        )
        last_task_index = int(self.data.last_task_index or 0)
        task_label = self.OKWW_TASK_BOOK.get(last_task_index, "未知")
        if self.data.last_task_name == "MultiAccountConfigTask":
            task_label = "原生多账号配置"
        elif self.data.last_task_name == "CustomTask":
            task_label = "自定义任务"
        tags.append({"text": f"任务：{task_label}", "color": "orange"})
        tags.append(_tag_remained_days(self))
        tags.append(_tag_notes(self))
        return tags

    @virtual_field("info.tags")
    def compute_tags(self) -> list[TagItem]:
        try:
            return [TagItem(**item) for item in self.getTags()]
        except Exception as exc:
            return [TagItem(text=str(exc), color="red")]

    @virtual_field("info.plan_id")
    def plugin_plan(self):
        return "-" if self.info.plan_mode == "Fixed" else self.info.plan_mode

    @virtual_field("info.config_path")
    def plugin_config_path(self):
        users = self.parent
        script = users.parent if users is not None else None
        if script is None:
            return ""
        if self.info.mode == "native":
            return (
                str(script.info.root_path / "data/apps/ok-ww/working/configs")
                if script.info.root_path
                else ""
            )
        owner = self.uid if self.info.mode == "independent" else "Default"
        return str(Config.data_path / str(script.uid) / str(owner) / "ConfigFile")


class OkwwConfig(ScriptEntry):
    "OK-WW 配置（ok-script 线）"

    game: Annotated[
        ClientBinding,
        ui(
            visibility=lambda entry: (
                UiVisibility.SHOW if entry.game_options.enabled else UiVisibility.HIDE
            )
        ),
    ] = Field(default_factory=ClientBinding)

    class Action(ConfigGroup):
        import_native: Trigger = trigger(timeout=300, description="导入原生配置")
        update_game: Trigger = Field(default=None, description="检查鸣潮客户端更新")

    action: Action = Field(default_factory=Action)

    @trigger_field("action.update_game", finish_on_cancel=True)
    async def update_game(self) -> None:
        from auto_mas_core.host.core import TaskManager

        await TaskManager.start(
            TaskMode.SCRIPT_CONFIG,
            {
                0: {
                    "uid": str(self.uid),
                    "children": {0: {"uid": "default"}},
                    "params": {"operation": "update_game"},
                }
            },
        )

    @ui_visibility("action.import_native")
    def _import_native_visibility(self) -> UiVisibility:
        return UiVisibility.SHOW if self.info.root_path else UiVisibility.HIDE

    @trigger_field("action.import_native", finish_on_cancel=True)
    async def import_native(self) -> None:
        from .tools.config_dir import import_native_config

        await import_native_config(self)

    class GameFields(ConfigGroup):
        account_switch_method: Annotated[
            Literal["NONE", "MAS", "OKWW_SINGLE", "OKWW"],
            legacy(group="Game", name="AccountSwitchMethod"),
            legacy(
                group="Game",
                name="AccountSwitch",
                convert=lambda value: "MAS" if parse_legacy_bool(value) else "NONE",
            ),
        ] = Field(
            default="MAS",
            description="账号切换方式：NONE 不切换；MAS 切换（推荐）；OKWW_SINGLE 由脚本逐账号切换、分别运行和重试；OKWW 批量切换并补跑未完成账号",
        )

        arguments: Annotated[
            CliArgumentString, legacy(group="Game", name="Arguments")
        ] = Field(
            default_factory=lambda: "",
            description="鸣潮启动参数（直启默认补充 -krqlv=hd，可用 -krqlv=sd 或 -krqlv=uhd 覆盖，需已安装对应资源）",
        )

        client_path: Annotated[FilePath, legacy(group="Game", name="ClientPath")] = (
            Field(
                default_factory=lambda: None,
                description="直启模式下手动指定的客户端程序路径（留空则由启动器路径自动定位）",
            )
        )

        enabled: Annotated[bool, legacy(group="Game", name="Enabled")] = Field(
            default_factory=lambda: False, description="是否由 MAS 管理游戏进程"
        )

        if_auto_update: Annotated[bool, legacy(group="Game", name="IfAutoUpdate")] = (
            Field(
                default_factory=lambda: True,
                description="任务前是否由 MAS 检查并接管更新游戏",
            )
        )

        path: Annotated[FilePath, legacy(group="Game", name="Path")] = Field(
            default_factory=lambda: None,
            description="鸣潮官方启动器路径（两种启动方式均由它定位游戏安装目录）",
        )

        type: Annotated[
            Literal["Client", "Launcher"], legacy(group="Game", name="Type")
        ] = Field(
            default_factory=lambda: "Client",
            description="游戏启动方式：Client=直启客户端（资源档位默认 HD，可通过启动参数覆盖），Launcher=经官方启动器 默认值必须排首位：值非法时 correct() 回落到 options[0]",
        )

        update_full_sync_limit: Annotated[
            int,
            Field(ge=1, le=9999),
            none_as(1),
            legacy(group="Game", name="UpdateFullSyncLimit"),
        ] = Field(
            default_factory=lambda: 30,
            description="整文件同步体积上限（GB），超过则中止并提示手动处理",
        )

        wait_time: Annotated[
            int, Field(ge=0, le=9999), none_as(0), legacy(group="Game", name="WaitTime")
        ] = Field(default_factory=lambda: 60, description="等待游戏启动时间")

    game_options: GameFields = Field(default_factory=GameFields)

    class InfoFields(ScriptEntry.Info):
        name: Annotated[str, legacy(group="Info", name="Name")] = Field(
            default_factory=lambda: "新 OK-WW 托管", description="托管名称"
        )

        root_path: Annotated[FolderPath, legacy(group="Info", name="RootPath")] = Field(
            default_factory=lambda: None, description="OK-WW 脚本根目录"
        )

        @field_validator("root_path", mode="before")
        @classmethod
        def validate_root_path(
            cls, path: str | Path | None, info: ValidationInfo
        ) -> str | Path | None:
            from .discovery import validate_root

            if info.context and info.context.get("config_update") and path:
                validate_root(Path(path))
            return path

    info: InfoFields = Field(default_factory=InfoFields)

    class RunFields(ConfigGroup):
        hard_time_limit: Annotated[
            int,
            Field(ge=1, le=9999),
            none_as(1),
            legacy(group="Run", name="HardTimeLimit"),
        ] = Field(
            default_factory=lambda: 120,
            description="单账号运行总时限（分钟），包含等待和全部重试",
        )

        proxy_times_limit: Annotated[
            int,
            Field(ge=0, le=9999),
            none_as(0),
            legacy(group="Run", name="ProxyTimesLimit"),
        ] = Field(default_factory=lambda: 0, description="每日代理次数上限")

        run_time_limit: Annotated[
            int,
            Field(ge=1, le=9999),
            none_as(1),
            legacy(group="Run", name="RunTimeLimit"),
        ] = Field(default_factory=lambda: 60, description="单次运行超时时间")

        run_times_limit: Annotated[
            int,
            Field(ge=1, le=9999),
            none_as(1),
            legacy(group="Run", name="RunTimesLimit"),
        ] = Field(default_factory=lambda: 3, description="单次任务重试次数")

        failure_replay_enabled: Annotated[
            bool, ui(span=8), legacy(group="Run", name="failure_replay_enabled")
        ] = Field(default=False, description="OBS 失败回放")

    run: RunFields = Field(default_factory=RunFields)

    @ui_visibility("run.failure_replay_enabled")
    def _failure_replay_visibility(self) -> UiVisibility:
        return (
            UiVisibility.SHOW
            if Plugin.services.get("obs.save_replay") is not None
            else UiVisibility.HIDE
        )

    users: ConfigCollection[OkwwUserConfig] = collection(OkwwUserConfig)

    @virtual_field("ui.hints")
    def _get_ui_hints(self):
        hints = super()._get_ui_hints()
        # 游戏路径由绑定目标维护。旧路径和旧下载器的体积限制仍随存档往返。
        hints["game_options"] = [
            hint
            for hint in hints["game_options"]
            if hint["field"] not in {"path", "client_path", "update_full_sync_limit"}
        ]
        hints["run"] = [
            hint for hint in hints["run"] if hint["field"] != "ExecutionSession"
        ]
        for hint in hints["game_options"]:
            if not self.game_options.enabled and hint["field"] not in {
                "enabled",
                "account_switch_method",
            }:
                hint["editable"] = False
        return hints

    @classmethod
    def normalize_payload(cls, document: dict[str, Any]) -> dict[str, Any]:
        """接手内置托管的账号集合与旧版子集合索引。"""
        data = dict(document)
        if "UserData" in data:
            data.setdefault("users", data.pop("UserData"))
        sub = data.get("SubConfigsInfo")
        if isinstance(sub, dict) and "UserData" in sub:
            sub = dict(sub)
            sub.setdefault("users", sub.pop("UserData"))
            data["SubConfigsInfo"] = sub
        return data

    async def _activate_from_payload(self, payload, *, regenerate_uuids=False):
        await super()._activate_from_payload(
            self.normalize_payload(payload), regenerate_uuids=regenerate_uuids
        )
