"""Okww 的排期与原生面板覆写。"""

from __future__ import annotations

import calendar
from datetime import datetime
from typing import Annotated, Any, ClassVar, Literal

from auto_mas_core import PlanEntry
from auto_mas_core.host.config import (
    ConfigGroup,
    legacy,
)
from auto_mas_core.host.models_config_shared import none_as
from auto_mas_core.host.utils import constants as _utils_constants
from pydantic import BeforeValidator, ConfigDict, Field, create_model, model_validator


class OkwwTaskFields(ConfigGroup):
    additional_tasks: Annotated[
        list[
            Literal[
                "Check Weekly Garden",
                "Auto Farm all Nightmare Nest",
                "Merge Echo If discarded > 1000",
                "Teleport and Farm 4C Echo",
            ]
        ],
        legacy(group="Task", name="AdditionalTasks"),
    ] = Field(
        default_factory=lambda: ["Check Weekly Garden"],
        description="每日任务后运行的附加任务",
    )

    farm_nightmare_nest_for_daily_echo: Annotated[
        bool, legacy(group="Task", name="FarmNightmareNestForDailyEcho")
    ] = Field(default_factory=lambda: True, description="使用梦魇巢穴完成日常声骸")

    material_selection: Annotated[
        Literal["Resonator EXP", "Weapon EXP", "Shell Credit"],
        legacy(group="Task", name="MaterialSelection"),
    ] = Field(default_factory=lambda: "Shell Credit", description="模拟领域材料")

    which_forgery_challenge_to_farm: Annotated[
        int,
        Field(ge=1, le=99),
        none_as(1),
        legacy(group="Task", name="WhichForgeryChallengeToFarm"),
    ] = Field(default_factory=lambda: 1, description="凝素领域序号")

    which_tacet_suppression_to_farm: Annotated[
        int,
        Field(ge=1, le=99),
        none_as(1),
        legacy(group="Task", name="WhichTacetSuppressionToFarm"),
    ] = Field(default_factory=lambda: 1, description="无音区序号")

    which_to_farm: Annotated[
        Literal["Tacet Suppression", "Forgery Challenge", "Simulation Challenge"],
        legacy(group="Task", name="WhichToFarm"),
    ] = Field(
        default_factory=lambda: "Tacet Suppression",
        description="每日任务体力用途（日常任务按账号覆写或绑定计划生效）",
    )


type OkwwPlanPanelFile = Literal[
    "DailyTask.json",
    "FarmEchoTask.json",
    "NightmareNestTask.json",
    "AutoCombatTask.json",
    "Character Config.json",
    "Monthly Card Config.json",
]


# 日常字段只声明一次；计划中的空值表示继承，不把默认值当作当天覆写。
OkwwPlanKey = create_model(
    "OkwwPlanKey",
    __config__=ConfigDict(extra="forbid"),
    configs=(
        dict[OkwwPlanPanelFile, dict[str, Any]],
        Field(default_factory=dict, description="原生任务配置覆写"),
    ),
    **{
        name: (
            Annotated[field.annotation | None, *metadata]
            if (
                metadata := [
                    item
                    for item in field.metadata
                    if not isinstance(item, BeforeValidator)
                ]
            )
            else field.annotation | None,
            Field(default=None, description=field.description),
        )
        for name, field in OkwwTaskFields.model_fields.items()
    },
)


_LEGACY_KEY_FIELDS = {
    "Configs": "configs",
    "WhichToFarm": "which_to_farm",
    "WhichTacetSuppressionToFarm": "which_tacet_suppression_to_farm",
    "WhichForgeryChallengeToFarm": "which_forgery_challenge_to_farm",
    "MaterialSelection": "material_selection",
    "FarmNightmareNestForDailyEcho": "farm_nightmare_nest_for_daily_echo",
    "AdditionalTasks": "additional_tasks",
}


