"""校验 ok-ww 安装目录、便携包目录，并从 Windows 卸载记录查找安装版。"""

import os
import re
from pathlib import Path

APP_JSON = "data/apps/ok-ww/app.json"


def launcher_path(root: Path) -> Path:
    """两个入口并存时优先用 EXE，缺少 EXE 时才选包内的启动脚本。"""
    exe = root / "ok-ww.exe"
    portable = root / "ok-ww.cmd"
    return portable if not exe.is_file() and portable.is_file() else exe


def validate_root(root: Path) -> Path:
    launcher = launcher_path(root)
    if not launcher.is_file() or not (root / APP_JSON).is_file():
        raise ValueError(
            "请选择有效的 OK-WW 脚本路径，目录中需有 ok-ww.exe 或 ok-ww.cmd，"
            "并包含 data/apps/ok-ww/app.json"
        )
    return launcher


def _candidate_roots(value: str):
    text = os.path.expandvars(value.strip())
    if not text:
        return
    if text.startswith('"'):
        text = text.partition('"')[2].partition('"')[0]
    else:
        match = re.search(r"\.exe(?=,|\s|$)", text, re.IGNORECASE)
        if match:
            text = text[: match.end()]
    path = Path(text)
    if not path.is_absolute():
        return
    root = path.parent if path.suffix.casefold() == ".exe" else path
    yield root
    yield from list(root.parents)[:2]


def discover_installations() -> list[dict[str, str]]:
    if os.name != "nt":
        raise ValueError("一键发现仅支持 Windows，请手动选择目录")
    import winreg

    uninstall = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
    candidates: dict[Path, str] = {}
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            try:
                parent = winreg.OpenKey(hive, uninstall, 0, winreg.KEY_READ | view)
            except FileNotFoundError:
                continue
            with parent:
                for index in range(winreg.QueryInfoKey(parent)[0]):
                    key = winreg.EnumKey(parent, index)
                    try:
                        entry = winreg.OpenKey(parent, key)
                    except (FileNotFoundError, PermissionError):
                        continue
                    with entry:
                        values = {}
                        for field in (
                            "DisplayName",
                            "Publisher",
                            "InstallLocation",
                            "DisplayIcon",
                            "UninstallString",
                        ):
                            try:
                                raw, _ = winreg.QueryValueEx(entry, field)
                            except FileNotFoundError:
                                continue
                            if isinstance(raw, str):
                                values[field] = raw
                    identity = (
                        key
                        + values.get("DisplayName", "")
                        + values.get("Publisher", "")
                    )
                    if "okww" not in re.sub(r"[^a-z0-9]", "", identity.casefold()):
                        continue
                    for name in ("InstallLocation", "DisplayIcon", "UninstallString"):
                        for root in _candidate_roots(values.get(name, "")):
                            try:
                                validate_root(root)
                            except ValueError:
                                continue
                            candidates[root.resolve()] = str(root)
                            break
    return [{"path": path} for path in candidates.values()]
