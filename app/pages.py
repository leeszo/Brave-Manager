# -*- coding: utf-8 -*-
"""Páginas do aplicativo Brave Manager."""
from __future__ import annotations

import argparse
import sys
import time
import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path
from tkinter import filedialog

from . import services, theme
from .widgets import (Note, PixelButton, PixelCheck, PixelLog, PixelOption, PixelPanel,
                      ScrollFrame, StatCard, ask_confirm, mlabel, plabel)

ROOT = services.ROOT

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import fundo as bfa  # noqa: E402
from tools import patch as patcher  # noqa: E402
from tools import activity  # noqa: E402
from tools import common  # noqa: E402
from tools import filters as filters_mod  # noqa: E402
from tools import flags as flags_mod  # noqa: E402
from tools import noir as noir_mod  # noqa: E402
from tools import repair as repair_mod  # noqa: E402
from tools import snapshot  # noqa: E402
from tools import tweaks as tweaks_mod  # noqa: E402

BACKUPS = ROOT / "backups"

MODE_LABELS = {"patched": "PATCH APLICADO", "original": "ORIGINAL", "unknown": "NÃO SUPORTADO"}

# Um único PhotoImage por tema/tamanho: todas as páginas compartilham o mesmo fundo.
_BACKDROP_PHOTOS: dict[tuple[str, int, int], object] = {}


def _backdrop_photo(w: int, h: int):
    key = (theme.CURRENT_THEME, w, h)
    photo = _BACKDROP_PHOTOS.get(key)
    if photo is not None:
        return photo
    try:
        from PIL import ImageTk
        img = theme.backdrop_image(w, h)
        if img is None:
            return None
        photo = ImageTk.PhotoImage(img)
    except Exception:
        return None
    if len(_BACKDROP_PHOTOS) >= 4:
        _BACKDROP_PHOTOS.clear()
    _BACKDROP_PHOTOS[key] = photo
    return photo


# ---------------------------------------------------------------------------
# utilidades de layout
# ---------------------------------------------------------------------------
def pentry(parent, variable, width: int = 18) -> tk.Entry:
    return tk.Entry(
        parent, textvariable=variable, width=width, bg=theme.BLACK, fg=theme.WHITE,
        insertbackground=theme.WHITE, font=theme.font_mono(10), relief="flat",
        highlightbackground=theme.LINE, highlightcolor=theme.WHITE, highlightthickness=1,
        insertwidth=2, selectbackground=theme.WHITE, selectforeground=theme.BLACK,
    )


def field_label(parent, text: str) -> tk.Label:
    return plabel(parent, text, size=6, fg=theme.GRAY, bg=theme.BLACK, anchor="w")


def small_label(parent, text: str, fg: str | None = None) -> tk.Label:
    return mlabel(parent, text, size=9, fg=theme.GRAY if fg is None else fg, bg=theme.BLACK, anchor="w")


def divider(parent) -> tk.Frame:
    return tk.Frame(parent, bg=theme.LINE, height=1)


def badge(parent, text: str, active: bool = True) -> tk.Label:
    if active:
        return plabel(parent, text, size=6, fg=theme.BLACK, bg=theme.WHITE, padx=9, pady=5)
    return plabel(parent, text, size=6, fg=theme.GRAY, bg=theme.BLACK, padx=9, pady=5,
                  highlightbackground=theme.LINE, highlightthickness=1)


