# -*- coding: utf-8 -*-
"""Ponte entre a interface e as ferramentas (threads, saída, estado)."""
from __future__ import annotations

import ctypes
import io
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path
from typing import Callable


def runtime_root() -> Path:
    """Pasta de dados do app: pasta do .exe quando congelado, senão a raiz do projeto."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


ROOT = runtime_root()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class _ThreadStream:
    """sys.stdout/stderr que desvia a saída só da thread que estiver capturando.

    redirect_stdout é global do processo e mistura a saída de tarefas simultâneas
    (além de engolir prints da UI). Este wrapper usa um buffer por thread e cai no
    stream original quando a thread não está capturando.
    """

    def __init__(self, fallback):
        self._fallback = fallback
        self._local = threading.local()

    def _target(self):
        return getattr(self._local, "buffer", None) or self._fallback

    def write(self, data):
        target = self._target()
        if target is None:
            return len(data) if isinstance(data, str) else 0
        return target.write(data)

    def writelines(self, lines):
        for line in lines:
            self.write(line)

    def flush(self):
        target = self._target()
        if target is not None:
            try:
                target.flush()
            except Exception:
                pass

    def isatty(self):
        target = self._target()
        try:
            return bool(target is not None and target.isatty())
        except Exception:
            return False

    def reconfigure(self, **kwargs):
        target = self._target()
        reconfigure = getattr(target, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(**kwargs)

    def __getattr__(self, name):
        return getattr(self._fallback, name)


_STREAM_LOCK = threading.Lock()


def _install_thread_streams() -> None:
    global _STREAMS_INSTALLED
    with _STREAM_LOCK:
        if not isinstance(sys.stdout, _ThreadStream):
            sys.stdout = _ThreadStream(sys.stdout)
        if not isinstance(sys.stderr, _ThreadStream):
            sys.stderr = _ThreadStream(sys.stderr)


_STREAMS_INSTALLED = False
# compatibilidade: algumas ferramentas/rotinas checam esse atributo
_RUN_LOCK = threading.Lock()


class _UiDispatcher:
    """Fila de callbacks executados na thread principal do Tk.

    Threads de trabalho nunca tocam em widgets: só enfileiram aqui. A thread da
    UI drena a fila a cada 30 ms via after(), o que funciona tanto em mainloop()
    quanto em root.update() (testes/smoke/captura de tela).
    """

    def __init__(self, root):
        self.root = root
        self.queue: queue.Queue = queue.Queue()
        self._alive = True
        self._schedule()

    def _schedule(self) -> None:
        try:
            self.root.after(30, self._pump)
        except Exception:
            self._alive = False

    def _pump(self) -> None:
        if not self._alive:
            return
        try:
            if not self.root.winfo_exists():
                self._alive = False
                return
        except Exception:
            self._alive = False
            return
        for _ in range(100):
            try:
                fn = self.queue.get_nowait()
            except queue.Empty:
                break
            try:
                fn()
            except Exception:
                pass
        self._schedule()

    def post(self, fn: Callable[[], None]) -> None:
        self.queue.put(fn)


def init_dispatcher(root) -> None:
    """Chame na thread principal (ex.: ao criar a janela) para habilitar post_ui."""
    if getattr(root, "_bm_dispatcher", None) is None:
        root._bm_dispatcher = _UiDispatcher(root)


def post_ui(root, fn: Callable[[], None]) -> None:
    """Agenda fn para rodar na thread da UI (seguro a partir de qualquer thread)."""
    disp = getattr(root, "_bm_dispatcher", None)
    if disp is None and threading.current_thread() is threading.main_thread():
        try:
            root._bm_dispatcher = _UiDispatcher(root)
            disp = root._bm_dispatcher
        except Exception:
            disp = None
    if disp is not None:
        disp.post(fn)
        return
    # fallback (sem dispatcher): tenta o after direto
    try:
        root.after(0, fn)
    except Exception:
        pass


def brave_running() -> bool:
    from tools import common
    return common.brave_is_running()


def run_task(root, log, fn: Callable, done: Callable[[bool], None] | None = None,
             label: str | None = None) -> None:
    """Executa fn em uma thread e joga stdout/stderr no PixelLog, sem misturar tarefas."""

    def worker() -> None:
        _install_thread_streams()
        buf = io.StringIO()
        local = threading.local()
        streams = [s for s in (sys.stdout, sys.stderr) if isinstance(s, _ThreadStream)]
        for stream in streams:
            stream._local.buffer = buf
        ok = True
        try:
            fn()
        except Exception as e:  # noqa: BLE001 - a mensagem vai para o log
            ok = False
            buf.write(f"\nERRO: {e}\n")
        finally:
            for stream in streams:
                try:
                    del stream._local.buffer
                except AttributeError:
                    pass
        text = buf.getvalue().strip() or "(sem saída)"
        if not text.endswith("\n"):
            text += "\n"

        def finish() -> None:
            try:
                if log is not None:
                    log.write(text, "ok" if ok else "err")
            except Exception:
                pass
            if label:
                try:
                    from tools import activity
                    activity.log(label, "concluído" if ok else "falhou", ok)
                except Exception:
                    pass
            if done:
                try:
                    done(ok)
                except Exception:
                    pass

        post_ui(root, finish)

    threading.Thread(target=worker, daemon=True, name=f"task-{label or 'app'}").start()


def run_bg(root, fn: Callable, done: Callable[[bool, object], None] | None = None) -> None:
    """Tarefa curta sem log: roda fn em thread e devolve (ok, resultado) na thread da UI."""

    def worker() -> None:
        ok = True
        try:
            result = fn()
        except Exception as e:  # noqa: BLE001 - devolvido para a UI decidir
            ok, result = False, e

        def finish() -> None:
            if done:
                try:
                    done(ok, result)
                except Exception:
                    pass

        post_ui(root, finish)

    threading.Thread(target=worker, daemon=True, name="bg-task").start()


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def restart_as_admin(root) -> bool:
    if getattr(sys, "frozen", False):
        exe, params = sys.executable, ""
    else:
        exe, params = sys.executable, subprocess.list2cmdline([str(ROOT / "app_main.py")])
    try:
        rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, str(ROOT), 1)
    except Exception:
        return False
    if int(rc) > 32:
        try:
            root.after(200, root.destroy)
        except Exception:
            pass
        return True
    return False


def open_path(path: Path) -> None:
    os.startfile(str(path))  # noqa: S606 - Windows


def brave_version() -> str:
    exe = None
    for env in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(env)
        if not base:
            continue
        candidate = Path(base) / "BraveSoftware" / "Brave-Browser" / "Application" / "brave.exe"
        if candidate.is_file():
            exe = candidate
            break
    if not exe:
        return "?"
    try:
        versions = [p.name for p in exe.parent.iterdir() if p.is_dir() and (p / "chrome.dll").is_file()]
    except OSError:
        return "?"
    versions.sort(key=lambda s: [int(x) if x.isdigit() else -1 for x in s.split(".")])
    return versions[-1] if versions else "?"
