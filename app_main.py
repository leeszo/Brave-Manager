#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ponto de entrada do Brave Manager (aplicativo desktop)."""
import os
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

# em modo --windowed (exe sem console) stdout/stderr podem ser None
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

from app.main import main  # noqa: E402


def _run() -> int:
    try:
        return main()
    except Exception:
        details = traceback.format_exc()
        log = Path(os.environ.get("TEMP", ".")) / "brave_manager_error.log"
        try:
            log.write_text(details, encoding="utf-8")
        except OSError:
            pass
        try:
            import tkinter.messagebox as mb
            mb.showerror("Brave Manager", f"Erro inesperado:\n\n{details[-1500:]}\n\nLog: {log}")
        except Exception:
            pass
        return 1


if __name__ == "__main__":
    sys.exit(_run())
