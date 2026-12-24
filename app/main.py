# -*- coding: utf-8 -*-
"""Janela principal do Brave Manager."""
from __future__ import annotations

import argparse
import os
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from datetime import datetime
from pathlib import Path

from . import services, theme
from .pages import (BackupsPage, ConfigPage, DoctorPage, FiltersPage, FlagsPage,
                    FundoPage, HistoryPage, HomePage, NoirPage, PatchPage,
                    SimulatorPage, TweaksPage)
from .widgets import NavButton, PixelButton, mlabel, plabel

NAV_GROUPS = [
    ("SISTEMA", [("home", "HOME", "home")]),
    ("PERSONALIZAR", [
        ("fundo", "FUNDO", "image"),
        ("patch", "PATCH", "shield"),
        ("tweaks", "TWEAKS", "sliders"),
        ("flags", "FLAGS", "flag"),
        ("noir", "TEMA NOIR", "moon"),
    ]),
    ("EXPLORAR", [
        ("simulador", "SIMULADOR", "monitor"),
        ("config", "CONFIG", "list"),
        ("history", "HISTÓRICO", "clock"),
    ]),
    ("MANUTENÇÃO", [
        ("doctor", "DOCTOR", "wrench"),
        ("filters", "FILTROS", "filter"),
        ("backups", "BACKUPS", "disk"),
    ]),
]

PAGES = {
    "home": HomePage,
    "fundo": FundoPage,
    "patch": PatchPage,
    "tweaks": TweaksPage,
    "flags": FlagsPage,
    "noir": NoirPage,
    "simulador": SimulatorPage,
    "config": ConfigPage,
    "history": HistoryPage,
    "doctor": DoctorPage,
    "filters": FiltersPage,
    "backups": BackupsPage,
}

