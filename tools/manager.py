#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Brave Manager · NOIR Edition
Central de ajustes do Brave: fundo animado, patch nativo, tweaks, flags,
tema NOIR, diagnóstico, filtros e backups.

Uso:
  BraveManager.cmd                 menu interativo
  BraveManager.cmd tweaks status   atalho para um módulo
  BraveManager.cmd fundo --list    repassa para o script de fundo
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools import common  # noqa: E402

# --------------------------------------------------------------------------
# Cores / estilo NOIR
# --------------------------------------------------------------------------
NO_COLOR = bool(os.environ.get("NO_COLOR")) or "--no-color" in sys.argv


def _enable_windows_console() -> None:
    if os.name != "nt":
        return
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleOutputCP(65001)
        kernel32.SetConsoleCP(65001)
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)  # VT processing
    except Exception:
        pass


def _rgb(r: int, g: int, b: int) -> str:
    return f"\033[38;2;{r};{g};{b}m"


RESET, BOLD, DIM = "\033[0m", "\033[1m", "\033[2m"
# Paleta monocromática NOIR (mesma do app): preto puro, branco e cinzas.
WHITE = _rgb(244, 244, 244)
SOFT = _rgb(207, 207, 207)
GRAY = _rgb(154, 154, 154)
MID = _rgb(102, 102, 102)


def c(text: str, *styles: str) -> str:
    if NO_COLOR:
        return text
    return "".join(styles) + text + RESET


BANNER = [
    "  ██████╗ ██████╗  █████╗ ██╗   ██╗███████╗",
    "  ██╔══██╗██╔══██╗██╔══██╗██║   ██║██╔════╝",
    "  ██████╔╝██████╔╝███████║██║   ██║█████╗  ",
    "  ██╔══██╗██╔══██╗██╔══██║╚██╗ ██╔╝██╔══╝  ",
    "  ██████╔╝██║  ██║██║  ██║ ╚████╔╝ ███████╗",
    "  ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝  ╚═══╝  ╚══════╝",
]

def banner() -> None:
    print()
    palette = [WHITE, WHITE, SOFT, SOFT, GRAY, GRAY]
    for line, color in zip(BANNER, palette):
        print(c(line, BOLD, color))
    print(" " + c("M A N A G E R", BOLD, WHITE) + c("  ·  ", GRAY) + c("NOIR EDITION", BOLD, SOFT))
    print(" " + c("─" * 62, GRAY))
    print(" " + c("backup automático", GRAY) + c("  ·  ", MID) + c("reversível", GRAY)
          + c("  ·  ", MID) + c("pixelado", GRAY))
    print(" " + c("─" * 62, GRAY))


def box(title: str, lines: list[str], width: int = 58) -> None:
    print("  " + c("╭─ ", GRAY) + c(title.upper(), BOLD, WHITE) + " " + c("─" * max(0, width - len(title) - 3), GRAY) + c("╮", GRAY))
    for line in lines:
        print("  " + c("│ ", GRAY) + line)
    print("  " + c("╰" + "─" * width + "╯", GRAY))


def pause() -> None:
    try:
        input(c("\n  Enter para voltar ao menu... ", DIM, GRAY))
    except EOFError:
        pass


# --------------------------------------------------------------------------
# Informações do sistema
# --------------------------------------------------------------------------
def system_lines() -> list[str]:
    lines = []
    try:
        exe = common.brave_exe()
        version = "?"
        if exe:
            app = exe.parent
            versions = sorted((p.name for p in app.iterdir() if p.is_dir() and (p / "chrome.dll").is_file()),
                              key=lambda s: [int(x) if x.isdigit() else -1 for x in s.split(".")])
            version = versions[-1] if versions else "?"
        running = common.brave_is_running()
        dot = c("■", BOLD, WHITE) if running else c("□", MID)
        lines.append(f"{dot} Brave {c(version, WHITE)}  ·  {'aberto' if running else 'fechado'}")
    except Exception as e:
        lines.append(c(f"Brave não localizado ({e})", SOFT))
    try:
        profile = common.default_profile()
        prefs = common.load_json(profile / "Preferences")
        ntp = common.deep_get(prefs, "brave.new_tab_page", {}) or {}
        count = len(ntp.get("custom_background_image_list") or [])
        darker = common.deep_get(prefs, "brave.darker_mode", False)
        theme = c("NOIR", BOLD, WHITE) if darker else c("padrão", GRAY)
        lines.append(f"  Perfil {c(common.profile_name(profile), WHITE)}  ·  {count} fundo(s)  ·  tema {theme}")
    except Exception:
        pass
    return lines


