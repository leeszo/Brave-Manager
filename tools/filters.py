# -*- coding: utf-8 -*-
"""Filtros personalizados de bloqueio (estilo uBlock/Adblock).

O Brave não oferece, nesta versão, uma tela para importar listas arbitrárias
de filtros. Este módulo guarda e valida a lista em data/filtros.txt, mostra
onde usá-la (brave://settings/shields/filters, se existir na sua versão, ou
em uma extensão de bloqueio como uBlock Origin) e valida a sintaxe.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools import common  # noqa: E402

FILTERS_FILE = common.DATA / "filtros.txt"
COSMETIC = ("##", "#@#", "#?#", "#$#")
NETWORK_HINTS = ("$", "||", "@@")


def _read() -> list[str]:
    if not FILTERS_FILE.is_file():
        return []
    return FILTERS_FILE.read_text(encoding="utf-8", errors="replace").splitlines()


def cmd_status() -> int:
    lines = _read()
    rules = [l for l in lines if l.strip() and not l.lstrip().startswith(("!", "# "))]
    cosmetic = [l for l in rules if any(h in l for h in COSMETIC)]
    network = [l for l in rules if l not in cosmetic]
    print(f"Arquivo: {FILTERS_FILE}")
    print(f"Regras: {len(rules)}  (cosméticas: {len(cosmetic)}, rede/outras: {len(network)})")
    print("\nOnde usar:")
    print("  1. brave://settings/shields/filters  (se a sua versão do Brave tiver 'Adicionar lista')")
    print("  2. Extensão uBlock Origin/Lite: Painel > Minhas listas > Importar (cole o conteúdo)")
    print("  3. Edite a lista com: python tools/filters.py edit")
    return 0


def cmd_check() -> int:
    lines = _read()
    bad = []
    for n, line in enumerate(lines, 1):
        s = line.strip()
        if not s or s.startswith("!") or s.startswith("["):
            continue
        if "#" in s and not any(h in s for h in COSMETIC) and not s.startswith("#"):
            bad.append((n, "possível seletor cosmético sem '##'", s))
        if "##" in s and not s.split("##", 1)[0].strip():
            bad.append((n, "regra cosmética sem domínio", s))
    if not bad:
        print(f"[ok] {len(lines)} linhas verificadas, nenhum problema óbvio.")
        return 0
    for n, reason, s in bad:
        print(f"[!] linha {n}: {reason}: {s[:90]}")
    return 1


def cmd_edit() -> int:
    FILTERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not FILTERS_FILE.exists():
        FILTERS_FILE.write_text("! Filtros personalizados\n", encoding="utf-8")
    os.startfile(str(FILTERS_FILE))  # noqa: S606 (Windows)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="filters", description="Filtros personalizados.")
    parser.add_argument("action", nargs="?", default="status", choices=["status", "check", "edit"])
    args = parser.parse_args(argv)
    if args.action == "status":
        return cmd_status()
    if args.action == "check":
        return cmd_check()
    return cmd_edit()


if __name__ == "__main__":
    sys.exit(main())