NAV_ORDER = [key for _, items in NAV_GROUPS for key, _, _ in items]
PAGE_META = {key: (group, label) for group, items in NAV_GROUPS for key, label, _ in items}


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.pages: dict = {}
        self.nav: dict[str, NavButton] = {}
        self.current = "home"
        self._toast_job = None
        self._toast_active = False
        self._status_busy = False
        self._closed = False
        self._tick_job = None
        services.init_dispatcher(root)
        self._build()
        self.show("home")
        self._tick_status()

    # ------------------------------------------------------------------ layout
    def _build(self) -> None:
        root = self.root
        root.title(theme.APP_NAME)
        root.configure(bg=theme.BLACK)
        w, h = 1180, 760
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 3)
        root.geometry(f"{w}x{h}+{x}+{y}")
        root.minsize(1040, 700)
        icon = theme.resource_path("assets/icon.ico")
        if icon.is_file():
            try:
                root.iconbitmap(default=str(icon))
            except Exception:
                pass
        self._style_titlebar()
        root.grid_rowconfigure(0, weight=1)
        root.grid_columnconfigure(1, weight=1)
        root.protocol("WM_DELETE_WINDOW", self._on_close)

        # ------------------------------------------------------------ sidebar
        side = tk.Frame(root, bg=theme.BLACK, width=208)
        side.grid(row=0, column=0, rowspan=2, sticky="ns")
        side.pack_propagate(False)
        tk.Frame(side, bg=theme.LINE, width=1).place(relx=1.0, y=0, relheight=1.0, anchor="ne")

        # rodapé da sidebar: cartão de status ao vivo
        bottom = tk.Frame(side, bg=theme.BLACK)
        bottom.pack(side="bottom", fill="x", padx=10, pady=(6, 8))
        card = tk.Frame(bottom, bg=theme.BLACK, highlightbackground=theme.LINE, highlightthickness=1)
        card.pack(fill="x")
        top_row = tk.Frame(card, bg=theme.BLACK)
        top_row.pack(fill="x", padx=8, pady=(7, 2))
        self.side_dot = tk.Canvas(top_row, width=10, height=10, bg=theme.BLACK, highlightthickness=0, bd=0)
        self.side_dot.pack(side="left", padx=(0, 4))
        self.side_status = mlabel(top_row, "VERIFICANDO…", size=8, fg=theme.GRAY, bg=theme.BLACK)
        self.side_status.pack(side="left")
        self.side_version = mlabel(card, "Brave —", size=8, fg=theme.MID, bg=theme.BLACK, anchor="w")
        self.side_version.pack(fill="x", padx=8, pady=(0, 4))
        tk.Frame(card, bg=theme.LINE, height=1).pack(fill="x", padx=8)
        row2 = tk.Frame(card, bg=theme.BLACK)
        row2.pack(fill="x", padx=8, pady=(4, 6))
        self.side_admin = mlabel(row2, "MODO USUÁRIO", size=8, fg=theme.MID, bg=theme.BLACK, anchor="w")
        self.side_admin.pack(side="left")
        plabel(row2, f"v{theme.VERSION}", size=5, fg=theme.GRAY, bg=theme.BLACK).pack(side="right")

        # seletor de tema da interface (NOIR / CLARO / BRAVE)
        theme_box = tk.Frame(side, bg=theme.BLACK)
        theme_box.pack(side="bottom", fill="x", padx=10, pady=(0, 6))
        plabel(theme_box, "TEMA DO APP", size=5, fg=theme.GRAY, bg=theme.BLACK).pack(
            anchor="w", padx=2, pady=(0, 4))
        for idx, key in enumerate(theme.THEME_ORDER):
            active = key == theme.CURRENT_THEME
            btn = PixelButton(
                theme_box, theme.THEME_LABELS[key],
                command=lambda k=key: self.set_theme(k),
                variant="solid" if active else "outline",
                height=24, width=184, font_size=6,
                hint=f"Usa o tema {theme.THEME_LABELS[key]} na interface.",
            )
            btn.pack(fill="x", pady=(0, 3 if idx < len(theme.THEME_ORDER) - 1 else 0))

        # navegação (o nome do app fica só no título da janela)
        nav = tk.Frame(side, bg=theme.BLACK)
        nav.pack(fill="x", padx=8, pady=(10, 0))
        for group, items in NAV_GROUPS:
            gh = tk.Frame(nav, bg=theme.BLACK)
            gh.pack(fill="x", padx=8, pady=(6, 1))
            mk = tk.Canvas(gh, width=8, height=8, bg=theme.BLACK, highlightthickness=0, bd=0)
            mk.pack(side="left", padx=(0, 5))
            mk.create_rectangle(1, 1, 5, 5, fill=theme.MID, outline="")
            mlabel(gh, group, size=8, fg=theme.GRAY, bg=theme.BLACK).pack(side="left")
            for key, label, icon_name in items:
                btn = NavButton(nav, label, icon_name, command=lambda k=key: self.show(k),
                                height=24, width=192)
                btn.pack(fill="x", pady=1)
                self.nav[key] = btn

        # ---------------------------------------------------------------- topo
        right = tk.Frame(root, bg=theme.BLACK)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)

        top = tk.Frame(right, bg=theme.BLACK)
        top.grid(row=0, column=0, sticky="ew", padx=18, pady=(9, 7))
        self.crumb_group = plabel(top, "SISTEMA", size=6, fg=theme.GRAY, bg=theme.BLACK)
        self.crumb_group.pack(side="left")
        mlabel(top, "  /  ", size=8, fg=theme.DIM, bg=theme.BLACK).pack(side="left")
        self.crumb_page = plabel(top, "HOME", size=6, fg=theme.WHITE, bg=theme.BLACK)
        self.crumb_page.pack(side="left")
        self.admin_label = plabel(top, "MODO USUÁRIO", size=5, fg=theme.GRAY, bg=theme.BLACK,
                                  highlightbackground=theme.LINE, highlightthickness=1, padx=7, pady=4)
        self.admin_label.pack(side="right", padx=(6, 0))
        self.header_status = plabel(top, "■ VERIFICANDO…", size=5, fg=theme.BLACK, bg=theme.WHITE,
                                    padx=8, pady=4)
        self.header_status.pack(side="right")
        self.clock_label = mlabel(top, "", size=8, fg=theme.GRAY, bg=theme.BLACK)
        self.clock_label.pack(side="right", padx=(0, 10))
        line = tk.Frame(right, bg=theme.LINE, height=1)
        line.grid(row=0, column=0, sticky="sew", padx=18, pady=(0, 0))

        self.container = tk.Frame(right, bg=theme.BLACK)
        self.container.grid(row=1, column=0, sticky="nsew", padx=18, pady=(10, 4))
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)
        for key, cls in PAGES.items():
            page = cls(self.container, self)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[key] = page

        # -------------------------------------------------------------- rodapé
        footer = tk.Frame(right, bg=theme.BLACK)
        footer.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 7))
        tk.Frame(footer, bg=theme.LINE, height=1).pack(fill="x", pady=(0, 5))
        row = tk.Frame(footer, bg=theme.BLACK)
        row.pack(fill="x")
        self.toast_label = mlabel(row, "", size=8, fg=theme.GRAY, bg=theme.BLACK, anchor="w")
        self.toast_label.pack(side="left", fill="x", expand=True)
        self.shortcut_label = mlabel(row, "F5 ATUALIZAR   ·   CTRL+1…9 NAVEGAR", size=8,
                                     fg=theme.MID, bg=theme.BLACK, anchor="e")
        self.shortcut_label.pack(side="right")

        # atalhos de teclado
        root.bind("<F5>", lambda e: self._refresh_current())
        for idx, key in enumerate(NAV_ORDER[:9], start=1):
            root.bind(f"<Control-Key-{idx}>", lambda e, k=key: self.show(k))
        self._update_clock()

    @staticmethod
    def _colorref(hex_color: str) -> int:
        value = hex_color.lstrip("#")
        r, g, b = (int(value[i:i + 2], 16) for i in (0, 2, 4))
        return r | (g << 8) | (b << 16)

    def _style_titlebar(self) -> None:
        """Ajusta a barra de título do Windows ao tema atual (escura ou clara)."""
        if os.name != "nt":
            return
        try:
            import ctypes
            self.root.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            enabled = ctypes.c_int(1 if theme.TITLEBAR_DARK else 0)
            for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE
                if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                        hwnd, attr, ctypes.byref(enabled), ctypes.sizeof(enabled)) == 0:
                    break
            caption = ctypes.c_int(self._colorref(theme.TITLEBAR_BG))
            text = ctypes.c_int(self._colorref(theme.TITLEBAR_FG))
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(caption), ctypes.sizeof(caption))
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(text), ctypes.sizeof(text))
        except Exception:
            pass

    # ------------------------------------------------------------------ temas
    def set_theme(self, name: str, persist: bool = True) -> None:
        key = (name or "noir").strip().lower()
        if key not in theme.THEMES or key == theme.CURRENT_THEME:
            return
        theme.apply_theme(key)
        if persist:
            theme.save_theme(key)
        self._rebuild()

    def _rebuild(self) -> None:
        current = self.current
        for attr in ("_tick_job", "_toast_job"):
            job = getattr(self, attr, None)
            if job:
                try:
                    self.root.after_cancel(job)
                except tk.TclError:
                    pass
                setattr(self, attr, None)
        self._status_busy = False
        self._toast_active = False
        from . import pages as pages_mod
        pages_mod._BACKDROP_PHOTOS.clear()
        try:
            for child in self.root.winfo_children():
                child.destroy()
        except tk.TclError:
            pass
        self.pages = {}
        self.nav = {}
        self.current = current
        self._build()
        self.show(current)
        self._tick_status()

    # ------------------------------------------------------------------ ações
    def _refresh_current(self) -> None:
        page = self.pages.get(self.current)
        if page is not None:
            try:
                page.refresh()
                self.toast("Estado atualizado.")
            except Exception as e:  # noqa: BLE001 - aparece no rodapé
                self.toast(f"Erro ao atualizar: {e}")

    def show(self, key: str) -> None:
        if key not in self.pages:
            return
        self.current = key
        page = self.pages[key]
        page.tkraise()
        group, label = PAGE_META.get(key, ("", key.upper()))
        try:
            self.crumb_group.configure(text=group)
            self.crumb_page.configure(text=label)
        except tk.TclError:
            pass
        for nav_key, btn in self.nav.items():
            btn.set_active(nav_key == key)
        try:
            page.refresh()
        except Exception as e:  # noqa: BLE001 - aparece no rodapé
            self.toast(f"Erro ao atualizar {key}: {e}")

    def toast(self, message: str) -> None:
        if self._closed:
            return
        self._toast_active = True
        try:
            self.toast_label.configure(text="›  " + message, fg=theme.WHITE)
            if self._toast_job:
                self.root.after_cancel(self._toast_job)
            self._toast_job = self.root.after(6000, self._end_toast)
        except tk.TclError:
            pass

    def _end_toast(self) -> None:
        self._toast_job = None
        self._toast_active = False
        if not self._closed:
            self._show_last_activity()

    def _show_last_activity(self) -> None:
        try:
            from tools import activity
            last = activity.last()
        except Exception:
            last = None
        if self._toast_active:
            return
        try:
            if last:
                stamp = str(last.get("ts", "")).replace("T", " ")
                when = f"{stamp[8:10]}/{stamp[5:7]} {stamp[11:16]}"
                mark = "■" if last.get("ok") else "□"
                self.toast_label.configure(
                    text=f"{mark}  ÚLTIMA ATIVIDADE: {when} · {last.get('action', '')}",
                    fg=theme.GRAY)
            else:
                self.toast_label.configure(text="Nenhuma atividade registrada ainda.", fg=theme.MID)
        except tk.TclError:
            pass

    # ------------------------------------------------------------------ status
    def _update_clock(self) -> None:
        if self._closed:
            return
        now = datetime.now()
        days = ("SEG", "TER", "QUA", "QUI", "SEX", "SÁB", "DOM")
        try:
            self.clock_label.configure(text=f"{days[now.weekday()]} · {now:%d/%m/%Y} · {now:%H:%M}")
        except tk.TclError:
            return
        self.root.after(1000, self._update_clock)

    def _tick_status(self) -> None:
        if self._closed:
            return
        if not self._status_busy:
            self._status_busy = True
            threading.Thread(target=self._poll_status, daemon=True).start()
        try:
            self._tick_job = self.root.after(4000, self._tick_status)
        except tk.TclError:
            pass

    def _poll_status(self) -> None:
        try:
            running = services.brave_running()
        except Exception:
            running = False
        version = services.brave_version()
        admin = services.is_admin()
        if self._closed:
            return
        services.post_ui(self.root, lambda: self._apply_status(running, version, admin))

    def _apply_status(self, running: bool, version: str, admin: bool) -> None:
        if self._closed:
            return
        self._status_busy = False
        try:
            if running:
                self.header_status.configure(text=f"■ BRAVE ABERTO  ·  v{version}", bg=theme.WHITE, fg=theme.BLACK)
                self.side_status.configure(text="BRAVE ABERTO", fg=theme.WHITE)
                self._draw_dot(True)
            else:
                self.header_status.configure(text=f"□ BRAVE FECHADO  ·  v{version}", bg=theme.BLACK, fg=theme.GRAY)
                self.side_status.configure(text="BRAVE FECHADO", fg=theme.GRAY)
                self._draw_dot(False)
            self.side_version.configure(text=f"Brave {version}")
            if admin:
                self.admin_label.configure(text="ADMIN", fg=theme.WHITE, highlightbackground=theme.WHITE)
                self.side_admin.configure(text="MODO ADMINISTRADOR", fg=theme.WHITE)
            else:
                self.admin_label.configure(text="MODO USUÁRIO", fg=theme.GRAY, highlightbackground=theme.LINE)
                self.side_admin.configure(text="MODO USUÁRIO", fg=theme.MID)
            if not self._toast_active:
                self._show_last_activity()
        except tk.TclError:
            pass

    def _draw_dot(self, online: bool) -> None:
        c = self.side_dot
        c.delete("all")
        if online:
            c.create_rectangle(2, 2, 8, 8, fill=theme.WHITE, outline="")
        else:
            c.create_rectangle(2, 2, 8, 8, fill=theme.BLACK, outline=theme.GRAY)

    def _on_close(self) -> None:
        self._closed = True
        if self._toast_job:
            try:
                self.root.after_cancel(self._toast_job)
            except tk.TclError:
                pass
        if self._tick_job:
            try:
                self.root.after_cancel(self._tick_job)
            except tk.TclError:
                pass
        try:
            self.root.destroy()
        except tk.TclError:
            pass