# --------------------------------------------------------------------------
# Ações
# --------------------------------------------------------------------------
def run_module(module_name: str, argv: list[str]) -> int:
    import importlib
    mod = importlib.import_module(module_name)
    return int(mod.main(argv) or 0)


def action_fundo() -> None:
    run_module("tools.fundo", [])


def action_patch() -> None:
    run_module("tools.patch", [])


def submenu_tweaks() -> None:
    while True:
        print()
        box("tweaks · privacidade e desempenho", [
            "[1] Ver estado atual",
            "[2] Aplicar todos (com backup)",
            "[3] Aplicar escolhidos",
            "[4] Reverter todos",
            "[0] Voltar",
        ])
        choice = ask("  escolha")
        if choice == "1":
            run_module("tools.tweaks", ["status"])
        elif choice in ("2", "3"):
            ids = []
            if choice == "3":
                raw = ask("  ids separados por espaço (ex.: metrics background)")
                ids = raw.split()
            close = False
            if common.brave_is_running():
                close = common.confirm("  O Brave está aberto. Fechar agora?")
            run_module("tools.tweaks", ["apply", *ids, *(["--close"] if close else [])])
        elif choice == "4":
            close = False
            if common.brave_is_running():
                close = common.confirm("  O Brave está aberto. Fechar agora?")
            run_module("tools.tweaks", ["revert", *(["--close"] if close else [])])
        elif choice == "0":
            return
        pause()


def submenu_flags() -> None:
    while True:
        print()
        box("flags · brave://flags", [
            "[1] Ver flags gerenciadas",
            "[2] Ativar todas as recomendadas",
            "[3] Ativar escolhidas",
            "[4] Reverter todas",
            "[0] Voltar",
        ])
        choice = ask("  escolha")
        if choice == "1":
            run_module("tools.flags", ["list"])
        elif choice in ("2", "3", "4"):
            close = ["--close"] if common.brave_is_running() and common.confirm("  Fechar o Brave agora?") else []
            if choice in ("2", "3"):
                ids = [] if choice == "2" else ask("  ids (ex.: gpu_raster zero_copy)").split()
                run_module("tools.flags", ["apply", *ids, *close])
            else:
                run_module("tools.flags", ["revert", *close])
        elif choice == "0":
            return
        pause()


def submenu_noir() -> None:
    while True:
        print()
        box("tema noir · preto puro", [
            "[1] Ver estado",
            "[2] Aplicar NOIR (Brave + Windows)",
            "[3] Restaurar aparência original",
            "[0] Voltar",
        ])
        choice = ask("  escolha")
        if choice == "1":
            run_module("tools.noir", ["status"])
        elif choice in ("2", "3"):
            close = ["--close"] if common.brave_is_running() and common.confirm("  Fechar o Brave agora?") else []
            run_module("tools.noir", ["apply" if choice == "2" else "revert", *close])
        elif choice == "0":
            return
        pause()


def submenu_repair() -> None:
    print()
    run_module("tools.repair", ["--patch"])
    if common.confirm("\n  Corrigir entradas quebradas (com backup)?"):
        run_module("tools.repair", ["--patch", "--fix"])
    pause()


def submenu_filters() -> None:
    while True:
        print()
        box("filtros personalizados", [
            "[1] Status da lista",
            "[2] Validar regras",
            "[3] Editar arquivo",
            "[0] Voltar",
        ])
        choice = ask("  escolha")
        if choice == "1":
            run_module("tools.filters", ["status"])
        elif choice == "2":
            run_module("tools.filters", ["check"])
        elif choice == "3":
            run_module("tools.filters", ["edit"])
        elif choice == "0":
            return
        pause()


