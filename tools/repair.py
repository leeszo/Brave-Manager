# -*- coding: utf-8 -*-
"""Diagnóstico e reparo do Brave: JSONs, fundos personalizados e patch."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools import common  # noqa: E402

OK = "[ok]"
WARN = "[!]"
BAD = "[x]"


def _check_patch() -> None:
    try:
        from tools import patch as patcher
        dll, version = patcher.find_chrome_dll(None)
        cls = patcher.classify(dll.read_bytes())
        state = cls["state"]
        label = {"patched": "PATCH APLICADO", "original": "ORIGINAL", "unknown": "DESCONHECIDO"}[state]
        mark = OK if state == "patched" else WARN
        print(f"{mark} chrome.dll ({version}): {label}")
        if state == "patched":
            print("     O Brave aceita GIF/WebP/APNG animados direto no upload nativo.")
        else:
            print("     Rode tools\\BravePatchFundoAnimado.cmd --apply para aceitar GIF animado no upload.")
    except Exception as e:
        print(f"{WARN} Não foi possível verificar o patch do chrome.dll: {e}")


def _check_profile(profile: Path, fix: bool) -> int:
    problems = 0
    prefs_path = profile / "Preferences"
    local_path = common.user_data_dir() / "Local State"
    print(f"\nPerfil: {profile.name} ({common.profile_name(profile)})")

    for path in (prefs_path, local_path):
        try:
            common.load_json(path)
            print(f"{OK} JSON válido: {path.name}")
        except Exception as e:
            problems += 1
            print(f"{BAD} JSON inválido: {path} ({e})")

    try:
        prefs = common.load_json(prefs_path)
    except Exception:
        # Preferences inválido já foi reportado acima; não há como analisar o perfil
        return problems
    if not isinstance(prefs, dict):
        print(f"{BAD} Preferences não contém um objeto JSON válido.")
        return problems + 1
    ntp = common.deep_get(prefs, "brave.new_tab_page", {}) or {}
    if not isinstance(ntp, dict):
        ntp = {}
    listed = [x for x in (ntp.get("custom_background_image_list") or []) if isinstance(x, str)]
    selected = (ntp.get("background") or {}).get("selected_value") if isinstance(ntp.get("background"), dict) else None
    folder = profile / "sanitized_background_images"
    on_disk = {p.name for p in folder.iterdir() if p.is_file()} if folder.is_dir() else set()

    missing = [name for name in listed if name not in on_disk]
    orphans = sorted(on_disk - set(listed))
    if missing:
        problems += len(missing)
        print(f"{WARN} {len(missing)} fundo(s) na lista sem arquivo no disco: {', '.join(missing[:8])}")
    else:
        print(f"{OK} Todos os {len(listed)} fundos da lista existem no disco.")
    if selected and selected not in on_disk:
        problems += 1
        print(f"{WARN} Fundo selecionado ausente: {selected}")
    if orphans:
        print(f"{WARN} {len(orphans)} arquivo(s) no disco fora da lista: {', '.join(orphans[:8])}")

    # imagens estáticas disfarçadas de GIF (resultado do upload antigo)
    static = []
    try:
        from PIL import Image
        for name in sorted(on_disk):
            try:
                with Image.open(folder / name) as im:
                    if getattr(im, "n_frames", 1) <= 1 and im.format in ("PNG", "JPEG"):
                        static.append(name)
            except Exception:
                pass
    except ImportError:
        pass
    if static:
        print(f"{WARN} {len(static)} arquivo(s) estático(s) com nome enganoso (sem animação): {', '.join(static[:8])}")
        print("     Reenvie o original com tools\\BraveFundoAnimado.cmd para recuperar a animação.")

    if fix and (missing or (selected and selected not in on_disk)):
        backup = common.backup_file(prefs_path, f"{profile.name}_Preferences_repair")
        listed = [name for name in listed if name in on_disk]
        ntp["custom_background_image_list"] = listed
        if selected and selected not in on_disk:
            if listed:
                ntp["background"]["selected_value"] = listed[0]
            else:
                ntp.pop("background", None)
        common.save_json(prefs_path, prefs)
        print(f"{OK} Reparado. Backup: {backup}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="repair", description="Diagnóstico e reparo do Brave.")
    parser.add_argument("--fix", action="store_true", help="Remove entradas quebradas (com backup)")
    parser.add_argument("--patch", action="store_true", help="Inclui a checagem do patch nativo")
    parser.add_argument("--profile", help="Pasta do perfil")
    args = parser.parse_args(argv)
    try:
        ud = common.user_data_dir()
        exe = common.brave_exe()
        print(f"{OK} Brave: {exe or 'exe não encontrado'}")
        print(f"{OK} Dados: {ud}")
        print(f"{OK if not common.brave_is_running() else WARN} Brave aberto: {'sim' if common.brave_is_running() else 'não'}")
        if args.patch:
            _check_patch()
        targets = [common.default_profile()] if not args.profile else [
            p for p in common.profiles() if p.name.lower() == args.profile.lower()
        ] or [ud / args.profile]
        total = 0
        for profile in targets:
            if (profile / "Preferences").is_file():
                total += _check_profile(profile, args.fix)
        print(f"\nResumo: {total} problema(s) encontrado(s).")
        return 0 if total == 0 else 1
    except common.BraveError as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