# ---------------------------------------------------------------------------
# bootstrap / CLI
# ---------------------------------------------------------------------------
def _apply_font_fallbacks(root: tk.Tk) -> None:
    families = set(tkfont.families(root))
    if theme.FONT_PIXEL not in families:
        theme.FONT_PIXEL = "Consolas"
    if theme.FONT_MONO not in families:
        theme.FONT_MONO = "Consolas"


def _smoke() -> int:
    """Constrói todas as páginas oculto e valida os fluxos críticos sem gravar nada."""
    theme.apply_theme("noir")
    theme.load_pixel_font()
    root = tk.Tk()
    root.withdraw()
    _apply_font_fallbacks(root)
    app = App(root)
    for key in PAGES:
        app.show(key)
        root.update_idletasks()
    # regressão: o botão de fundo do simulador precisa alternar sem KeyError
    sim = app.pages["simulador"]
    start = sim.bg_mode
    for _ in range(3):
        sim._toggle_bg()
    if sim.bg_mode != start:
        raise RuntimeError("Simulador: ciclo de fundo inconsistente")
    # regressão: hero e arte precisam carregar (grade monocromática 1024x575)
    hero = theme.hero_image(320, 120)
    if hero is None or hero.size != (320, 120):
        raise RuntimeError("hero_image falhou ao compor a arte")
    if theme.art_path() is None:
        raise RuntimeError("Arte do tema ausente (assets/pixel_king.webp)")
    for name, grid in theme.ICONS.items():
        if len(grid) != 8 or any(len(line) != 8 for line in grid):
            raise RuntimeError(f"Ícone {name} não é 8x8")
    if len(theme.CROWN_GRID) != 16 or any(len(line) != 16 for line in theme.CROWN_GRID):
        raise RuntimeError("Coroa da marca não é 16x16")
    # regressão: tarefas em thread entregam o resultado na thread da UI (dispatcher)
    box: dict = {}

    def _probe() -> int:
        print("saida-teste")
        return 42

    def _log_write(text: str, tag: str = "ok") -> None:
        box["log"] = box.get("log", "") + text

    services.run_bg(root, _probe, lambda ok, result: box.update(ok=ok, result=result))
    services.run_task(root, type("L", (), {"write": staticmethod(_log_write)})(), _probe, None)
    deadline = time.time() + 3.0
    while time.time() < deadline and (box.get("result") != 42 or "saida-teste" not in box.get("log", "")):
        root.update()
        time.sleep(0.02)
    if box.get("ok") is not True or box.get("result") != 42:
        raise RuntimeError("run_bg não devolveu o resultado na thread da UI")
    if "saida-teste" not in box.get("log", ""):
        raise RuntimeError("run_task não capturou a saída da tarefa")
    # temas: reconstrói a janela em cada paleta sem gravar preferência
    for name in theme.THEME_ORDER:
        if theme.CURRENT_THEME != name:
            app.set_theme(name, persist=False)
        root.update_idletasks()
        if theme.CURRENT_THEME != name:
            raise RuntimeError(f"Tema {name} não foi aplicado")
        for key in PAGES:
            app.show(key)
            root.update_idletasks()
        if theme.hero_image(320, 120) is None or theme.backdrop_image(320, 180) is None:
            raise RuntimeError(f"Imagens do tema {name} falharam")
    if theme.CURRENT_THEME != "noir":
        app.set_theme("noir", persist=False)
    app._on_close()
    print("SMOKE OK")
    return 0