def submenu_backups() -> None:
    while True:
        print()
        files = sorted(common.BACKUPS.glob("*"), key=lambda p: p.stat().st_mtime, reverse=True) if common.BACKUPS.is_dir() else []
        total = sum(f.stat().st_size for f in files if f.is_file())
        lines = [f"{len(files)} arquivo(s) · {common.format_bytes(total)} no total", ""]
        for f in files[:8]:
            lines.append(f"  {f.name[:52]:52s} {common.format_bytes(f.stat().st_size):>9s}")
        if len(files) > 8:
            lines.append(f"  ... e mais {len(files) - 8}")
        lines += ["", "[1] Abrir pasta   [2] Apagar backups com mais de 30 dias   [0] Voltar"]
        box("backups", lines)
        choice = ask("  escolha")
        if choice == "1":
            os.startfile(str(common.BACKUPS))  # noqa: S606
        elif choice == "2":
            if common.confirm("  Apagar backups com mais de 30 dias?"):
                import time
                cutoff = time.time() - 30 * 86400
                removed = 0
                for f in files:
                    if f.is_file() and f.stat().st_mtime < cutoff:
                        f.unlink()
                        removed += 1
                print(f"  {removed} arquivo(s) removido(s).")
        elif choice == "0":
            return
        pause()


def ask(prompt: str) -> str:
    try:
        return input(c(prompt + ": ", BOLD, WHITE)).strip()
    except EOFError:
        return "0"


def menu() -> int:
    while True:
        os.system("cls" if os.name == "nt" else "clear")
        banner()
        print()
        box("sistema", system_lines())
        print()
        box("menu", [
            f"{c('[1]', WHITE)} Fundo animado      GIF, vídeo, APNG, WebP",
            f"{c('[2]', WHITE)} Patch nativo      GIF animado no upload do Brave",
            f"{c('[3]', WHITE)} Tweaks            privacidade e desempenho",
            f"{c('[4]', WHITE)} Flags             brave://flags experimentais",
            f"{c('[5]', WHITE)} Tema NOIR         preto puro no Brave + Windows",
            f"{c('[6]', WHITE)} Diagnóstico       reparar perfil e patch",
            f"{c('[7]', WHITE)} Filtros           lista personalizada",
            f"{c('[8]', WHITE)} Backups           espaço e arquivos salvos",
            f"{c('[0]', GRAY)} Sair",
        ])
        choice = ask("\n  escolha")
        if choice == "1":
            action_fundo()
            pause()
        elif choice == "2":
            action_patch()
            pause()
        elif choice == "3":
            submenu_tweaks()
        elif choice == "4":
            submenu_flags()
        elif choice == "5":
            submenu_noir()
        elif choice == "6":
            submenu_repair()
        elif choice == "7":
            submenu_filters()
        elif choice == "8":
            submenu_backups()
        elif choice == "0":
            print(c("\n  até logo :)\n", DIM, GRAY))
            return 0


TOOLS = {
    "fundo": ("tools.fundo", []),
    "patch": ("tools.patch", []),
    "tweaks": ("tools.tweaks", None),
    "flags": ("tools.flags", None),
    "noir": ("tools.noir", None),
    "repair": ("tools.repair", None),
    "filters": ("tools.filters", None),
    "menu": (None, None),
}


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    argv = [a for a in argv if a != "--no-color"]
    if os.name == "nt":
        _enable_windows_console()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    if not argv or argv[0] == "menu":
        return menu()
    tool = argv[0]
    rest = argv[1:]
    if tool not in TOOLS or tool == "menu":
        print(f"Ferramenta desconhecida: {tool}\nDisponíveis: {', '.join(k for k in TOOLS if k != 'menu')}", file=sys.stderr)
        return 2
    module_name, _ = TOOLS[tool]
    if tool in ("fundo", "patch"):
        # repassa para o script existente (que tem seu próprio menu/CLI)
        import importlib
        mod = importlib.import_module(module_name)
        return int(mod.main(rest) or 0)
    return run_module(module_name, rest)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print()
        sys.exit(130)
