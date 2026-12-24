# -*- coding: utf-8 -*-
"""Utilidades compartilhadas: caminhos do Brave, prefs, backups e processos."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path


def runtime_root() -> Path:
    """Pasta de dados do app: pasta do .exe quando congelado (PyInstaller), senão a raiz do projeto."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


ROOT = runtime_root()
BACKUPS = ROOT / "backups"
DATA = ROOT / "data"
POLICY_KEY = r"Software\Policies\BraveSoftware\Brave"
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class BraveError(Exception):
    pass


# --------------------------------------------------------------------------
# Instalação e processos
# --------------------------------------------------------------------------
def user_data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    path = Path(base) / "BraveSoftware" / "Brave-Browser" / "User Data"
    if not path.is_dir():
        raise BraveError(f"Pasta do Brave não encontrada: {path}")
    return path


def brave_exe() -> Path | None:
    for env in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(env)
        if not base:
            continue
        exe = Path(base) / "BraveSoftware" / "Brave-Browser" / "Application" / "brave.exe"
        if exe.is_file():
            return exe
    return None


def _windows_process_names():
    """Lista os nomes de processos .exe via Toolhelp32 (rápido, sem subprocesso)."""
    import ctypes
    from ctypes import wintypes

    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
            ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", wintypes.LONG),
            ("dwFlags", wintypes.DWORD), ("szExeFile", wintypes.WCHAR * 260),
        ]

    k32 = ctypes.windll.kernel32
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    k32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
    k32.Process32FirstW.restype = wintypes.BOOL
    k32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
    k32.Process32NextW.restype = wintypes.BOOL
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    k32.CloseHandle.restype = wintypes.BOOL

    snap = k32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
    invalid = ctypes.c_void_p(-1).value
    if not snap or snap == invalid:
        return None
    names: list[str] = []
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        if k32.Process32FirstW(snap, ctypes.byref(entry)):
            while True:
                names.append(entry.szExeFile)
                if not k32.Process32NextW(snap, ctypes.byref(entry)):
                    break
    finally:
        k32.CloseHandle(snap)
    return names


def brave_is_running() -> bool:
    """Ignora os serviços BraveCrashHandler/64, que rodam sempre em sessão 0."""
    if os.name == "nt":
        try:
            names = _windows_process_names()
            if names is not None:
                return any(n.lower().startswith("brave") and "crashhandler" not in n.lower()
                           and n.lower().endswith(".exe") for n in names)
        except Exception:
            pass
    try:
        out = subprocess.run(
            ["tasklist", "/NH"], capture_output=True, text=True,
            errors="replace", creationflags=CREATE_NO_WINDOW, timeout=15,
        )
        return bool(re.search(r"(?im)^brave(?!crashhandler)[^\s]*\.exe\s", out.stdout or ""))
    except Exception:
        return False


def close_brave(timeout: float = 10.0) -> bool:
    """Fecha o Brave com elegância; força só se necessário. Retorna True se fechou."""
    if not brave_is_running():
        return True
    try:
        subprocess.run(["taskkill", "/IM", "brave.exe"], capture_output=True,
                       creationflags=CREATE_NO_WINDOW, timeout=20)
    except Exception:
        pass
    deadline = time.time() + timeout
    while time.time() < deadline:
        if not brave_is_running():
            return True
        time.sleep(0.5)
    try:
        subprocess.run(["taskkill", "/F", "/IM", "brave.exe"], capture_output=True,
                       creationflags=CREATE_NO_WINDOW, timeout=20)
    except Exception:
        pass
    for _ in range(20):
        if not brave_is_running():
            return True
        time.sleep(0.5)
    return not brave_is_running()


def open_brave() -> None:
    exe = brave_exe()
    if not exe:
        raise BraveError("brave.exe não encontrado.")
    subprocess.Popen([str(exe)], creationflags=CREATE_NO_WINDOW)


def profiles() -> list[Path]:
    ud = user_data_dir()
    return sorted(p.parent for p in ud.glob("*/Preferences"))


def default_profile() -> Path:
    ud = user_data_dir()
    try:
        loc = load_json(ud / "Local State")
        last = loc.get("profile", {}).get("last_used")
        if last and (ud / last / "Preferences").is_file():
            return ud / last
    except Exception:
        pass
    return ud / "Default"


def profile_name(path: Path) -> str:
    try:
        prefs = load_json(path / "Preferences")
        name = prefs.get("profile", {}).get("name")
        if name:
            return name
    except Exception:
        pass
    return path.name


# --------------------------------------------------------------------------
# JSON / prefs
# --------------------------------------------------------------------------
def load_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return json.load(f)


def save_json(path: Path, data: dict) -> None:
    path = Path(path)
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def deep_get(data: dict, dotted: str, default=None):
    cur = data
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur


def deep_set(data: dict, dotted: str, value) -> None:
    parts = dotted.split(".")
    cur = data
    for part in parts[:-1]:
        nxt = cur.get(part)
        if not isinstance(nxt, dict):
            nxt = {}
            cur[part] = nxt
        cur = nxt
    cur[parts[-1]] = value


def deep_del(data: dict, dotted: str) -> bool:
    parts = dotted.split(".")
    cur = data
    for part in parts[:-1]:
        if not isinstance(cur, dict) or part not in cur:
            return False
        cur = cur[part]
    if isinstance(cur, dict) and parts[-1] in cur:
        del cur[parts[-1]]
        return True
    return False


# --------------------------------------------------------------------------
# Backups
# --------------------------------------------------------------------------
def backup_file(path: Path, tag: str) -> Path:
    BACKUPS.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    dst = BACKUPS / f"{tag}_{ts}{path.suffix}"
    shutil.copy2(path, dst)
    return dst


def backup_json(path: Path, tag: str) -> Path:
    return backup_file(path, tag)


# --------------------------------------------------------------------------
# Registro (políticas do Brave)
# --------------------------------------------------------------------------
def reg_read_policies() -> dict:
    import winreg
    values = {}
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(hive, POLICY_KEY) as key:
                i = 0
                while True:
                    try:
                        name, value, _ = winreg.EnumValue(key, i)
                    except OSError:
                        break
                    values[name] = value
                    i += 1
        except OSError:
            continue
    return values


def reg_set_policy(name: str, value: int) -> None:
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, POLICY_KEY, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, int(value))


def reg_del_policy(name: str) -> None:
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, POLICY_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, name)
    except OSError:
        pass


# --------------------------------------------------------------------------
# Diversos
# --------------------------------------------------------------------------
def format_bytes(n: int) -> str:
    value = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{n} B"


def confirm(prompt: str, default: bool = False) -> bool:
    suffix = "[S/n]" if default else "[s/N]"
    try:
        ans = input(f"{prompt} {suffix} ").strip().lower()
    except EOFError:
        return False
    if not ans:
        return default
    return ans in ("s", "sim", "y", "yes")