def _selftest() -> int:
    """Valida imports e utilitários puros sem abrir janela nem tocar no Brave."""
    import app.pages  # noqa: F401
    import app.widgets  # noqa: F401
    from tools import common, filters, flags, fundo, noir, patch, repair, snapshot, tweaks  # noqa: F401
    art = theme.art_path()
    if art is None or not art.is_file():
        raise RuntimeError("Arte do tema ausente")
    # exercita o pipeline de imagem (cache + cover + estilização)
    base = theme.load_art()
    if base is None:
        raise RuntimeError("Falha ao carregar arte do tema")
    small = theme.fit_cover(base, 320, 180)
    if small.size != (320, 180):
        raise RuntimeError("fit_cover devolveu tamanho errado")
    theme.stylize_background(small, pixel=4, brightness=0.5)
    theme.backdrop_image(320, 180)
    hero = theme.hero_image(320, 120)
    if hero is None or hero.size != (320, 120):
        raise RuntimeError("hero_image falhou")
    # todas as paletas precisam existir e gerar imagens nos três temas
    for name in theme.THEME_ORDER:
        theme.apply_theme(name)
        missing = [key for key in theme.THEMES[name] if not hasattr(theme, key)]
        if missing:
            raise RuntimeError(f"Tema {name} sem tokens: {missing}")
        for fn, size in ((theme.backdrop_image, (320, 180)), (theme.hero_image, (320, 120))):
            img = fn(*size)
            if img is None or img.size != size:
                raise RuntimeError(f"Tema {name}: {fn.__name__} falhou")
    theme.apply_theme("noir")
    # comum: caminhos e formatação
    if not isinstance(common.ROOT, Path) or not common.format_bytes(2048).endswith("KB"):
        raise RuntimeError("tools.common com problema")
    print("SELFTEST OK")
    return 0


