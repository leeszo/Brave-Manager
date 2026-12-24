# -*- coding: utf-8 -*-
"""Tema Noir (preto puro): modo escuro profundo no Brave + Windows.

Ajusta preferências que deixam a interface em preto quase puro:
  - brave.darker_mode = true            (Brave usa tons mais escuros)
  - browser.theme.color_scheme2 = 2     (tema escuro)
  - browser.theme.follows_system_colors = false
  - AppsUseLightTheme / SystemUsesLightTheme = 0 no Windows

Guarda os valores originais em backups/ para o `revert` restaurar tudo.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools import common  # noqa: E402

PERSONALIZE = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
PREFS_KEYS = {
    "brave.darker_mode": True,
    "browser.theme.color_scheme2": 2,
    "browser.theme.follows_system_colors": False,
}


def _reg_read(name: str, default=None):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, PERSONALIZE) as key:
            value, _ = winreg.QueryValueEx(key, name)
            return value
    except OSError:
        return default


def _reg_write(name: str, value: int) -> None:
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, PERSONALIZE, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, int(value))


def _state_file() -> Path | None:
    files = sorted(common.BACKUPS.glob("noir_original_*.json"))
    return files[-1] if files else None


def cmd_status() -> int:
    prefs_path = common.default_profile() / "Preferences"
    try:
        prefs = common.load_json(prefs_path)
    except (OSError, ValueError) as e:
        print(f"ERRO: Preferences inválido ou ausente ({e})", file=sys.stderr)
        return 1
    print("Brave:")
    for key, wanted in PREFS_KEYS.items():
        print(f"  {key:42s} atual={common.deep_get(prefs, key)!r}  alvo={wanted!r}")
    print("Windows:")
    print(f"  AppsUseLightTheme   = {_reg_read('AppsUseLightTheme')}")
    print(f"  SystemUsesLightTheme= {_reg_read('SystemUsesLightTheme')}")
    state = _state_file()
    print(f"Backup de estado Noir: {state or 'nenhum'}")
    return 0


def cmd_apply(close: bool, windows: bool = True) -> int:
    if common.brave_is_running():
        if not close:
            print("Feche o Brave (ou use --close).", file=sys.stderr)
            return 1
        print("Fechando o Brave...")
        if not common.close_brave():
            return 1
    prefs_path = common.default_profile() / "Preferences"
    prefs = common.load_json(prefs_path)
    original = {key: common.deep_get(prefs, key, "<ausente>") for key in PREFS_KEYS}
    original["_windows"] = {
        "AppsUseLightTheme": _reg_read("AppsUseLightTheme", 1),
        "SystemUsesLightTheme": _reg_read("SystemUsesLightTheme", 1),
    }
    original["_date"] = datetime.now().isoformat(timespec="seconds")
    common.BACKUPS.mkdir(parents=True, exist_ok=True)
    state = common.BACKUPS / f"noir_original_{datetime.now():%Y%m%d-%H%M%S}.json"
    state.write_text(json.dumps(original, ensure_ascii=False, indent=2), encoding="utf-8")

    common.backup_file(prefs_path, f"{prefs_path.parent.name}_Preferences_noir")
    for key, value in PREFS_KEYS.items():
        common.deep_set(prefs, key, value)
    common.save_json(prefs_path, prefs)

    if windows:
        for name in ("AppsUseLightTheme", "SystemUsesLightTheme"):
            _reg_write(name, 0)

    print("Tema Noir aplicado:")
    for key, value in PREFS_KEYS.items():
        print(f"  {key} = {value!r}")
    print("  Windows: tema escuro ativado" if windows else "  Windows: tema mantido (apenas Brave)")
    print(f"  valores originais salvos em: {state}")
    print("\nAbra o Brave. Se a interface ainda não estiver preta, ative também")
    print("Personalizar > Aparência > Tema escuro dentro do Brave.")
    return 0


def cmd_revert(close: bool, windows: bool = True) -> int:
    state = _state_file()
    if not state:
        print("Nenhum estado Noir salvo; nada para restaurar.", file=sys.stderr)
        return 1
    if common.brave_is_running():
        if not close:
            print("Feche o Brave (ou use --close).", file=sys.stderr)
            return 1
        print("Fechando o Brave...")
        if not common.close_brave():
            return 1
    original = json.loads(state.read_text(encoding="utf-8"))
    if not isinstance(original, dict):
        print(f"Backup de estado inválido: {state}", file=sys.stderr)
        return 1
    prefs_path = common.default_profile() / "Preferences"
    prefs = common.load_json(prefs_path)
    for key in PREFS_KEYS:
        value = original.get(key, "<ausente>")
        if value == "<ausente>":
            common.deep_del(prefs, key)
        else:
            common.deep_set(prefs, key, value)
    common.backup_file(prefs_path, f"{prefs_path.parent.name}_Preferences_noir_revert")
    common.save_json(prefs_path, prefs)
    if windows:
        win = original.get("_windows", {}) if isinstance(original, dict) else {}
        for name in ("AppsUseLightTheme", "SystemUsesLightTheme"):
            value = win.get(name)
            if isinstance(value, int):
                _reg_write(name, value)
    print(f"Estado Noir restaurado a partir de {state}.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="noir", description="Tema Noir (preto puro) para Brave + Windows.")
    parser.add_argument("action", nargs="?", default="status", choices=["status", "apply", "revert"])
    parser.add_argument("--close", action="store_true", help="Fecha o Brave automaticamente")
    parser.add_argument("--no-windows", action="store_true", help="Não altera o tema do Windows")
    args = parser.parse_args(argv)
    try:
        if args.action == "status":
            return cmd_status()
        if args.action == "apply":
            return cmd_apply(args.close, windows=not args.no_windows)
        return cmd_revert(args.close, windows=not args.no_windows)
    except common.BraveError as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 1
    except (OSError, ValueError) as e:
        print(f"ERRO: não foi possível ler/gravar os dados do Brave: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