# ===========================================================================
# BASE
# ===========================================================================
class Page(tk.Frame):
    title = "PÁGINA"
    subtitle = ""
    icon = "home"

    def __init__(self, parent, app):
        super().__init__(parent, bg=theme.BLACK)
        self.app = app
        self.log: PixelLog | None = None
        self._built = False
        self._bg_photo = None
        self._bg = tk.Canvas(self, bg=theme.BLACK, highlightthickness=0, bd=0)
        self._bg.place(x=0, y=0, relwidth=1, relheight=1)
        self._bg.bind("<Configure>", lambda e: self._draw_backdrop())
        self.build()
        self._built = True

    # ---------------------------------------------------------------- fundo
    def _draw_backdrop(self) -> None:
        c = self._bg
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 40 or h < 40:
            return
        c.create_rectangle(0, 0, w, h, fill=theme.BLACK, outline="")
        photo = _backdrop_photo(w, h)
        if photo is not None:
            self._bg_photo = photo
            c.create_image(0, 0, anchor="nw", image=photo)

    # ---------------------------------------------------------------- base
    def build(self) -> None:  # pragma: no cover - sobrescrito
        raise NotImplementedError

    def refresh(self) -> None:
        pass

    def header(self, parent=None) -> tk.Frame:
        parent = parent or self
        head = tk.Frame(parent, bg=theme.BLACK)
        head.pack(fill="x", pady=(0, 8))
        top = tk.Frame(head, bg=theme.BLACK)
        top.pack(fill="x")
        icon = tk.Canvas(top, width=34, height=34, bg=theme.ACCENT, highlightthickness=0, bd=0)
        icon.pack(side="left", padx=(0, 10), pady=1)
        theme.draw_icon(icon, 9, 9, theme.ICONS.get(self.icon, theme.ICONS["home"]),
                        color=theme.ACCENT_FG, scale=2)
        titles = tk.Frame(top, bg=theme.BLACK)
        titles.pack(side="left", fill="x", expand=True)
        plabel(titles, self.title, size=12, fg=theme.WHITE, bg=theme.BLACK).pack(anchor="w")
        if self.subtitle:
            mlabel(titles, self.subtitle, size=9, fg=theme.GRAY, bg=theme.BLACK).pack(
                anchor="w", pady=(3, 0))
        tag = tk.Frame(top, bg=theme.BLACK)
        tag.pack(side="right", anchor="n", pady=(2, 0))
        plabel(tag, theme.CURRENT_LABEL, size=5, fg=theme.ACCENT_FG, bg=theme.ACCENT,
               padx=6, pady=3).pack(side="left")
        mlabel(tag, f"v{theme.VERSION}", size=8, fg=theme.GRAY, bg=theme.BLACK).pack(
            side="left", padx=(6, 0))
        line = tk.Canvas(head, height=3, bg=theme.BLACK, highlightthickness=0, bd=0)
        line.pack(fill="x", pady=(6, 0))
        line.bind("<Configure>", lambda e, c=line: self._dither_line(c))
        return head

    @staticmethod
    def _dither_line(canvas: tk.Canvas) -> None:
        canvas.delete("all")
        w = canvas.winfo_width()
        for x in range(0, w, 4):
            color = theme.ACCENT if (x // 4) % 6 == 0 else theme.LINE
            canvas.create_rectangle(x, 0, x + 2, 2, fill=color, outline="")

    def log_box(self, parent=None, height: int = 9) -> PixelLog:
        parent = parent or self
        self.log = PixelLog(parent, height=height)
        self.log.pack(fill="both", expand=True, pady=(12, 0))
        return self.log

    def action_row(self, parent=None) -> tk.Frame:
        row = tk.Frame(parent or self, bg=theme.BLACK)
        row.pack(fill="x", pady=(12, 0))
        return row

    def run(self, fn, done=None, label: str | None = None) -> None:
        if self.log is None:
            raise RuntimeError("página sem log")
        self.log.write("» executando...\n", "dim")
        services.run_task(self.winfo_toplevel(), self.log, fn, done, label=label or self.title)


# ===========================================================================
# HOME
# ===========================================================================
class HomePage(Page):
    title = "HOME"
    subtitle = "visão geral do Brave no Windows · tweaks, fundo, patch e backups"
    icon = "home"

    ACTIONS = [
        ("ABRIR BRAVE", "_open_brave", "bolt"),
        ("FECHAR BRAVE", "_close_brave", "power"),
        ("FUNDO ANIMADO", "page:fundo", "image"),
        ("PATCH NATIVO", "page:patch", "shield"),
        ("TWEAKS", "page:tweaks", "sliders"),
        ("FLAGS", "page:flags", "flag"),
        ("TEMA NOIR", "page:noir", "moon"),
        ("SIMULADOR", "page:simulador", "monitor"),
        ("DIAGNÓSTICO", "page:doctor", "wrench"),
        ("BACKUPS", "page:backups", "disk"),
    ]

    def build(self) -> None:
        self._hero_photo = None
        self._hero_busy = False
        self.hero = tk.Canvas(self, height=116, bg=theme.BLACK, highlightthickness=0, bd=0)
        self.hero.pack(fill="x", pady=(0, 10))
        self.hero.bind("<Configure>", lambda e: self._draw_hero())

        # ------------------------------------------------------ cartões de status
        stats = tk.Frame(self, bg=theme.BLACK)
        stats.pack(fill="x")
        for col in range(3):
            stats.grid_columnconfigure(col, weight=1, uniform="stat")
        specs = [
            ("brave", "BRAVE", "navegador detectado", "bolt"),
            ("status", "STATUS", "processo agora", "power"),
            ("profile", "PERFIL", "perfil padrão", "folder"),
            ("backgrounds", "FUNDOS", "personalizados na lista", "image"),
            ("theme", "TEMA NOIR", "preto puro no Brave", "moon"),
            ("admin", "PERMISSÃO", "elevação do app", "lock"),
        ]
        self.cards: dict[str, StatCard] = {}
        for i, (key, label, hint, icon) in enumerate(specs):
            card = StatCard(stats, icon=icon, label=label, hint=hint, padding=8)
            card.grid(row=i // 3, column=i % 3, sticky="nsew",
                      padx=(0 if i % 3 == 0 else 6, 0), pady=(0, 6 if i < 3 else 0))
            self.cards[key] = card

        # ------------------------------------------------------------ ações + ajuda
        bottom = tk.Frame(self, bg=theme.BLACK)
        bottom.pack(fill="both", expand=True, pady=(12, 0))
        bottom.grid_columnconfigure(0, weight=1)
        bottom.grid_columnconfigure(1, weight=0, minsize=336)
        bottom.grid_rowconfigure(0, weight=1)

        quick = PixelPanel(bottom, title="ações rápidas", icon="bolt", tag="10 atalhos")
        quick.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        grid = tk.Frame(quick.body, bg=theme.BLACK)
        grid.pack(fill="both", expand=True)
        for col in range(2):
            grid.grid_columnconfigure(col, weight=1, uniform="homebtn")
        for r in range(5):
            grid.grid_rowconfigure(r, weight=1, uniform="homerow")
        for idx, (text, target, icon) in enumerate(self.ACTIONS):
            if target == "_open_brave":
                cmd = self._open_brave
            elif target == "_close_brave":
                cmd = self._close_brave
            else:
                key = target.split(":", 1)[1]
                cmd = (lambda k=key: self.app.show(k))
            btn = PixelButton(grid, text, command=cmd, variant="outline", height=30,
                              width=210, font_size=7, icon=icon)
            btn.grid(row=idx // 2, column=idx % 2, sticky="nsew",
                     padx=(0 if idx % 2 == 0 else 6, 0), pady=(0, 5 if idx // 2 < 4 else 0))
        small_label(quick.body,
                    "ABRIR/FECHAR controlam o processo · os demais abrem o módulo.",
                    theme.MID).pack(anchor="w", pady=(8, 0))

        about = PixelPanel(bottom, title="como funciona", icon="info", tag="GUIA")
        about.grid(row=0, column=1, sticky="nsew")
        steps = [
            ("01", "Escolha o módulo na barra lateral ou pelos atalhos."),
            ("02", "Leia a nota e os detalhes antes de aplicar."),
            ("03", "Toda alteração gera backup em backups/."),
            ("04", "Use RESTAURAR / REVERTER para desfazer."),
        ]
        steps_box = tk.Frame(about.body, bg=theme.BLACK)
        steps_box.pack(fill="both", expand=True)
        for i, (num, text) in enumerate(steps):
            steps_box.grid_rowconfigure(i, weight=1)
            row = tk.Frame(steps_box, bg=theme.BLACK)
            row.grid(row=i, column=0, sticky="w")
            plabel(row, num, size=6, fg=theme.ACCENT_FG, bg=theme.ACCENT, padx=5, pady=4).pack(
                side="left", padx=(0, 10))
            mlabel(row, text, size=9, fg=theme.SOFT, bg=theme.BLACK, justify="left",
                   wraplength=238, anchor="w").pack(side="left")
        tk.Frame(about.body, bg=theme.LINE, height=1).pack(fill="x", pady=(2, 8))
        mlabel(about.body,
               "Atualizações do Brave podem desfazer patch e tema.\n"
               "Reaplique depois de atualizar. F5 relê o estado.",
               size=9, fg=theme.GRAY, bg=theme.BLACK, justify="left", anchor="w").pack(anchor="w")
        self.refresh()

    # ------------------------------------------------------------------ hero
    def _draw_hero(self) -> None:
        c = self.hero
        c.delete("all")
        w = c.winfo_width()
        h = int(float(c["height"]))
        if w < 80:
            w = 900
        try:
            from PIL import ImageTk
            img = theme.hero_image(w, h)
            if img is not None:
                self._hero_photo = ImageTk.PhotoImage(img)
                c.create_image(0, 0, anchor="nw", image=self._hero_photo)
            else:
                c.create_rectangle(0, 0, w, h, fill=theme.NEAR, outline="")
        except Exception:
            c.create_rectangle(0, 0, w, h, fill=theme.NEAR, outline="")
        # faixas pretas para leitura sobre o blur
        c.create_rectangle(0, 0, min(w, 560), h, fill=theme.BLACK, stipple="gray75", outline="")
        c.create_rectangle(0, 0, min(w, 360), h, fill=theme.BLACK, stipple="gray50", outline="")
        c.create_rectangle(0, 0, min(w, 200), h, fill=theme.BLACK, outline="")
        for x in range(14, min(w - 14, 560), 6):
            c.create_rectangle(x, h - 7, x + 2, h - 5, fill=theme.DIM, outline="")
        theme.pixel_border(c, 1, 1, w - 1, h - 1, color=theme.WHITE, w=2, notch=5)

        x = 20
        c.create_text(x, 17, text=f"PAINEL  ·  WINDOWS  ·  v{theme.VERSION}", anchor="w",
                      font=theme.font_mono(9), fill=theme.GRAY)
        c.create_text(x, 45, text="PAINEL DO BRAVE", anchor="w",
                      font=theme.font_pixel(13), fill=theme.WHITE)
        c.create_text(x, 70, text="Fundo animado, patch, tweaks, flags, temas e backups.",
                      anchor="w", font=theme.font_mono(9), fill=theme.SOFT)
        # etiquetas
        bx = x
        chip_font = tkfont.Font(family=theme.FONT_PIXEL, size=5)
        for idx, label in enumerate(("BACKUP", "REVERSÍVEL", "OFFLINE")):
            tw = chip_font.measure(label) + 16
            if idx == 0:
                c.create_rectangle(bx, 86, bx + tw, 103, fill=theme.ACCENT, outline=theme.ACCENT)
                c.create_text(bx + tw // 2, 95, text=label, font=theme.font_pixel(5),
                              fill=theme.ACCENT_FG)
            else:
                c.create_rectangle(bx, 86, bx + tw, 103, fill=theme.BLACK, outline=theme.DIM)
                c.create_text(bx + tw // 2, 95, text=label, font=theme.font_pixel(5),
                              fill=theme.GRAY)
            bx += tw + 7
        # etiqueta da arte
        art = theme.art_path()
        if art is not None and art.name.lower() == "pixel_king.webp":
            art_label = "THE PIXEL KING  ·  ART"
        elif art is not None:
            art_label = art.stem.replace("_", " ").replace("-", " ").upper() + "  ·  ART"
        else:
            art_label = "ARTE"
        c.create_text(w - 14, 12, text=art_label, anchor="ne",
                      font=theme.font_mono(9), fill=theme.SOFT)

    # ------------------------------------------------------------------ ações
    def _open_brave(self) -> None:
        try:
            common.open_brave()
            self.app.toast("Abrindo o Brave…")
            self.after(1800, self.refresh)
        except Exception as e:  # noqa: BLE001
            self.app.toast(f"Não foi possível abrir o Brave: {e}")

    def _close_brave(self) -> None:
        if not common.brave_is_running():
            self.app.toast("O Brave já está fechado.")
            return
        if not ask_confirm(self.winfo_toplevel(), "Fechar Brave",
                           "Fechar todas as janelas do Brave agora?\n"
                           "Alterações pendentes em abas abertas serão perdidas."):
            return

        def work() -> bool:
            return common.close_brave()

        def done(ok: bool, result) -> None:
            if ok and result:
                self.app.toast("Brave fechado.")
            elif ok:
                self.app.toast("Não foi possível fechar o Brave.")
            else:
                self.app.toast(f"Erro ao fechar o Brave: {result}")
            self.refresh()

        services.run_bg(self.winfo_toplevel(), work, done)

    # ------------------------------------------------------------------ estado
    def refresh(self) -> None:
        if not self.winfo_exists():
            return
        self.cards["admin"].set(
            "ADMIN" if services.is_admin() else "USUÁRIO",
            "modo administrador" if services.is_admin() else "modo usuário",
            active=services.is_admin())
        profile_text, profile_hint = "?", "perfil padrão"
        count_text, theme_text, theme_hint = "0", "PADRÃO", "modo padrão do Brave"
        try:
            profile = common.default_profile()
            name = common.profile_name(profile)
            prefs_path = profile / "Preferences"
            prefs = common.load_json(prefs_path) if prefs_path.is_file() else {}
            ntp = common.deep_get(prefs, "brave.new_tab_page", {}) or {}
            count = len(ntp.get("custom_background_image_list") or [])
            darker = bool(common.deep_get(prefs, "brave.darker_mode", False))
            profile_text = name
            profile_hint = f"pasta {profile.name}"
            count_text = str(count)
            theme_text = "ATIVO" if darker else "PADRÃO"
            theme_hint = "preto puro ativo" if darker else "modo padrão do Brave"
        except Exception as e:  # noqa: BLE001
            profile_hint = f"erro: {e}"
        self.cards["profile"].set(profile_text, profile_hint)
        self.cards["backgrounds"].set(count_text, "personalizados na lista")
        self.cards["theme"].set(theme_text, theme_hint, active=theme_text == "ATIVO")
        # status do Brave em segundo plano (tasklist pode levar ~200ms)
        if self._hero_busy:
            return
        self._hero_busy = True

        def probe():
            return services.brave_running(), services.brave_version()

        def done(ok: bool, result) -> None:
            self._hero_busy = False
            if not ok or not self.winfo_exists():
                return
            running, version = result
            self.cards["brave"].set(version, "instalado" if version != "?" else "não encontrado",
                                    active=version != "?")
            self.cards["status"].set(
                "ABERTO" if running else "FECHADO",
                "processo em execução" if running else "processo encerrado",
                active=running)

        services.run_bg(self.winfo_toplevel(), probe, done)


# ===========================================================================
# FUNDO ANIMADO
# ===========================================================================
class FundoPage(Page):
    title = "FUNDO ANIMADO"
    subtitle = "GIF, WebP, APNG e vídeo na Nova Guia · aprimoramento até 2560 px"
    icon = "image"

    def build(self) -> None:
        self.header()
        self.profiles: list[dict] = []
        self.profile_var = tk.StringVar()
        self.file_var = tk.StringVar()
        self.enhance_var = tk.BooleanVar(value=True)
        self.target_var = tk.StringVar(value="2560")
        self.quality_var = tk.StringVar(value="90")
        self.width_var = tk.StringVar(value="0")
        self.fps_var = tk.StringVar(value="0")
        self.duration_var = tk.StringVar(value="0")
        self.remove_var = tk.StringVar()

        # ---------------------------------------------------------------- origem
        origin = PixelPanel(self, title="origem do arquivo", icon="folder", tag="PASSO 1", padding=10)
        origin.pack(fill="x")
        row = tk.Frame(origin.body, bg=theme.BLACK)
        row.pack(fill="x", pady=(0, 2))
        head = tk.Frame(row, bg=theme.BLACK)
        head.pack(fill="x", pady=(0, 2))
        field_label(head, "PERFIL").pack(side="left")
        self.profile_summary = mlabel(head, "", size=9, fg=theme.GRAY, bg=theme.BLACK,
                                      anchor="e", justify="right")
        self.profile_summary.pack(side="right")
        line = tk.Frame(row, bg=theme.BLACK)
        line.pack(fill="x")
        self.profile_option = PixelOption(line, [], self.profile_var, width=46)
        self.profile_option.pack(side="left", fill="x", expand=True)

        row = tk.Frame(origin.body, bg=theme.BLACK)
        row.pack(fill="x", pady=(6, 0))
        field_label(row, "ARQUIVO (GIF · WEBP · APNG · VÍDEO)").pack(anchor="w", pady=(0, 2))
        line = tk.Frame(row, bg=theme.BLACK)
        line.pack(fill="x")
        pentry(line, self.file_var, width=16).pack(side="left", fill="x", expand=True, ipady=3)
        PixelButton(line, "PROCURAR", command=self._pick, width=140, height=30,
                    font_size=7, icon="search").pack(side="left", padx=(8, 0))

        # -------------------------------------------------------------- qualidade
        opts = PixelPanel(self, title="qualidade e conversão", icon="sliders", tag="PASSO 2", padding=10)
        opts.pack(fill="x", pady=(8, 0))
        PixelCheck(opts.body, "aprimorar GIF pequeno (Lanczos + nitidez → WebP animado)",
                   self.enhance_var).pack(anchor="w", pady=(0, 4))
        params = tk.Frame(opts.body, bg=theme.BLACK)
        params.pack(fill="x")
        for label, var, hint in (
            ("ALVO (PX)", self.target_var, "largura final"),
            ("QUALIDADE", self.quality_var, "WebP 0–100"),
            ("LARGURA", self.width_var, "vídeo · 0 = original"),
            ("FPS", self.fps_var, "vídeo · 0 = original"),
            ("DURAÇÃO (S)", self.duration_var, "vídeo · 0 = tudo"),
        ):
            cell = tk.Frame(params, bg=theme.BLACK)
            cell.pack(side="left", padx=(0, 14))
            field_label(cell, label).pack(anchor="w", pady=(0, 2))
            pentry(cell, var, width=7).pack(anchor="w", ipady=2)
            small_label(cell, hint, theme.MID).pack(anchor="w", pady=(2, 0))
        Note(opts.body,
             "ALVO = largura final do GIF em px · QUALIDADE = WebP 0–100 · vídeo: LARGURA / FPS / DURAÇÃO "
             "(0 = original). APRIMORAR converte GIF pequeno em WebP animado; desmarcado copia o original."
             ).pack(anchor="w", fill="x", pady=(6, 0))

        # ----------------------------------------------------------------- ações
        row = self.action_row()
        for text, cmd, variant, w, icon in (
            ("ADICIONAR", self._add, "solid", 132, "plus"),
            ("SUBSTITUIR", self._replace, "outline", 132, "refresh"),
            ("LISTAR", self._list, "outline", 118, "list"),
            ("REMOVER", self._remove, "outline", 124, "trash"),
        ):
            PixelButton(row, text, command=cmd, variant=variant, width=w,
                        height=32, font_size=7, icon=icon).pack(side="left", padx=(0, 8))
        field_label(row, "NOME DO FUNDO").pack(side="left", padx=(4, 4))
        pentry(row, self.remove_var, width=18).pack(side="left", fill="x", expand=True, ipady=3)
        Note(self,
             "ADICIONAR e REMOVER exigem o Brave fechado · SUBSTITUIR funciona com o Brave aberto · LISTAR só lê."
             ).pack(anchor="w", fill="x", pady=(8, 0))

        self.log_box(height=4)
        self._loaded = False
        self.refresh()

    # ---------------------------------------------------------------- estado
    @staticmethod
    def _profile_label(p: dict) -> str:
        return f"{p['dir']} · {p['name']}"

    def refresh(self) -> None:
        if not self.winfo_exists():
            return
        try:
            profiles = bfa.list_profiles(bfa.brave_user_data_dir())
            self.profiles = profiles
            values = [self._profile_label(p) for p in profiles]
            self.profile_option.set_values(values)
            if values and self.profile_var.get() not in values:
                self.profile_var.set(values[0])
            self._update_profile_summary()
        except Exception as e:  # noqa: BLE001
            self.profiles = []
            self.profile_option.set_values([])
            self.profile_var.set("")
            self.profile_summary.configure(text=f"Erro ao ler perfis: {e}")

    def _selected_profile(self) -> dict | None:
        key = self.profile_var.get()
        for p in getattr(self, "profiles", []):
            if self._profile_label(p) == key:
                return p
        if not getattr(self, "profiles", []):
            return None
        try:
            return bfa.select_profile(self.profiles, None)
        except Exception:
            return None

    def _update_profile_summary(self) -> None:
        p = self._selected_profile()
        if not p:
            self.profile_summary.configure(text="Nenhum perfil do Brave encontrado.")
            return
        try:
            st = bfa.read_ntp_state(p)
            if st.get("error"):
                text = f"{p['name']} · {st['error']}"
            else:
                count = len(st.get("list") or [])
                selected = st.get("selected") or "nenhum"
                if st.get("type") == "custom_image" and selected and selected != "nenhum":
                    missing = "" if (st["sanitized_dir"] / selected).is_file() else " (arquivo ausente)"
                    text = f"{count} fundo(s) na lista · selecionado: {selected}{missing}"
                else:
                    text = f"{count} fundo(s) na lista · nenhum fundo personalizado selecionado"
            self.profile_summary.configure(text=text)
        except Exception as e:  # noqa: BLE001
            self.profile_summary.configure(text=f"Não foi possível ler o perfil: {e}")

    def _profile(self) -> dict:
        p = self._selected_profile()
        if p is None:
            raise common.BraveError("Nenhum perfil do Brave encontrado (veja se o Brave está instalado).")
        return p

    def _args(self) -> argparse.Namespace:
        def as_int(var, default):
            try:
                return int(var.get())
            except ValueError:
                return default

        try:
            duration = float(self.duration_var.get())
        except ValueError:
            duration = 0.0
        return argparse.Namespace(
            width=as_int(self.width_var, 0), fps=as_int(self.fps_var, 0),
            quality=as_int(self.quality_var, 90), duration=duration,
            enhance=self.enhance_var.get(), target_width=as_int(self.target_var, 2560),
        )

    def _pick(self) -> None:
        path = filedialog.askopenfilename(
            title="Escolha um GIF, WebP, APNG ou vídeo",
            filetypes=[("Animados e vídeos", "*.gif *.webp *.png *.apng *.mp4 *.webm *.mkv *.mov *.avi"),
                       ("Todos os arquivos", "*.*")],
        )
        if path:
            self.file_var.set(path)

    def _ensure_file(self) -> Path | None:
        raw = self.file_var.get().strip()
        path = Path(raw) if raw else None
        if not raw or path is None or not path.is_file():
            self.app.toast("Escolha um arquivo válido primeiro.")
            return None
        return path

    def _confirm_close(self, why: str) -> bool:
        if not common.brave_is_running():
            return True
        if not ask_confirm(self.winfo_toplevel(), "Fechar Brave",
                           f"{why} O Brave precisa estar fechado. Fechar agora?"):
            return False
        return common.close_brave()

    # ----------------------------------------------------------------- ações
    def _add(self) -> None:
        src = self._ensure_file()
        if not src:
            return
        if not self._confirm_close("Para adicionar um novo fundo,"):
            if common.brave_is_running():
                self.app.toast("O Brave continua aberto; nada foi alterado.")
            return
        try:
            profile = self._profile()
        except Exception as e:  # noqa: BLE001
            self.app.toast(str(e))
            return
        args = self._args()

        def work() -> None:
            asset = bfa.prepare_asset(src, args)
            try:
                res = bfa.install_add(profile, asset, BACKUPS)
                print(f"\nAdicionado: {res['name']}\nArquivo: {res['file']}\nBackup: {res['backup']}")
                print("Abra o Brave > Nova Guia para ver o fundo animado.")
            finally:
                if asset.get("cleanup"):
                    import shutil
                    shutil.rmtree(asset["cleanup"], ignore_errors=True)

        self.run(work, lambda ok: self.refresh() if ok else None, label=f"Fundo: adicionar {src.name}")

    def _replace(self) -> None:
        src = self._ensure_file()
        if not src:
            return
        try:
            profile = self._profile()
        except Exception as e:  # noqa: BLE001
            self.app.toast(str(e))
            return
        args = self._args()

        def work() -> None:
            asset = bfa.prepare_asset(src, args)
            try:
                res = bfa.install_replace(profile, asset, BACKUPS)
                print(f"\nSubstituído: {res['name']}\nBackup: {res['backup']}")
                print("Dê Ctrl+R na Nova Guia para ver o resultado.")
            finally:
                if asset.get("cleanup"):
                    import shutil
                    shutil.rmtree(asset["cleanup"], ignore_errors=True)

        self.run(work, lambda ok: self.refresh() if ok else None, label=f"Fundo: substituir por {src.name}")

    def _list(self) -> None:
        self.run(lambda: bfa.print_profiles_and_backgrounds(bfa.list_profiles(bfa.brave_user_data_dir())),
                 label="Fundo: listar")

    def _remove(self) -> None:
        name = self.remove_var.get().strip()
        if not name:
            self.app.toast("Digite o nome do fundo para remover.")
            return
        if not self._confirm_close("Para remover um fundo,"):
            if common.brave_is_running():
                self.app.toast("O Brave continua aberto; nada foi alterado.")
            return
        try:
            profile = self._profile()
        except Exception as e:  # noqa: BLE001
            self.app.toast(str(e))
            return
        self.run(lambda: bfa.remove_background(profile, name, BACKUPS),
                 lambda ok: self.refresh() if ok else None, label=f"Fundo: remover {name}")


# ===========================================================================
# PATCH NATIVO
# ===========================================================================
class PatchPage(Page):
    title = "PATCH NATIVO"
    subtitle = "GIF animado direto no upload do Brave · chrome.dll validado por SHA-256"
    icon = "shield"

    def build(self) -> None:
        self.header()
        panel = PixelPanel(self, title="estado do chrome.dll", icon="shield", tag="SHA-256")
        panel.pack(fill="x")
        row = tk.Frame(panel.body, bg=theme.BLACK)
        row.pack(fill="x")
        self.state_badge = plabel(row, "AGUARDANDO", size=7, fg=theme.GRAY, bg=theme.BLACK,
                                  padx=12, pady=7, highlightbackground=theme.LINE, highlightthickness=1)
        self.state_badge.pack(side="left")
        self.state_hint = mlabel(row, "clique em VERIFICAR para ler o arquivo", size=9,
                                 fg=theme.GRAY, bg=theme.BLACK)
        self.state_hint.pack(side="left", padx=(12, 0))
        self.path_label = mlabel(panel.body, "…", size=9, fg=theme.GRAY, bg=theme.BLACK,
                                 wraplength=720, justify="left", anchor="w")
        self.path_label.pack(anchor="w", pady=(10, 0))

        row = self.action_row()
        PixelButton(row, "VERIFICAR", command=self._check, width=140, height=34,
                    font_size=7, icon="search").pack(side="left", padx=(0, 8))
        PixelButton(row, "APLICAR", command=self._apply, variant="solid", width=140,
                    height=34, font_size=7, icon="bolt").pack(side="left", padx=(0, 8))
        PixelButton(row, "RESTAURAR", command=self._restore, width=150, height=34,
                    font_size=7, icon="refresh").pack(side="left", padx=(0, 8))
        PixelButton(row, "RODAR COMO ADMIN", command=self._admin, width=222, height=34,
                    font_size=7, icon="lock").pack(side="left")

        Note(
            self, "VERIFICAR lê o chrome.dll sem alterar nada · APLICAR/RESTAURAR exigem Brave fechado e administrador.\n"
            "O patch só é aplicado na build 159.1.101.67 (conferida por SHA-256); em outra versão o app recusa.\n"
            "Atualizações do Brave substituem o chrome.dll e desfazem o patch: aplique de novo depois de atualizar."
        ).pack(anchor="w", fill="x", pady=(12, 0))
        self.log_box(height=8)
        self._loaded = False

    def refresh(self) -> None:
        if not self._loaded:
            self._loaded = True
            self._check()

    def _check(self) -> None:
        result: dict = {}

        def work() -> None:
            dll, version = patcher.find_chrome_dll(None)
            cls = patcher.classify(dll.read_bytes())
            if cls["state"] not in MODE_LABELS:
                cls = {**cls, "state": "unknown"}
            result.update(dll=dll, version=version, state=cls["state"], reason=cls.get("reason"))
            print(f"chrome.dll: {MODE_LABELS[cls['state']]}\nVersão: {version}\nArquivo: {dll}\n"
                  f"Tamanho: {dll.stat().st_size} bytes")
            if cls.get("reason"):
                print(f"Motivo: {cls['reason']}")

        def done(ok: bool) -> None:
            if not ok or not result or not self.winfo_exists():
                return
            state = result["state"]
            text = MODE_LABELS[state]
            if state == "patched":
                self.state_badge.configure(text=text, fg=theme.BLACK, bg=theme.WHITE,
                                           highlightbackground=theme.WHITE)
                self.state_hint.configure(text="o Brave já aceita GIF/WebP/APNG animados no upload nativo")
            elif state == "original":
                self.state_badge.configure(text=text, fg=theme.WHITE, bg=theme.BLACK,
                                           highlightbackground=theme.WHITE)
                self.state_hint.configure(text="arquivo original; use APLICAR para habilitar o patch")
            else:
                self.state_badge.configure(text=text, fg=theme.GRAY, bg=theme.BLACK,
                                           highlightbackground=theme.LINE)
                self.state_hint.configure(text="build não suportada ou chrome.dll desconhecido")
            extra = f"  ·  motivo: {result['reason']}" if result.get("reason") else ""
            self.path_label.configure(text=f"{result['dll']}  ·  Brave {result['version']}{extra}")

        self.run(work, done, label="Patch: verificar")

    def _close_if_needed(self) -> bool:
        if not common.brave_is_running():
            return True
        if not ask_confirm(self.winfo_toplevel(), "Fechar Brave",
                           "O Brave precisa estar fechado para alterar o chrome.dll. Fechar agora?"):
            return False
        ok = common.close_brave()
        if not ok:
            self.app.toast("Não foi possível fechar o Brave.")
        return ok

    def _apply(self) -> None:
        if not self._close_if_needed():
            return

        def work() -> None:
            dll, version = patcher.find_chrome_dll(None)
            args = argparse.Namespace(force_running=False, no_elevate=True)
            patcher.do_apply(dll, version, args)

        self.run(work, lambda ok: self._check() if ok else None, label="Patch: aplicar")

    def _restore(self) -> None:
        if not self._close_if_needed():
            return

        def work() -> None:
            dll, version = patcher.find_chrome_dll(None)
            args = argparse.Namespace(force_running=False, no_elevate=True)
            patcher.do_restore(dll, version, args)

        self.run(work, lambda ok: self._check() if ok else None, label="Patch: restaurar")

    def _admin(self) -> None:
        if not services.restart_as_admin(self.winfo_toplevel()):
            self.app.toast("Não foi possível elevar permissão.")


# ===========================================================================
# TWEAKS / FLAGS
# ===========================================================================
class ListTogglePage(Page):
    entries: dict = {}
    columns = 2
    note = ""
    panel_title = "itens"
    panel_icon = "sliders"
    panel_tag = "REVERSÍVEL"

    def build(self) -> None:
        self.header()
        self._applied_count = 0
        self.vars: dict[str, tk.BooleanVar] = {}
        self.checks: dict[str, PixelCheck] = {}
        container = PixelPanel(self, title=self.panel_title, icon=self.panel_icon, tag=self.panel_tag)
        container.pack(fill="both", expand=True)
        head = tk.Frame(container.body, bg=theme.BLACK)
        head.pack(fill="x", pady=(0, 6))
        self.summary_label = mlabel(head, "…", size=9, fg=theme.GRAY, bg=theme.BLACK)
        self.summary_label.pack(side="right")

        scroller = ScrollFrame(container.body, height=290)
        scroller.pack(fill="both", expand=True)
        items = list(self.entries.items())
        for idx, (tid, entry) in enumerate(items):
            var = tk.BooleanVar(value=False)
            self.vars[tid] = var
            detail = entry.get("desc") or ""
            if not detail and entry.get("kind") == "policy":
                detail = f"Política do Windows no registro: {entry['name']} = {entry['value']}"
            elif entry.get("path"):
                detail = (detail + f"  ({entry['path']} = {entry.get('value')!r})").strip()
            if entry.get("kind") == "policy":
                detail = f"HKCU\\Software\\Policies\\BraveSoftware\\Brave · {entry['name']} = {entry['value']}"
            check = PixelCheck(scroller.inner, f"{tid} · {entry['label']}", var, detail=detail)
            check.pack(fill="x", anchor="w", padx=(4, 12), pady=(9, 9))
            self.checks[tid] = check
            var.trace_add("write", lambda *a: self._update_summary())
            if idx < len(items) - 1:
                div = tk.Frame(scroller.inner, bg=theme.LINE, height=1)
                div.pack(fill="x", padx=(4, 12))
        if self.note:
            Note(container.body, self.note).pack(anchor="w", fill="x", pady=(10, 0))

        row = self.action_row()
        PixelButton(row, "APLICAR", command=self._apply, variant="solid", width=140, height=34,
                    font_size=7, icon="check").pack(side="left", padx=(0, 8))
        PixelButton(row, "REVERTER", command=self._revert, width=140, height=34,
                    font_size=7, icon="refresh").pack(side="left", padx=(0, 8))
        PixelButton(row, "ATUALIZAR ESTADO", command=self.refresh, width=200, height=34,
                    font_size=7, icon="refresh").pack(side="left", padx=(0, 8))
        PixelButton(row, "MARCAR TODOS", command=self._mark_all, width=160, height=34,
                    font_size=7, icon="check").pack(side="left", padx=(0, 8))
        PixelButton(row, "DESMARCAR", command=self._unmark_all, width=130, height=34,
                    font_size=7, icon="x").pack(side="left")
        self.log_box(height=6)
        self.refresh()

    def _selected(self) -> list[str]:
        return [tid for tid, var in self.vars.items() if var.get()]

    def _mark_all(self) -> None:
        for var in self.vars.values():
            var.set(True)

    def _unmark_all(self) -> None:
        for var in self.vars.values():
            var.set(False)

    def _update_summary(self) -> None:
        if not self.winfo_exists():
            return
        marked = sum(1 for var in self.vars.values() if var.get())
        total = len(self.vars)
        self.summary_label.configure(
            text=f"{self._applied_count} de {total} aplicados  ·  {marked} marcado(s) para aplicar/reverter")

    def _ensure_closed(self) -> bool:
        if not common.brave_is_running():
            return True
        if not ask_confirm(self.winfo_toplevel(), "Fechar Brave",
                           "O Brave precisa estar fechado para alterar as preferências. Fechar agora?"):
            return False
        ok = common.close_brave()
        if not ok:
            self.app.toast("Não foi possível fechar o Brave.")
        return ok

    def _apply(self) -> None:
        ids = self._selected()
        if not ids:
            self.app.toast("Marque pelo menos um item.")
            return
        if not self._ensure_closed():
            return
        self.run(lambda: self.call_main(["apply", *ids]),
                 lambda ok: self.refresh() if ok else None,
                 label=f"{self.title}: aplicar {', '.join(ids)}")

    def _revert(self) -> None:
        selected = self._selected()
        ids = selected or list(self.entries)
        if not selected:
            if not ask_confirm(self.winfo_toplevel(), "Reverter tudo",
                               f"Nenhum item marcado: reverter TODOS os {len(ids)} itens de {self.title}?\n"
                               "Um backup é gerado antes."):
                return
        if not self._ensure_closed():
            return
        self.run(lambda: self.call_main(["revert", *ids]),
                 lambda ok: self.refresh() if ok else None,
                 label=f"{self.title}: reverter {', '.join(ids)}")

    def call_main(self, argv: list[str]) -> int:  # pragma: no cover - sobrescrito
        raise NotImplementedError

    def is_applied(self, tid: str) -> bool:  # pragma: no cover - sobrescrito
        raise NotImplementedError

    def refresh(self) -> None:
        if not self.winfo_exists():
            return
        try:
            applied = 0
            for tid, var in self.vars.items():
                value = bool(self.is_applied(tid))
                var.set(value)
                applied += int(value)
            self._applied_count = applied
            self._update_summary()
        except Exception as e:  # noqa: BLE001
            self._applied_count = 0
            if self.log:
                self.log.write(f"Erro ao ler estado: {e}\n", "err")
            return
        if self.log is not None and self.log.is_empty():
            self.log.write(
                f"{applied} de {len(self.vars)} aplicados agora. "
                "Marque os itens e use APLICAR ou REVERTER.\n", "dim")


class TweaksPage(ListTogglePage):
    title = "TWEAKS"
    subtitle = "privacidade e desempenho · cada ajuste é reversível com backup"
    icon = "sliders"
    panel_title = "ajustes disponíveis"
    panel_icon = "sliders"
    panel_tag = "PREFERENCES · LOCAL STATE · POLÍTICAS"
    entries = tweaks_mod.ALL
    note = ("Marque o que quer aplicar ou reverter. Itens de Preferences e Local State exigem o Brave fechado; "
            "políticas do Windows são aplicadas no registro e lidas ao reiniciar o Brave. "
            "A lista completa com o efeito de cada chave fica em CONFIG.")

    def call_main(self, argv: list[str]) -> int:
        return tweaks_mod.main(argv)

    def is_applied(self, tid: str) -> bool:
        return tweaks_mod.is_applied(tid, common.default_profile())


class FlagsPage(ListTogglePage):
    title = "FLAGS"
    subtitle = "flags experimentais · as mesmas de brave://flags"
    icon = "flag"
    panel_title = "flags gerenciadas"
    panel_icon = "flag"
    panel_tag = "LOCAL STATE"
    entries = flags_mod.FLAGS
    note = ("Flags são experimentais e podem deixar o Brave instável. Se algo estranhar, use REVERTER. "
            "Elas ficam em Local State (browser.enabled_labs_experiments) e valem após reabrir o Brave.")

    def call_main(self, argv: list[str]) -> int:
        return flags_mod.main(argv)

    def refresh(self) -> None:
        if not self.winfo_exists():
            return
        try:
            data = common.load_json(common.user_data_dir() / "Local State")
            self._entries = common.deep_get(data, "browser.enabled_labs_experiments", []) or []
        except Exception:
            self._entries = []
        super().refresh()

    def is_applied(self, tid: str) -> bool:
        f = flags_mod.FLAGS[tid]
        return f"{f['flag']}@{f['value']}" in getattr(self, "_entries", [])


# ===========================================================================
# TEMA NOIR
# ===========================================================================
class NoirPage(Page):
    title = "TEMA NOIR"
    subtitle = "preto puro no Brave + tema escuro do Windows (opcional) · reversível"
    icon = "moon"

    def build(self) -> None:
        self.header()
        self.windows_var = tk.BooleanVar(value=False)
        self.current_labels: dict[str, tk.Label] = {}
        panel = PixelPanel(self, title="o que será alterado · estado atual", icon="moon",
                           tag="PREFERENCES + REGISTRO")
        panel.pack(fill="x")
        header = tk.Frame(panel.body, bg=theme.BLACK)
        header.pack(fill="x", pady=(0, 6))
        plabel(header, "CHAVE", size=5, fg=theme.MID, bg=theme.BLACK).pack(side="left")
        plabel(header, "VALOR ATUAL", size=5, fg=theme.MID, bg=theme.BLACK).pack(side="left", padx=(292, 0))
        divider(panel.body).pack(fill="x", pady=(0, 6))

        rows = [
            ("brave.darker_mode", "tons de preto mais profundos na interface do Brave", True),
            ("browser.theme.color_scheme2", "força o tema escuro", 2),
            ("browser.theme.follows_system_colors", "ignora o tema claro/escuro do Windows", False),
            ("Windows · AppsUseLightTheme", "barra e apps do sistema em modo escuro", 0),
            ("Windows · SystemUsesLightTheme", "barra de tarefas e menus escuros", 0),
        ]
        for key, what, _target in rows:
            row = tk.Frame(panel.body, bg=theme.BLACK)
            row.pack(fill="x", pady=4)
            mlabel(row, key, size=9, fg=theme.SOFT, bg=theme.BLACK, width=38, anchor="w").pack(side="left")
            value = mlabel(row, "…", size=9, fg=theme.WHITE, bg=theme.BLACK, width=14, anchor="w")
            value.pack(side="left")
            self.current_labels[key] = value
            mlabel(row, what, size=8, fg=theme.GRAY, bg=theme.BLACK, anchor="w").pack(side="left", padx=(6, 0))
        divider(panel.body).pack(fill="x", pady=(8, 8))
        PixelCheck(panel.body,
                   "aplicar também no tema do Windows (AppsUseLightTheme / SystemUsesLightTheme = 0)",
                   self.windows_var).pack(anchor="w")
        self.summary_label = mlabel(panel.body, "", size=9, fg=theme.GRAY, bg=theme.BLACK, anchor="w")
        self.summary_label.pack(anchor="w", pady=(7, 0))

        row = self.action_row()
        PixelButton(row, "APLICAR NOIR", command=self._apply, variant="solid", width=200, height=34,
                    font_size=7, icon="bolt").pack(side="left", padx=(0, 8))
        PixelButton(row, "RESTAURAR", command=self._revert, width=150, height=34,
                    font_size=7, icon="refresh").pack(side="left", padx=(0, 8))
        PixelButton(row, "VER ESTADO", command=self._status, width=160, height=34,
                    font_size=7, icon="list").pack(side="left")
        Note(self,
             "APLICAR NOIR grava as chaves e guarda os valores originais em backups/noir_original_*.json; "
             "RESTAURAR usa o backup mais recente.\n"
             "Reinicie o Brave (e o Explorer, se mexer no Windows). Se o Brave pedir tema escuro em "
             "Personalizar > Aparência, escolha Escuro."
             ).pack(anchor="w", fill="x", pady=(8, 0))
        self.log_box(height=5)
        self._loaded = False
        self.refresh()
        self._status()

    # ---------------------------------------------------------------- estado
    @staticmethod
    def _windows_value(name: str):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as key:
                value, _ = winreg.QueryValueEx(key, name)
                return value
        except Exception:
            return None

    def refresh(self) -> None:
        if not self.winfo_exists():
            return
        targets = {
            "brave.darker_mode": True,
            "browser.theme.color_scheme2": 2,
            "browser.theme.follows_system_colors": False,
        }
        try:
            prefs_path = common.default_profile() / "Preferences"
            prefs = common.load_json(prefs_path) if prefs_path.is_file() else {}
        except Exception as e:  # noqa: BLE001
            for label in self.current_labels.values():
                label.configure(text="?", fg=theme.GRAY)
            self.app.toast(f"Não foi possível ler Preferences: {e}")
            return
        active_count = 0
        for key, wanted in targets.items():
            value = common.deep_get(prefs, key, "<ausente>")
            active = value == wanted
            active_count += int(active)
            self.current_labels[key].configure(
                text=f"{value!r}" + ("  ✓" if active else ""),
                fg=theme.WHITE if active else theme.SOFT)
        for name in ("AppsUseLightTheme", "SystemUsesLightTheme"):
            value = self._windows_value(name)
            active = value == 0
            active_count += int(active)
            self.current_labels[f"Windows · {name}"].configure(
                text=f"{value!r}" + ("  ✓" if active else ""),
                fg=theme.WHITE if active else theme.SOFT)
        if hasattr(self, "summary_label"):
            self.summary_label.configure(
                text=f"{active_count} de 5 chaves no valor NOIR" if active_count < 5
                else "tema NOIR completo · 5 de 5 chaves")

    def _ensure_closed(self) -> bool:
        if not common.brave_is_running():
            return True
        if not ask_confirm(self.winfo_toplevel(), "Fechar Brave",
                           "O Brave precisa estar fechado para alterar as preferências de tema. Fechar agora?"):
            return False
        ok = common.close_brave()
        if not ok:
            self.app.toast("Não foi possível fechar o Brave.")
        return ok

    def _apply(self) -> None:
        if not self._ensure_closed():
            return
        windows = self.windows_var.get()
        argv = ["apply"] + ([] if windows else ["--no-windows"])
        self.run(lambda: noir_mod.main(argv),
                 lambda ok: self.refresh() if ok else None,
                 label="NOIR: aplicar" + (" (+Windows)" if windows else ""))

    def _revert(self) -> None:
        if not self._ensure_closed():
            return
        windows = self.windows_var.get()
        argv = ["revert"] + ([] if windows else ["--no-windows"])
        self.run(lambda: noir_mod.main(argv),
                 lambda ok: self.refresh() if ok else None,
                 label="NOIR: restaurar")

    def _status(self) -> None:
        if not self._loaded:
            self._loaded = True
            self.run(lambda: noir_mod.main(["status"]),
                     lambda ok: (self.refresh(), self.log.to_top()) if ok else None, label="NOIR: ver estado")


# ===========================================================================
# DOCTOR
# ===========================================================================
class DoctorPage(Page):
    title = "DIAGNÓSTICO"
    subtitle = "perfil, JSONs, fundos quebrados e patch · correção sempre com backup"
    icon = "wrench"

    def build(self) -> None:
        self.header()
        panel = PixelPanel(self, title="o que o diagnóstico verifica", icon="wrench", tag="PROFUNDO")
        panel.pack(fill="x")
        mlabel(panel.body,
               "JSONs do perfil e Local State · fundos listados sem arquivo no disco · fundo selecionado ausente · "
               "imagens estáticas disfarçadas de GIF · estado do patch nativo no chrome.dll.",
               size=9, fg=theme.SOFT, bg=theme.BLACK, justify="left", wraplength=700, anchor="w").pack(anchor="w")
        chips = tk.Frame(panel.body, bg=theme.BLACK)
        chips.pack(fill="x", pady=(10, 0))
        for label in ("PERFIL", "LOCAL STATE", "FUNDOS", "CHROME.DLL"):
            plabel(chips, label, size=5, fg=theme.GRAY, bg=theme.BLACK, padx=8, pady=4,
                   highlightbackground=theme.LINE, highlightthickness=1).pack(side="left", padx=(0, 6))
        row = self.action_row()
        PixelButton(row, "VERIFICAR TUDO", command=self._check, variant="solid", width=200, height=34,
                    font_size=7, icon="search").pack(side="left", padx=(0, 8))
        PixelButton(row, "CORRIGIR", command=self._fix, width=150, height=34,
                    font_size=7, icon="wrench").pack(side="left")
        Note(self,
             "VERIFICAR TUDO apenas lê (pode levar alguns segundos por causa do chrome.dll). "
             "CORRIGIR remove da lista os fundos que não existem mais no disco e ajusta a seleção, com backup do Preferences."
             ).pack(anchor="w", fill="x", pady=(12, 0))
        self.log_box(height=13)
        self._loaded = False

    def refresh(self) -> None:
        if not self._loaded:
            self._loaded = True
            self._check()

    def _check(self) -> None:
        self.run(lambda: repair_mod.main(["--patch"]),
                 lambda ok: self.app.toast("Diagnóstico concluído." if ok else "Diagnóstico encontrou problemas — veja o log."),
                 label="Diagnóstico: verificar")

    def _fix(self) -> None:
        if not ask_confirm(self.winfo_toplevel(), "Corrigir perfil",
                           "Remover entradas quebradas do perfil?\nUm backup do Preferences é feito antes."):
            return
        self.run(lambda: repair_mod.main(["--patch", "--fix"]),
                 lambda ok: (self.refresh(), self._check())[1] if ok else None,
                 label="Diagnóstico: corrigir")


# ===========================================================================
# FILTROS
# ===========================================================================
class FiltersPage(Page):
    title = "FILTROS"
    subtitle = "lista pessoal de bloqueio · data/filtros.txt"
    icon = "filter"

    def build(self) -> None:
        self.header()
        panel = PixelPanel(self, title="lista de filtros", icon="filter", tag="PESSOAL")
        panel.pack(fill="x")
        mlabel(panel.body,
               "O arquivo data/filtros.txt guarda regras pessoais (uma por linha). STATUS mostra onde usar, "
               "VALIDAR confere a sintaxe e EDITAR abre o arquivo no Bloco de Notas.",
               size=9, fg=theme.SOFT, bg=theme.BLACK, justify="left", wraplength=700, anchor="w").pack(anchor="w")
        row = self.action_row()
        PixelButton(row, "STATUS", command=lambda: self.run(lambda: filters_mod.main(["status"])),
                    variant="solid", width=140, height=34, font_size=7, icon="list").pack(side="left", padx=(0, 8))
        PixelButton(row, "VALIDAR", command=lambda: self.run(lambda: filters_mod.main(["check"])),
                    width=140, height=34, font_size=7, icon="check").pack(side="left", padx=(0, 8))
        PixelButton(row, "EDITAR", command=self._edit, width=140, height=34,
                    font_size=7, icon="folder").pack(side="left")
        self.log_box(height=13)
        self._loaded = False

    def _edit(self) -> None:
        try:
            filters_mod.main(["edit"])
            self.app.toast("Lista aberta no editor.")
        except Exception as e:  # noqa: BLE001
            self.app.toast(f"Não foi possível abrir a lista: {e}")

    def refresh(self) -> None:
        if not self._loaded:
            self._loaded = True
            self.run(lambda: filters_mod.main(["status"]), label="Filtros: status")


# ===========================================================================
# BACKUPS
# ===========================================================================
class BackupsPage(Page):
    title = "BACKUPS"
    subtitle = "snapshots com data e manifesto · automáticos em backups/ · reversão segura"
    icon = "disk"

    def build(self) -> None:
        self.header()
        panel = PixelPanel(self, title="snapshots manuais", icon="disk", tag="MANIFESTO + SHA-256")
        panel.pack(fill="x")
        self.snap_list = tk.Listbox(
            panel.body, height=5, bg=theme.BLACK, fg=theme.SOFT, selectbackground=theme.WHITE,
            selectforeground=theme.BLACK, font=theme.font_mono(9), relief="flat",
            highlightbackground=theme.LINE, highlightthickness=1, activestyle="none",
            exportselection=False,
        )
        self.snap_list.pack(fill="x")
        self._snapshots: list[dict] = []
        self.snap_summary = mlabel(panel.body, "", size=9, fg=theme.GRAY, bg=theme.BLACK)
        self.snap_summary.pack(anchor="w", pady=(6, 0))
        buttons = tk.Frame(panel.body, bg=theme.BLACK)
        buttons.pack(fill="x", pady=(10, 0))
        PixelButton(buttons, "BACKUP AGORA", command=self._snapshot, variant="solid",
                    width=180, height=34, font_size=7, icon="plus").pack(side="left", padx=(0, 8))
        PixelButton(buttons, "RESTAURAR", command=self._restore_snapshot, width=150,
                    height=34, font_size=7, icon="refresh").pack(side="left", padx=(0, 8))
        PixelButton(buttons, "ABRIR PASTA", command=lambda: services.open_path(snapshot.SNAP_ROOT),
                    width=160, height=34, font_size=7, icon="folder").pack(side="left")
        Note(panel.body,
             "Snapshot manual = Preferences + Secure Preferences + Local State + fundos do perfil, "
             "com data, tamanho e SHA-256 no manifesto. RESTAURAR cria outro snapshot de segurança antes.\n"
             "Backup automático = arquivos soltos em backups/ (Preferences, Local State, imagens e chrome.dll)."
             ).pack(anchor="w", fill="x", pady=(12, 0))

        row = self.action_row()
        PixelButton(row, "ABRIR PASTA GERAL", command=lambda: services.open_path(BACKUPS),
                    width=220, height=32, font_size=7, icon="folder").pack(side="left", padx=(0, 8))
        PixelButton(row, "LIMPAR +30 DIAS", command=self._prune, width=190, height=32,
                    font_size=7, icon="trash").pack(side="left", padx=(0, 8))
        PixelButton(row, "ATUALIZAR", command=self.refresh, width=150, height=32,
                    font_size=7, icon="refresh").pack(side="left")
        self.log_box(height=8)
        self.refresh()

    def _snapshot(self) -> None:
        def work() -> None:
            m = snapshot.create("manual")
            print(f"Snapshot criado: {m['id']}")
            print(f"Data: {m['created']}")
            print(f"Perfil: {m['profile']} ({m['profile_name']}) · Brave {m['brave_version']}")
            print(f"Arquivos: {len(m['files'])} · {common.format_bytes(m['total_bytes'])}")

        self.run(work, lambda ok: self.refresh() if ok else None, label="Backup manual: criar")

    def _restore_snapshot(self) -> None:
        selection = self.snap_list.curselection()
        if not selection:
            self.app.toast("Selecione um snapshot na lista.")
            return
        snap_id = self._snapshots[selection[0]]["id"]
        if not ask_confirm(self.winfo_toplevel(), "Restaurar snapshot",
                           f"Restaurar o snapshot {snap_id}?\nO estado atual será salvo antes em outro snapshot."):
            return

        def work() -> None:
            if common.brave_is_running():
                print("Fechando o Brave...")
                if not common.close_brave():
                    raise common.BraveError("Não foi possível fechar o Brave.")
            safety = snapshot.create("antes-de-restaurar")
            print(f"Snapshot de segurança: {safety['id']}")
            res = snapshot.restore(snap_id)
            print(f"Restaurado(s): {res['restored']} arquivo(s) do snapshot {snap_id}.")

        self.run(work, lambda ok: self.refresh() if ok else None, label=f"Backup manual: restaurar {snap_id}")

    def refresh(self) -> None:
        if self.log is None or not self.winfo_exists():
            return
        try:
            self._snapshots = snapshot.list_snapshots()
        except Exception:
            self._snapshots = []
        self.snap_list.delete(0, "end")
        for m in self._snapshots:
            created = str(m.get("created", "?")).replace("T", " ")
            self.snap_list.insert(
                "end",
                f"{created}  ·  {len(m.get('files', []))} arq.  ·  "
                f"{common.format_bytes(m.get('total_bytes', 0))}  ·  Brave {m.get('brave_version', '?')}",
            )
        if not self._snapshots:
            self.snap_list.insert("end", "(nenhum snapshot manual ainda)")
        total_snaps = snapshot.total_size()
        n_snaps = len(self._snapshots)
        noun = "snapshot manual" if n_snaps == 1 else "snapshots manuais"
        self.snap_summary.configure(
            text=f"{n_snaps} {noun} · {common.format_bytes(total_snaps)}")
        self.log.clear()
        if not BACKUPS.is_dir():
            self.log.write("(pasta de backups vazia)\n", "dim")
            return
        files = sorted((f for f in BACKUPS.glob("*") if f.is_file()),
                       key=lambda p: p.stat().st_mtime, reverse=True)
        total = sum(f.stat().st_size for f in files)
        lines = [f"Backups automáticos: {len(files)} arquivo(s) · {common.format_bytes(total)}", ""]
        if not files:
            lines.append("(nenhum backup automático ainda)")
        for f in files:
            date = time.strftime("%d/%m %H:%M", time.localtime(f.stat().st_mtime))
            lines.append(f"{date}  {common.format_bytes(f.stat().st_size):>10s}  {f.name}")
        self.log.write("\n".join(lines) + "\n")
        self.log.to_top()

    def _prune(self) -> None:
        if not ask_confirm(self.winfo_toplevel(), "Limpar backups",
                           "Apagar backups automáticos E snapshots manuais com mais de 30 dias?\n"
                           "Essa ação não pode ser desfeita."):
            return
        try:
            removed = snapshot.prune(30)
        except Exception as e:  # noqa: BLE001
            self.app.toast(f"Erro ao limpar: {e}")
            return
        self.app.toast(
            f"{removed['files']} arquivo(s) automático(s) e {removed['snapshots']} snapshot(s) removidos.")
        self.refresh()


# ===========================================================================
# CONFIG · catálogo pesquisável
# ===========================================================================
class ConfigPage(Page):
    title = "CONFIG"
    subtitle = "o que cada ajuste faz · catálogo completo com busca"
    icon = "list"

    def build(self) -> None:
        self.header()
        self.query_var = tk.StringVar()
        self._catalog: list[tuple[str, list[tuple[str, str, str]]]] = []

        bar = tk.Frame(self, bg=theme.BLACK)
        bar.pack(fill="x", pady=(0, 10))
        field_label(bar, "BUSCAR NO CATÁLOGO").pack(side="left", padx=(0, 8))
        pentry(bar, self.query_var, width=36).pack(side="left", ipady=4)
        self.count_label = mlabel(bar, "", size=9, fg=theme.GRAY, bg=theme.BLACK)
        self.count_label.pack(side="right")
        self.query_var.trace_add("write", lambda *a: self._render())

        panel = PixelPanel(self, padding=0)
        panel.pack(fill="both", expand=True)
        self.scroller = ScrollFrame(panel.body, height=380)
        self.scroller.pack(fill="both", expand=True, padx=12, pady=12)
        self.list_frame = self.scroller.inner
        self._build_catalog()
        self._render()

    def _build_catalog(self) -> None:
        tweaks = []
        for tid, entry in tweaks_mod.ALL.items():
            if entry.get("kind") == "policy":
                desc = (f"Política do Windows no registro (HKCU\\Software\\Policies\\BraveSoftware\\Brave): "
                        f"{entry['name']} = {entry['value']}. Desfazer remove a política.")
            else:
                where = "Preferences do perfil" if entry.get("kind") == "prefs" else "Local State"
                default = entry.get("default")
                default_text = "padrão do Brave" if default is None else f"padrão: {default!r}"
                desc = (f"{entry.get('desc') or ''} Onde: {where} · chave: {entry.get('path')} · "
                        f"valor aplicado: {entry.get('value')!r} · {default_text}. "
                        f"Tipo: {entry.get('kind')}.")
            tweaks.append((tid, entry.get("label", tid), desc.strip()))
        flags = []
        for fid, entry in flags_mod.FLAGS.items():
            flags.append((fid, entry["label"],
                          f"{entry['desc']} Flag: {entry['flag']}@{entry['value']} "
                          f"(em Local State, browser.enabled_labs_experiments)."))
        noir = [
            ("brave.darker_mode", "Brave em preto profundo",
             "Define brave.darker_mode = true em Preferences. Ativa os tons quase pretos da interface do Brave."),
            ("browser.theme.color_scheme2", "Força tema escuro",
             "Define browser.theme.color_scheme2 = 2 em Preferences: força o esquema escuro, independente do sistema."),
            ("browser.theme.follows_system_colors", "Ignora o tema do Windows",
             "Define browser.theme.follows_system_colors = false: o Brave não segue mais o claro/escuro do Windows."),
            ("AppsUseLightTheme / SystemUsesLightTheme", "Windows escuro (opcional)",
             "Em HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize grava 0 nas duas chaves: "
             "barra de tarefas, menus e apps do Windows passam para o modo escuro."),
            ("backups/noir_original_*.json", "Backup do tema NOIR",
             "Antes de aplicar, guarda os valores originais de cada chave. RESTAURAR usa o backup mais recente "
             "e volta tudo como era antes."),
        ]
        self._catalog = [
            ("TWEAKS · privacidade e desempenho", tweaks),
            ("FLAGS · brave://flags", flags),
            ("NOIR · tema preto puro", noir),
        ]

    def _render(self) -> None:
        if not hasattr(self, "list_frame") or not self.winfo_exists():
            return
        query = self.query_var.get().strip().lower()
        for child in self.list_frame.winfo_children():
            child.destroy()
        total_all = sum(len(items) for _, items in self._catalog)
        shown = 0
        for section, items in self._catalog:
            matches = []
            for key, title, desc in items:
                haystack = f"{section} {key} {title} {desc}".lower()
                if not query or query in haystack:
                    matches.append((key, title, desc))
            if not matches:
                continue
            holder = tk.Frame(self.list_frame, bg=theme.BLACK)
            holder.pack(fill="x", pady=(14 if shown else 2, 8))
            tk.Frame(holder, bg=theme.WHITE, width=4, height=10).pack(side="left", padx=(0, 8))
            plabel(holder, section, size=6, fg=theme.WHITE, bg=theme.BLACK).pack(side="left")
            tk.Frame(holder, bg=theme.LINE, height=1).pack(side="left", fill="x", expand=True, padx=(10, 0), pady=4)
            for key, title, desc in matches:
                shown += 1
                row = tk.Frame(self.list_frame, bg=theme.BLACK)
                row.pack(fill="x", pady=(0, 10), padx=(10, 0))
                top = tk.Frame(row, bg=theme.BLACK)
                top.pack(fill="x")
                plabel(top, key, size=5, fg=theme.GRAY, bg=theme.BLACK).pack(anchor="w")
                mlabel(top, title, size=10, fg=theme.WHITE, bg=theme.BLACK).pack(anchor="w", pady=(3, 1))
                mlabel(row, desc, size=8, fg=theme.GRAY, bg=theme.BLACK,
                       wraplength=700, justify="left").pack(anchor="w")
                divider(self.list_frame).pack(fill="x", padx=(10, 0), pady=(0, 6))
        if shown == 0:
            mlabel(self.list_frame, "(nenhum item corresponde à busca)", size=10, fg=theme.GRAY,
                   bg=theme.BLACK).pack(anchor="w", pady=20, padx=10)
        self.scroller.scroll_to_top()
        if query:
            self.count_label.configure(text=f"{shown} de {total_all} itens")
        else:
            self.count_label.configure(text=f"{total_all} itens no catálogo")

    def refresh(self) -> None:
        if self.winfo_exists():
            self._render()


# ===========================================================================
# SIMULADOR · prévia do tema no Brave
# ===========================================================================
class SimulatorPage(Page):
    title = "SIMULADOR"
    subtitle = "prévia da Nova Guia no Brave · NOIR, escuro ou claro · não altera nada"
    icon = "monitor"
    BG_LABELS = {"arte": "FUNDO: PIXEL KING", "atual": "FUNDO: ATUAL", "off": "FUNDO: DESLIGADO"}
    BG_NAMES = {"arte": "Pixel King", "atual": "fundo atual do perfil", "off": "desligado"}

    PALETTES = {
        "noir": dict(bg="#000000", chrome="#000000", text="#ffffff", line="#333333",
                     dim="#888888", pill="#0d0d0d", tab="#000000"),
        "dark": dict(bg="#1c1c1c", chrome="#222222", text="#f0f0f0", line="#3d3d3d",
                     dim="#8a8a8a", pill="#2b2b2b", tab="#262626"),
        "light": dict(bg="#f4f4f4", chrome="#e9e9e9", text="#111111", line="#c0c0c0",
                      dim="#666666", pill="#ffffff", tab="#dedede"),
    }

    def build(self) -> None:
        self.header()
        self.mode = "noir"
        self.bg_mode = "arte"
        self._photo = None
        self._bg_w = self._bg_h = 0

        controls = tk.Frame(self, bg=theme.BLACK)
        controls.pack(fill="x")
        plabel(controls, "TEMA", size=5, fg=theme.GRAY, bg=theme.BLACK).pack(side="left", padx=(0, 8))
        self._mode_buttons: dict[str, PixelButton] = {}
        for label, mode in (("NOIR", "noir"), ("ESCURO", "dark"), ("CLARO", "light")):
            btn = PixelButton(controls, label, command=lambda m=mode: self._set_mode(m),
                              variant="solid" if mode == self.mode else "outline",
                              width=112, height=32, font_size=7)
            btn.pack(side="left", padx=(0, 6))
            self._mode_buttons[mode] = btn
        tk.Frame(controls, bg=theme.LINE, width=1, height=24).pack(side="left", padx=(6, 12), fill="y")
        plabel(controls, "PAPEL DE PAREDE", size=5, fg=theme.GRAY, bg=theme.BLACK).pack(side="left", padx=(0, 8))
        self.bg_btn = PixelButton(controls, self.BG_LABELS[self.bg_mode], command=self._toggle_bg,
                                  width=212, height=32, font_size=7)
        self.bg_btn.pack(side="left", padx=(0, 6))
        PixelButton(controls, "ATUALIZAR", command=self._refresh_backgrounds, width=140, height=32,
                    font_size=7, icon="refresh").pack(side="left")

        info = tk.Frame(self, bg=theme.BLACK)
        info.pack(fill="x", pady=(10, 0))
        plabel(info, "PALETA NOIR · 8 TONS", size=5, fg=theme.GRAY, bg=theme.BLACK).pack(side="left", padx=(0, 10))
        for color in ("#f4f4f4", "#cfcfcf", "#9a9a9a", "#666666", "#424242", "#2a2a2a", "#161616", "#000000"):
            sw = tk.Canvas(info, width=18, height=18, bg=theme.BLACK, highlightthickness=0, bd=0)
            sw.create_rectangle(1, 1, 16, 16, fill=color, outline=theme.LINE)
            sw.pack(side="left", padx=2)
        self.status_line = mlabel(info, "", size=9, fg=theme.GRAY, bg=theme.BLACK)
        self.status_line.pack(side="right")

        self.canvas = tk.Canvas(self, bg=theme.BLACK, height=420, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True, pady=(12, 0))
        self.canvas.bind("<Configure>", lambda e: self._draw())
        self._update_status_line()

    # ---------------------------------------------------------------- controles
    def _update_status_line(self) -> None:
        if hasattr(self, "status_line"):
            self.status_line.configure(
                text=f"PRÉVIA · tema {self.mode.upper()} · papel de parede: {self.BG_NAMES[self.bg_mode]}")

    def _set_mode(self, mode: str) -> None:
        self.mode = mode
        for key, btn in self._mode_buttons.items():
            btn.set_variant("solid" if key == mode else "outline")
        self._update_status_line()
        self._draw()

    def _toggle_bg(self) -> None:
        order = ["arte", "atual", "off"]
        self.bg_mode = order[(order.index(self.bg_mode) + 1) % len(order)]
        self.bg_btn.set_text(self.BG_LABELS[self.bg_mode])
        self._update_status_line()
        self._draw()

    def _refresh_backgrounds(self) -> None:
        self._bg_w = self._bg_h = 0
        self._update_status_line()
        self._draw()

    # ---------------------------------------------------------------- imagem
    @staticmethod
    def _cover(path: Path, w: int, h: int):
        from PIL import ImageTk
        try:
            mtime = path.stat().st_mtime_ns
        except OSError:
            return None
        try:
            img = theme.cover_file(str(path), mtime, w, h)
            return ImageTk.PhotoImage(img)
        except Exception:
            return None

    def _background_photo(self, w: int, h: int):
        if w < 20 or h < 20:
            return None
        try:
            if self.bg_mode == "arte":
                path = theme.art_path()
                return self._cover(path, w, h) if path else None
            if self.bg_mode == "atual":
                profiles = bfa.list_profiles(bfa.brave_user_data_dir())
                if not profiles:
                    return None
                profile = bfa.select_profile(profiles, None)
                st = bfa.read_ntp_state(profile)
                names = []
                if st.get("selected"):
                    names.append(st["selected"])
                names.extend(x for x in (st.get("list") or []) if x not in names)
                for name in names:
                    path = st["sanitized_dir"] / name
                    if path.is_file():
                        return self._cover(path, w, h)
        except Exception:
            return None
        return None

    # ---------------------------------------------------------------- desenho
    def _draw(self) -> None:
        c = self.canvas
        if not self.winfo_exists():
            return
        c.delete("all")
        pal = self.PALETTES[self.mode]
        aw, ah = c.winfo_width(), c.winfo_height()
        W = aw if aw > 100 else 860
        H = ah if ah > 100 else 420
        x0, y0, x1, y1 = 6, 6, W - 6, H - 6

        c.create_rectangle(x0, y0, x1, y1, fill=pal["bg"], outline=pal["line"])

        # barra de título escura
        th = 24
        c.create_rectangle(x0, y0, x1, y0 + th, fill=pal["chrome"], outline="")
        c.create_text(x0 + 12, y0 + th // 2, text="Brave", anchor="w",
                      font=theme.font_mono(9), fill=pal["text"])
        for i in range(3):
            bx = x1 - 18 - i * 14
            c.create_rectangle(bx, y0 + 9, bx + 6, y0 + 15, fill=pal["dim"], outline="")

        # abas
        ty = y0 + th
        tab_h = 28
        c.create_rectangle(x0, ty, x1, ty + tab_h, fill=pal["chrome"], outline="")
        c.create_rectangle(x0 + 10, ty + 5, x0 + 220, ty + tab_h, fill=pal["tab"], outline=pal["line"])
        c.create_text(x0 + 22, ty + tab_h // 2 + 1, text="Nova guia", anchor="w",
                      font=theme.font_mono(9), fill=pal["text"])
        c.create_text(x0 + 238, ty + tab_h // 2 + 1, text="+", anchor="w",
                      font=theme.font_mono(11), fill=pal["dim"])

        # barra de endereço
        by = ty + tab_h
        bar_h = 36
        c.create_rectangle(x0, by, x1, by + bar_h, fill=pal["chrome"], outline="")
        c.create_text(x0 + 16, by + bar_h // 2, text="<", font=theme.font_mono(10), fill=pal["dim"])
        c.create_text(x0 + 36, by + bar_h // 2, text=">", font=theme.font_mono(10), fill=pal["dim"])
        pill_x0, pill_x1 = x0 + 58, x1 - 76
        c.create_rectangle(pill_x0, by + 6, pill_x1, by + bar_h - 6, fill=pal["pill"], outline=pal["line"])
        c.create_text(pill_x0 + 12, by + bar_h // 2, text="·", font=theme.font_mono(12), fill=pal["dim"])
        c.create_text(pill_x0 + 26, by + bar_h // 2, text="brave://newtab", anchor="w",
                      font=theme.font_mono(9), fill=pal["text"])
        c.create_text(x1 - 38, by + bar_h // 2, text="...", font=theme.font_mono(10), fill=pal["dim"])

        # área da página
        cy = by + bar_h
        pw, ph = x1 - x0, y1 - cy
        if pw <= 0 or ph <= 0:
            return
        photo = None
        if self.bg_mode != "off":
            if (pw, ph) != (self._bg_w, self._bg_h) or self._photo is None:
                photo = self._background_photo(pw, ph)
                self._photo = photo
                self._bg_w, self._bg_h = pw, ph
            else:
                photo = self._photo
        if photo is not None:
            c.create_image(x0, cy, anchor="nw", image=photo)
            c.create_rectangle(x0, cy, x1, y1, fill="#000000", stipple="gray25", outline="")
        else:
            c.create_rectangle(x0, cy, x1, y1, fill=pal["bg"], outline="")

        on_photo = photo is not None
        text_color = "#ffffff" if on_photo else pal["text"]
        soft = "#d0d0d0" if on_photo else pal["dim"]
        pill_bg = "#0b0b0b" if on_photo else pal["pill"]
        pill_line = "#8a8a8a" if on_photo else pal["line"]
        shadow = "#000000" if (on_photo or self.mode != "light") else "#ffffff"

        # widgets da Nova Guia
        cx = x0 + pw // 2
        mid_y = cy + ph // 2 - 44
        theme.draw_icon(c, cx - 20, mid_y - 56, theme.ICONS["shield"], color=text_color, scale=5)
        c.create_text(cx + 2, mid_y - 8, text="BRAVE", font=theme.font_pixel(16), fill=shadow)
        c.create_text(cx, mid_y - 10, text="BRAVE", font=theme.font_pixel(16), fill=text_color)

        sw, sh = min(460, max(260, pw - 140)), 40
        sx0, sy0 = cx - sw // 2, mid_y + 22
        c.create_rectangle(sx0, sy0, sx0 + sw, sy0 + sh, fill=pill_bg, outline=pill_line, width=1)
        c.create_text(sx0 + 16, sy0 + sh // 2, text="?", anchor="w",
                      font=theme.font_mono(11), fill=soft)
        c.create_text(sx0 + 40, sy0 + sh // 2, text="Pesquisar no Brave", anchor="w",
                      font=theme.font_mono(10), fill=soft)

        # cartões de status
        card_y = sy0 + sh + 28
        card_w = min(150, (pw - 80) // 3)
        gap = 20
        start_x = cx - (card_w * 3 + gap * 2) // 2
        if card_y + 48 < y1:
            for i, text in enumerate(("ANÚNCIOS 0", "TEMPO 0h", "BANDA 0 MB")):
                cxx = start_x + i * (card_w + gap)
                c.create_rectangle(cxx, card_y, cxx + card_w, card_y + 48,
                                   fill=pill_bg, outline=pill_line)
                c.create_text(cxx + card_w // 2, card_y + 24, text=text,
                              font=theme.font_mono(9), fill=soft)

        c.create_text(x0 + 12, y1 - 14, anchor="w", font=theme.font_mono(9), fill=soft,
                      text=f"simulação · tema {self.mode.upper()} · fundo {self.BG_NAMES[self.bg_mode]}")
        theme.pixel_border(c, x0, y0, x1, y1, color=theme.GRAY if not on_photo else theme.WHITE,
                           w=2, notch=3)

    def refresh(self) -> None:
        # o fundo "atual" pode ter mudado em outra página: invalida o cache de imagem
        self._bg_w = self._bg_h = 0
        if hasattr(self, "canvas") and self.winfo_exists():
            self._update_status_line()
            self._draw()


# ===========================================================================
# HISTÓRICO
# ===========================================================================
class HistoryPage(Page):
    title = "HISTÓRICO"
    subtitle = "console com data/hora das últimas operações · também em logs/activity.jsonl"
    icon = "clock"

    def build(self) -> None:
        self.header()
        row = self.action_row()
        PixelButton(row, "ATUALIZAR", command=self.refresh, variant="solid",
                    width=150, height=32, font_size=7, icon="refresh").pack(side="left", padx=(0, 8))
        PixelButton(row, "ABRIR LOG", command=self._open, width=150, height=32,
                    font_size=7, icon="folder").pack(side="left", padx=(0, 8))
        PixelButton(row, "LIMPAR", command=self._clear, width=130, height=32,
                    font_size=7, icon="trash").pack(side="left")
        self.count_label = mlabel(row, "", size=9, fg=theme.GRAY, bg=theme.BLACK)
        self.count_label.pack(side="right")
        self.log_box(height=16)

    def refresh(self) -> None:
        if self.log is None or not self.winfo_exists():
            return
        self.log.clear()
        entries = activity.recent(200)
        self.count_label.configure(text=f"{len(entries)} registro(s)")
        if not entries:
            self.log.write("(nenhuma operação registrada ainda)\n", "dim")
            return
        for e in entries:
            ts = str(e.get("ts", "")).replace("T", " ")
            status = "OK  " if e.get("ok") else "ERRO"
            self.log.write(f"[{ts}] {status} {e.get('action', '')}\n", "ok" if e.get("ok") else "err")
            detail = str(e.get("detail") or "").strip()
            if detail and detail.lower() != "concluído":
                self.log.write(f"           {detail}\n", "dim")
        self.log.to_top()

    def _open(self) -> None:
        if activity.LOG_FILE.is_file():
            services.open_path(activity.LOG_FILE)
        else:
            self.app.toast("O log ainda está vazio.")

    def _clear(self) -> None:
        if ask_confirm(self.winfo_toplevel(), "Limpar histórico", "Apagar o histórico de operações?"):
            activity.clear()
            self.refresh()