def _capture_client(root: tk.Tk):
    """Captura só a área cliente da janela via PrintWindow (não pega o desktop)."""
    import ctypes
    from ctypes import wintypes
    from PIL import Image

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [
            ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
            ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD),
            ("biCompression", wintypes.DWORD), ("biSizeImage", wintypes.DWORD),
            ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
            ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD),
        ]

    class BITMAPINFO(ctypes.Structure):
        _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]

    user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
    hwnd = root.winfo_id()
    rect = wintypes.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    w, h = int(rect.right - rect.left), int(rect.bottom - rect.top)
    if w < 10 or h < 10:
        raise RuntimeError("janela pequena demais para captura")
    hdc = user32.GetWindowDC(hwnd)
    mem = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(mem, bmp)
    try:
        ok = user32.PrintWindow(hwnd, mem, 2)  # PW_RENDERFULLCONTENT
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = w
        bmi.bmiHeader.biHeight = -h
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = 0
        buf = ctypes.create_string_buffer(w * h * 4)
        got = gdi32.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(bmi), 0)
        if not ok or got == 0:
            raise RuntimeError("PrintWindow não conseguiu capturar a janela")
        img = Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1).copy()
    finally:
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(mem)
        user32.ReleaseDC(hwnd, hdc)
    return img


def _looks_like_app(img) -> bool:
    """Evita salvar uma captura vazia ou do desktop; no NOIR também exige paleta sem cor."""
    from PIL import ImageChops
    colors = img.getcolors(1_000_000) or []
    if len(colors) <= 8:  # não é uma tela toda preta/vazia
        return False
    if not theme.MONO:
        return True
    r, g, b = img.split()
    d = ImageChops.lighter(ImageChops.difference(r, g), ImageChops.difference(g, b))
    hist = d.histogram()
    colored = sum(hist[8:])
    total = max(1, img.width * img.height)
    # texto do Windows tem antialiasing subpixel (~2–3% de pixels coloridos);
    # uma foto do desktop teria muito mais cor que isso.
    return colored / total <= 0.10