class OkwwPlanConfig(PlanEntry):
    """按北京时间 04:00 切日，叠加当日任务设置。"""

    class DayFields(ConfigGroup):
        key: OkwwPlanKey = Field(
            default_factory=lambda: OkwwPlanKey(
                which_to_farm="Tacet Suppression",
                which_tacet_suppression_to_farm=1,
                which_forgery_challenge_to_farm=1,
                material_selection="Shell Credit",
            ),
            description="体力计划参数",
        )

    all: DayFields = Field(default_factory=DayFields)
    monday: DayFields = Field(default_factory=DayFields)
    tuesday: DayFields = Field(default_factory=DayFields)
    wednesday: DayFields = Field(default_factory=DayFields)
    thursday: DayFields = Field(default_factory=DayFields)
    friday: DayFields = Field(default_factory=DayFields)
    saturday: DayFields = Field(default_factory=DayFields)
    sunday: DayFields = Field(default_factory=DayFields)
    day_1: DayFields = Field(default_factory=DayFields)
    day_2: DayFields = Field(default_factory=DayFields)
    day_3: DayFields = Field(default_factory=DayFields)
    day_4: DayFields = Field(default_factory=DayFields)
    day_5: DayFields = Field(default_factory=DayFields)
    day_6: DayFields = Field(default_factory=DayFields)
    day_7: DayFields = Field(default_factory=DayFields)
    day_8: DayFields = Field(default_factory=DayFields)
    day_9: DayFields = Field(default_factory=DayFields)
    day_10: DayFields = Field(default_factory=DayFields)
    day_11: DayFields = Field(default_factory=DayFields)
    day_12: DayFields = Field(default_factory=DayFields)
    day_13: DayFields = Field(default_factory=DayFields)
    day_14: DayFields = Field(default_factory=DayFields)
    day_15: DayFields = Field(default_factory=DayFields)
    day_16: DayFields = Field(default_factory=DayFields)
    day_17: DayFields = Field(default_factory=DayFields)
    day_18: DayFields = Field(default_factory=DayFields)
    day_19: DayFields = Field(default_factory=DayFields)
    day_20: DayFields = Field(default_factory=DayFields)
    day_21: DayFields = Field(default_factory=DayFields)
    day_22: DayFields = Field(default_factory=DayFields)
    day_23: DayFields = Field(default_factory=DayFields)
    day_24: DayFields = Field(default_factory=DayFields)
    day_25: DayFields = Field(default_factory=DayFields)
    day_26: DayFields = Field(default_factory=DayFields)
    day_27: DayFields = Field(default_factory=DayFields)
    day_28: DayFields = Field(default_factory=DayFields)
    day_29: DayFields = Field(default_factory=DayFields)
    day_30: DayFields = Field(default_factory=DayFields)
    day_31: DayFields = Field(default_factory=DayFields)

    class InfoFields(PlanEntry.Info):
        name: Annotated[str, legacy(group="Info", name="Name")] = Field(
            default="新 Okww 计划表", description="计划表名称"
        )
        mode: Annotated[
            Literal["ALL", "Weekly", "Rotate"], legacy(group="Info", name="Mode")
        ] = Field(default="Weekly", description="计划模式")
        rotate_days: Annotated[int, legacy(group="Info", name="RotateDays")] = Field(
            default=7, ge=1, le=31, description="轮换天数"
        )

    info: InfoFields = Field(default_factory=InfoFields)

    @staticmethod
    def day_group_of(day: str) -> str | None:
        if day in ("ALL", *calendar.day_name):
            return day
        if day.isdigit() and 1 <= int(day) <= 31:
            return f"Day{int(day)}"
        return None

    def rotate_days(self) -> int:
        return self.info.rotate_days

    def rotate_group(self, now: datetime) -> str:
        return f"Day{now.date().toordinal() % self.rotate_days() + 1}"

    def current_group(self, now: datetime) -> str:
        mode = self.info.mode
        if mode == "ALL":
            return "ALL"
        if mode == "Weekly":
            return calendar.day_name[now.weekday()]
        if mode == "Rotate":
            return self.rotate_group(now)
        raise ValueError("非法的计划表模式")

    def get_current_key(self):
        key = getattr(
            self,
            self.slot_field(self.current_group(datetime.now(tz=_utils_constants.UTC4))),
        ).key
        return key.model_dump(exclude_none=True)

    ui_auto_save: ClassVar[bool] = True

    async def update(
        self, other: OkwwPlanConfig, *, check_visibility: bool = True
    ) -> None:
        """只验证本次编辑的日期，旧档中未改动的部分覆写仍可读取和修正。"""
        from .tools.plan import panel_overrides, validate_plan_targets

        for day in other.model_fields_set:
            slot = getattr(other, day)
            if (
                not isinstance(slot, self.DayFields)
                or "key" not in slot.model_fields_set
            ):
                continue
            panels = panel_overrides(slot.key.model_dump(exclude_none=True))
            validate_plan_targets(panels)
            hour = panels.get("Monthly Card Config.json", {}).get("Monthly Card Time")
            if hour is not None and (type(hour) is not int or not 0 <= hour <= 23):
                raise ValueError("月卡时间应为 0 至 23 的整数")
        await super().update(other, check_visibility=check_visibility)

    @staticmethod
    def slot_field(day: str) -> str:
        """排期接口使用原有日期标识，配置分组统一使用小写。"""
        return "day_" + day[3:] if day.startswith("Day") else day.lower()

    @model_validator(mode="before")
    @classmethod
    def normalize_payload(cls, payload):
        """旧版日期分组与 Days 均可读取，原生 JSON 内部字段保持原样。"""
        if not isinstance(payload, dict):
            return payload
        data = dict(payload)
        days = data.pop("Days", None)
        if isinstance(days, dict):
            for day, value in days.items():
                group = (
                    "ALL"
                    if day == "ALL"
                    else cls.day_group_of(str(day).removeprefix("Day"))
                )
                if group is not None:
                    data.setdefault(group, value)
        for day in ("ALL", *calendar.day_name, *(f"Day{i}" for i in range(1, 32))):
            group = cls.slot_field(day)
            if day in data:
                data.setdefault(group, data.pop(day))
            slot = data.get(group)
            if not isinstance(slot, dict):
                continue
            slot = data[group] = dict(slot)
            if "Key" in slot:
                slot.setdefault("key", slot.pop("Key"))
            if isinstance(slot.get("key"), dict):
                key = slot["key"] = dict(slot["key"])
                for old, current in _LEGACY_KEY_FIELDS.items():
                    if old in key:
                        key.setdefault(current, key.pop(old))
        return data

    async def _activate_from_payload(self, payload, *, regenerate_uuids=False):
        await super()._activate_from_payload(
            self.normalize_payload(payload), regenerate_uuids=regenerate_uuids
        )
