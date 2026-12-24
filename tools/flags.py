# -*- coding: utf-8 -*-
"""Gerencia flags experimentais do Brave (as mesmas de brave://flags).

Elas ficam em <User Data>\\Local State, em browser.enabled_labs_experiments,
no formato "nome-da-flag@indice". O Brave precisa estar fechado.
Tudo é reversível (revert) e gera backup do Local State.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools import common  # noqa: E402

# id: flag do Chromium, índice da opção (1 = habilitado, 2 = desabilitado)
FLAGS: dict[str, dict] = {
    "gpu_raster": dict(flag="enable-gpu-rasterization", value=1,
                       label="Rasterização por GPU", desc="Usa a GPU para desenhar páginas (mais fps)."),
    "zero_copy": dict(flag="enable-zero-copy", value=1,
                      label="Zero-copy", desc="Reduz cópias de memória na rasterização."),
    "ignore_blocklist": dict(flag="ignore-gpu-blocklist", value=1,
                             label="Ignorar blocklist da GPU", desc="Força aceleração mesmo se a GPU estiver na lista negra (pode instabilizar)."),
    "canvas_oop": dict(flag="canvas-oop-rasterization", value=1,
                       label="Canvas fora do processo", desc="Rasteriza canvas em processo separado."),
    "parallel_dl": dict(flag="enable-parallel-downloading", value=1,
                        label="Downloads paralelos", desc="Baixa arquivos em várias conexões."),
    "quic": dict(flag="enable-quic", value=1,
                 label="HTTP/3 (QUIC)", desc="Protocolo mais rápido em redes compatíveis."),
    "smooth_off": dict(flag="smooth-scrolling", value=2,
                       label="Rolagem instantânea", desc="Desliga a animação da rolagem (resposta mais direta)."),
}


def _local_state() -> Path:
    return common.user_data_dir() / "Local State"


def _entries(data: dict) -> list[str]:
    value = common.deep_get(data, "browser.enabled_labs_experiments", [])
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def _flag_state(entries: list[str], name: str) -> str | None:
    for item in entries:
        if item.split("@", 1)[0] == name:
            return item
    return None


def cmd_list() -> int:
    try:
        data = common.load_json(_local_state())
    except (OSError, ValueError) as e:
        print(f"AVISO: não foi possível ler Local State ({e}); mostrando tudo como padrão.")
        data = {}
    entries = _entries(data)
    print(f"Flags em {_local_state()}:\n")
    for fid, f in FLAGS.items():
        cur = _flag_state(entries, f["flag"])
        mark = "x" if cur == f"{f['flag']}@{f['value']}" else " "
        print(f" [{mark}] {fid:16s} {f['label']}")
        print(f"      {f['desc']}  (flag: {f['flag']}@{f['value']}, atual: {cur or 'padrão'})")
    others = [e for e in entries if e.split("@", 1)[0] not in {f["flag"] for f in FLAGS.values()}]
    if others:
        print(f"\nOutras flags já ativas ({len(others)}): {', '.join(others)}")
    return 0


def _require_closed(close: bool) -> bool:
    if not common.brave_is_running():
        return True
    if not close:
        print("Feche o Brave (ou use --close).", file=sys.stderr)
        return False
    print("Fechando o Brave...")
    return common.close_brave()


def _save(entries: list[str]) -> None:
    path = _local_state()
    data = common.load_json(path)
    common.deep_set(data, "browser.enabled_labs_experiments", entries)
    bak = common.backup_file(path, "LocalState_flags")
    common.save_json(path, data)
    print(f"  backup: {bak}")


def cmd_apply(ids: list[str], close: bool) -> int:
    ids = ids or list(FLAGS)
    bad = [fid for fid in ids if fid not in FLAGS]
    if bad:
        print(f"Flag(s) desconhecida(s): {', '.join(bad)}", file=sys.stderr)
        return 2
    if not _require_closed(close):
        return 1
    data = common.load_json(_local_state())
    entries = [e for e in _entries(data) if e.split("@", 1)[0] not in {FLAGS[i]["flag"] for i in ids}]
    for fid in ids:
        f = FLAGS[fid]
        entries.append(f"{f['flag']}@{f['value']}")
        print(f"  {f['flag']}@{f['value']}  ({f['label']})")
    _save(entries)
    print("\nPronto. Abra o Brave para testar (brave://flags mostra o estado).")
    return 0


def cmd_revert(ids: list[str], close: bool) -> int:
    ids = ids or list(FLAGS)
    bad = [fid for fid in ids if fid not in FLAGS]
    if bad:
        print(f"Flag(s) desconhecida(s): {', '.join(bad)}", file=sys.stderr)
        return 2
    if not _require_closed(close):
        return 1
    data = common.load_json(_local_state())
    names = {FLAGS[i]["flag"] for i in ids}
    entries = [e for e in _entries(data) if e.split("@", 1)[0] not in names]
    _save(entries)
    print("Flags removidas: " + ", ".join(sorted(names)))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="flags", description="Flags experimentais do Brave.")
    parser.add_argument("action", nargs="?", default="list", choices=["list", "apply", "revert"])
    parser.add_argument("ids", nargs="*")
    parser.add_argument("--close", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.action == "list":
            return cmd_list()
        if args.action == "apply":
            return cmd_apply(args.ids, args.close)
        return cmd_revert(args.ids, args.close)
    except common.BraveError as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 1
    except (OSError, ValueError) as e:
        print(f"ERRO: não foi possível ler/gravar os dados do Brave: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