def _capture(root: tk.Tk, path: str) -> None:
    """Aguarda o Tk pintar e salva um print fiel da área do app (para documentação)."""
    root.update_idletasks()
    root.update()
    deadline = time.time() + 0.7
    while time.time() < deadline:
        try:
            root.update_idletasks()
            root.update()
        except tk.TclError:
            break
        time.sleep(0.03)
    img = _capture_client(root)
    if not _looks_like_app(img):
        raise RuntimeError("a captura não parece ser da interface do app")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    img.save(target)
    print(f"screenshot: {path} ({img.width}x{img.height})")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="Brave Manager")
    parser.add_argument("--page", default="home", choices=list(PAGES))
    parser.add_argument("--theme", default=None, choices=list(theme.THEME_ORDER),
                        help="tema da interface (padrão: o último salvo; NOIR na primeira vez)")
    parser.add_argument("--screenshot", help=argparse.SUPPRESS)
    parser.add_argument("--size", default="1240x800", help=argparse.SUPPRESS)
    parser.add_argument("--selftest", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--smoke", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    if args.smoke:
        return _smoke()
    if args.selftest:
        return _selftest()

    theme.apply_theme(args.theme or theme.saved_theme())
    theme.load_pixel_font()
    root = tk.Tk()
    _apply_font_fallbacks(root)
    try:
        width, height = (int(v) for v in args.size.lower().split("x", 1))
        root.geometry(f"{width}x{height}")
    except Exception:
        pass
    app = App(root)
    app.show(args.page)

    if args.screenshot:
        root.update_idletasks()
        root.deiconify()
        try:
            _capture(root, args.screenshot)
        except Exception as e:  # noqa: BLE001
            print(f"ERRO ao capturar screenshot: {e}", file=sys.stderr)
            app._on_close()
            return 1
        app._on_close()
        return 0

    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
