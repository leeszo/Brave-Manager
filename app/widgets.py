# -*- coding: utf-8 -*-
"""Widgets pixelados monocromáticos (Canvas/Tk)."""
from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont

from . import theme


def plabel(parent, text: str, size: int = 8, fg: str | None = None, bg: str | None = None,
           **kw) -> tk.Label:
    return tk.Label(parent, text=text, font=theme.font_pixel(size),
                    fg=theme.WHITE if fg is None else fg,
                    bg=theme.BLACK if bg is None else bg, **kw)


def mlabel(parent, text: str, size: int = 10, fg: str | None = None, bg: str | None = None,
           **kw) -> tk.Label:
    return tk.Label(parent, text=text, font=theme.font_mono(size),
                    fg=theme.WHITE if fg is None else fg,
                    bg=theme.BLACK if bg is None else bg, **kw)


class ToolTip:
    """Nota flutuante curta exibida ao passar o mouse."""

    def __init__(self, widget, text: str, delay: int = 420):
        self.widget = widget
        self.text = text
        self.delay = delay
        self._job = None
        self._tip = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<Button-1>", self._hide, add="+")
        widget.bind("<Destroy>", self._hide, add="+")

    def _schedule(self, _event=None) -> None:
        if self._tip is not None:
            return
        try:
            self._job = self.widget.after(self.delay, self._show)
        except tk.TclError:
            self._job = None

    def _show(self) -> None:
        self._job = None
        if self._tip is not None:
            return
        try:
            x = self.widget.winfo_rootx() + 10
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
            top = tk.Toplevel(self.widget)
            top.wm_overrideredirect(True)
            top.configure(bg=theme.WHITE)
            inner = tk.Frame(top, bg=theme.BLACK)
            inner.pack(padx=1, pady=1)
            tk.Label(inner, text=self.text, font=theme.font_mono(9), fg=theme.WHITE, bg=theme.BLACK,
                     justify="left", wraplength=340, padx=10, pady=6).pack()
            top.update_idletasks()
            # mantém a nota dentro da tela
            sw = top.winfo_screenwidth()
            x = min(x, max(0, sw - top.winfo_reqwidth() - 8))
            top.geometry(f"+{x}+{y}")
            top.attributes("-topmost", True)
            self._tip = top
        except tk.TclError:
            self._tip = None

    def _hide(self, _event=None) -> None:
        if self._job:
            try:
                self.widget.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None
        if self._tip is not None:
            try:
                self._tip.destroy()
            except tk.TclError:
                pass
            self._tip = None


class Note(tk.Frame):
    """Nota de ajuda com barra lateral e ícone, para destacar explicações."""

    def __init__(self, parent, text: str, wrap: int = 760, icon: str = "info"):
        super().__init__(parent, bg=theme.BLACK)
        tk.Frame(self, bg=theme.WHITE, width=2).pack(side="left", fill="y")
        body = tk.Frame(self, bg=theme.BLACK)
        body.pack(side="left", fill="x", expand=True, padx=(9, 2), pady=1)
        ic = tk.Canvas(body, width=16, height=16, bg=theme.BLACK, highlightthickness=0, bd=0)
        ic.pack(side="left", anchor="n", padx=(0, 7), pady=(1, 0))
        theme.draw_icon(ic, 0, 0, theme.ICONS.get(icon, theme.ICONS["info"]), color=theme.GRAY, scale=2)
        mlabel(body, text, size=9, fg=theme.GRAY, bg=theme.BLACK,
               wraplength=max(200, wrap - 44), justify="left", anchor="w").pack(
            side="left", fill="x", expand=True)


DEFAULT_HINTS = {
    "VERIFICAR": "Lê o estado atual sem alterar nada.",
    "VERIFICAR TUDO": "Lê o chrome.dll e valida o perfil inteiro.",
    "APLICAR": "Aplica as opções marcadas; gera backup automático antes.",
    "APLICAR NOIR": "Ativa o tema NOIR: preto puro no Brave (e no Windows se marcado).",
    "RESTAURAR": "Desfaz a alteração usando o backup/estado original.",
    "REVERTER": "Desfaz as opções marcadas; gera backup antes.",
    "ATUALIZAR": "Relê o estado atual.",
    "ATUALIZAR ESTADO": "Relê o estado atual das opções.",
    "ADICIONAR": "Cria um fundo novo (exige o Brave fechado).",
    "SUBSTITUIR": "Troca o fundo selecionado (funciona com o Brave aberto).",
    "LISTAR": "Mostra perfis e fundos sem alterar nada.",
    "REMOVER": "Apaga o fundo e o arquivo (exige o Brave fechado).",
    "RODAR COMO ADMIN": "Reabre o app com permissão de administrador.",
    "BACKUP AGORA": "Copia Preferences, Local State e fundos, com data e manifesto.",
    "ABRIR PASTA": "Abre a pasta no Explorer.",
    "ABRIR PASTA GERAL": "Abre a pasta de backups no Explorer.",
    "LIMPAR +30 DIAS": "Apaga backups e snapshots com mais de 30 dias.",
    "ABRIR LOG": "Abre o arquivo de histórico no Bloco de Notas.",
    "LIMPAR": "Apaga o histórico de alterações.",
    "EDITAR": "Abre a lista de filtros para edição.",
    "VALIDAR": "Confere a sintaxe das regras.",
    "STATUS": "Mostra o estado e onde usar a lista.",
    "VER ESTADO": "Mostra os valores atuais no log.",
    "CORRIGIR": "Remove entradas quebradas do perfil (com backup).",
    "FECHAR BRAVE": "Encerra todas as janelas do Brave.",
    "ABRIR BRAVE": "Inicia o Brave normalmente.",
    "MARCAR TODOS": "Marca todos os itens da lista.",
    "DESMARCAR": "Desmarca todos os itens.",
    "ABRIR BRAVE AGORA": "Abre o Brave para conferir o resultado.",
    "FECHAR": "Fecha este aviso.",
    "FUNDO ANIMADO": "Abre a página de fundo animado da Nova Guia.",
    "PATCH NATIVO": "Abre o patch nativo do chrome.dll.",
    "TWEAKS": "Abre os ajustes de privacidade e desempenho.",
    "FLAGS": "Abre as flags experimentais (brave://flags).",
    "TEMA NOIR": "Abre o tema preto puro (Brave + Windows).",
    "SIMULADOR": "Abre a prévia do tema na Nova Guia.",
    "DIAGNÓSTICO": "Abre o diagnóstico do perfil e do patch.",
    "BACKUPS": "Abre os backups e snapshots.",
}


class PixelButton(tk.Canvas):
    """Botão pixelado com ícone opcional, foco por teclado, tooltip e variantes."""

    def __init__(self, parent, text: str, command=None, variant: str = "outline",
                 height: int = 30, width: int | None = None, font_size: int = 8,
                 bg: str | None = None, hint: str = "", icon: str | None = None):
        self._font_spec = theme.font_pixel(font_size)
        self._font = tkfont.Font(family=self._font_spec[0], size=self._font_spec[1],
                                 weight=self._font_spec[2])
        self._icon = icon
        extra = 22 if icon else 0
        need = self._font.measure(text) + extra + 36
        w = max(width, need) if width else max(92, need)
        super().__init__(parent, height=height, width=w,
                         bg=theme.BLACK if bg is None else bg, highlightthickness=0, bd=0,
                         takefocus=1, cursor="hand2")
        self._text = text
        self._command = command
        self._variant = variant
        self._hover = False
        self._pressed = False
        self._focused = False
        self._enabled = True
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_state(hover=False, pressed=False))
        self.bind("<ButtonPress-1>", lambda e: self._set_state(pressed=True))
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<FocusIn>", lambda e: self._set_focus(True))
        self.bind("<FocusOut>", lambda e: self._set_focus(False))
        self.bind("<Return>", self._key_click)
        self.bind("<space>", self._key_click)
        self.bind("<Configure>", lambda e: self._draw())
        hint = hint or DEFAULT_HINTS.get(text, "")
        if hint:
            ToolTip(self, hint)
        self._draw()

    # ------------------------------------------------------------------ estado
    def _set_hover(self, value: bool) -> None:
        self._hover = value
        self._draw()

    def _set_state(self, hover: bool | None = None, pressed: bool | None = None) -> None:
        if hover is not None:
            self._hover = hover
        if pressed is not None:
            self._pressed = pressed
        self._draw()

    def _set_focus(self, value: bool) -> None:
        self._focused = value
        self._draw()

    def _release(self, event) -> None:
        clicked = self._pressed and self._hover
        self._pressed = False
        self._draw()
        if clicked:
            self._click(event)

    def _key_click(self, event) -> None:
        self._click(event)
        return "break"

    def _click(self, _event=None) -> None:
        if self._enabled and self._command:
            self._command()

    def set_enabled(self, value: bool) -> None:
        self._enabled = bool(value)
        self.configure(cursor="hand2" if value else "arrow")
        self._draw()

    def set_variant(self, variant: str) -> None:
        self._variant = variant
        self._draw()

    def set_text(self, text: str) -> None:
        self._text = text
        self._draw()

    # ------------------------------------------------------------------ desenho
    def _draw(self) -> None:
        self.delete("all")
        w = self.winfo_width()
        if w <= 1:
            w = int(float(self["width"]))
        h = int(float(self["height"]))
        if w < 12 or h < 12:
            return
        # corpo com 3 px de folga à direita/baixo para a sombra 8-bit
        bx0, by0 = 1, 1
        bx1, by1 = w - 4, h - 4

        if not self._enabled:
            border, fill, fg, shadow = theme.DIM, theme.BLACK, theme.MID, theme.BLACK
        elif self._variant == "solid":
            border, fill, fg, shadow = theme.ACCENT, theme.ACCENT, theme.ACCENT_FG, theme.MID
            if self._hover and not self._pressed:
                border, fill, shadow = theme.ACCENT_HOVER, theme.ACCENT_HOVER, theme.GRAY
            elif self._pressed:
                border, fill, shadow = theme.ACCENT_PRESSED, theme.ACCENT_PRESSED, theme.BLACK
        elif self._variant == "ghost":
            border, fill, fg, shadow = theme.BLACK, theme.BLACK, theme.GRAY, theme.BLACK
            if self._hover and self._enabled:
                border, fill, fg = theme.LINE, theme.FAINT, theme.WHITE
        else:  # outline
            border, fill, fg, shadow = theme.WHITE, theme.BLACK, theme.WHITE, theme.DIM
            if self._hover and not self._pressed:
                fill, shadow = theme.FAINT, theme.MID
            elif self._pressed:
                fill, shadow = theme.FAINT, theme.BLACK

        off = 2 if self._pressed else 0
        x0, y0, x1, y1 = bx0 + off, by0 + off, bx1 + off, by1 + off
        if shadow != theme.BLACK:
            self.create_rectangle(x0 + 2, y0 + 2, x1 + 2, y1 + 2, fill=shadow, outline="")
        # o corpo sempre cobre a sombra (inclusive quando o fundo é preto)
        self.create_rectangle(x0, y0, x1, y1, fill=fill, outline="")
        if border != theme.BLACK:
            theme.pixel_border(self, x0, y0, x1, y1, color=border, w=2, notch=3)
        if self._focused:
            for px, py in ((x0 + 4, y0 + 4), (x1 - 6, y0 + 4),
                           (x0 + 4, y1 - 6), (x1 - 6, y1 - 6)):
                self.create_rectangle(px, py, px + 2, py + 2, fill=fg, outline="")
        cx = (x0 + x1) // 2
        cy = (y0 + y1) // 2
        if self._icon:
            text_w = self._font.measure(self._text)
            total = 16 + 7 + text_w
            sx = cx - total // 2
            theme.draw_icon(self, sx, cy - 8, theme.ICONS.get(self._icon, theme.ICONS["info"]),
                            color=fg, scale=2)
            self.create_text(sx + 23, cy, text=self._text, anchor="w",
                             font=self._font_spec, fill=fg)
        else:
            self.create_text(cx, cy, text=self._text, font=self._font_spec, fill=fg)


class NavButton(tk.Canvas):
    """Item da barra lateral: ícone pixel, rótulo e indicador de página ativa."""

    def __init__(self, parent, text: str, icon: str, command, height: int = 32, width: int = 224):
        super().__init__(parent, height=height, width=width, bg=theme.BLACK,
                         highlightthickness=0, bd=0, takefocus=1, cursor="hand2")
        self._text = text
        self._icon = icon
        self._command = command
        self._active = False
        self._hover = False
        self._focused = False
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.bind("<Button-1>", lambda e: self._command())
        self.bind("<Return>", lambda e: (self._command(), "break")[-1])
        self.bind("<space>", lambda e: (self._command(), "break")[-1])
        self.bind("<FocusIn>", lambda e: self._set_focus(True))
        self.bind("<FocusOut>", lambda e: self._set_focus(False))
        self.bind("<Configure>", lambda e: self._draw())
        self._draw()

    def _set_hover(self, value: bool) -> None:
        self._hover = value
        self._draw()

    def _set_focus(self, value: bool) -> None:
        self._focused = value
        self._draw()

    def set_active(self, value: bool) -> None:
        if self._active != value:
            self._active = value
            self._draw()

    def _draw(self) -> None:
        self.delete("all")
        w = self.winfo_width()
        if w <= 1:
            w = int(float(self["width"]))
        h = int(float(self["height"]))
        if w < 12 or h < 12:
            return
        if self._active:
            bg, fg, icon_fg = theme.NAV_ACTIVE_BG, theme.NAV_ACTIVE_FG, theme.NAV_ACTIVE_FG
        elif self._hover or self._focused:
            bg, fg, icon_fg = theme.NAV_HOVER_BG, theme.WHITE, theme.WHITE
        else:
            bg, fg, icon_fg = theme.BLACK, theme.GRAY, theme.GRAY
        if bg != theme.BLACK:
            self.create_rectangle(0, 0, w, h, fill=bg, outline="")
        if self._active:
            self.create_rectangle(0, 0, 3, h, fill=theme.NAV_ACTIVE_BAR, outline="")
        if self._focused and not self._active:
            self.create_rectangle(0, 0, w - 1, h - 1, outline=theme.DIM)
        theme.draw_icon(self, 12, (h - 16) // 2, theme.ICONS.get(self._icon, theme.ICONS["home"]),
                        color=icon_fg, scale=2)
        self.create_text(38, h // 2, text=self._text, anchor="w",
                         font=theme.font_pixel(7), fill=fg)
        if self._active:
            self.create_text(w - 10, h // 2, text="›", anchor="e",
                             font=theme.font_mono(9), fill=theme.NAV_ACTIVE_BAR)


class PixelPanel(tk.Frame):
    """Cartão com borda fina, cantos 8-bit, título com ícone e etiqueta à direita."""

    def __init__(self, parent, title: str | None = None, padding: int = 12,
                 icon: str | None = None, tag: str | None = None):
        super().__init__(parent, bg=theme.BLACK, highlightbackground=theme.LINE, highlightthickness=1)
        # cantos em destaque (detalhe 8-bit)
        tk.Frame(self, bg=theme.ACCENT, width=2, height=2).place(x=0, y=0)
        tk.Frame(self, bg=theme.DIM, width=2, height=2).place(relx=1.0, rely=1.0, anchor="se")
        self.body = tk.Frame(self, bg=theme.BLACK)
        self.body.pack(fill="both", expand=True, padx=padding, pady=padding)
        self.tag_label: tk.Label | None = None
        if title:
            head = tk.Frame(self.body, bg=theme.BLACK)
            head.pack(fill="x", pady=(0, 8))
            if icon:
                ic = tk.Canvas(head, width=16, height=16, bg=theme.BLACK, highlightthickness=0, bd=0)
                ic.pack(side="left", padx=(0, 7))
                theme.draw_icon(ic, 0, 0, theme.ICONS.get(icon, theme.ICONS["info"]),
                                color=theme.GRAY, scale=2)
            else:
                tk.Frame(head, bg=theme.WHITE, width=3, height=10).pack(side="left", padx=(0, 8))
            plabel(head, title.upper(), size=7, fg=theme.WHITE, bg=theme.BLACK).pack(side="left")
            self.tag_label = mlabel(head, tag or "", size=8, fg=theme.GRAY, bg=theme.BLACK, anchor="e")
            self.tag_label.pack(side="right")
            tk.Frame(head, bg=theme.LINE, height=1).pack(side="left", fill="x", expand=True,
                                                         padx=(9, 9), pady=4)

    def set_tag(self, text: str) -> None:
        if self.tag_label is not None:
            self.tag_label.configure(text=text)


class StatCard(PixelPanel):
    """Cartão de status da Home: ícone, rótulo, valor grande e dica."""

    def __init__(self, parent, icon: str, label: str, hint: str, padding: int = 8):
        super().__init__(parent, padding=padding)
        top = tk.Frame(self.body, bg=theme.BLACK)
        top.pack(fill="x")
        ic = tk.Canvas(top, width=16, height=16, bg=theme.BLACK, highlightthickness=0, bd=0)
        ic.pack(side="left", padx=(0, 6))
        theme.draw_icon(ic, 0, 0, theme.ICONS.get(icon, theme.ICONS["info"]), color=theme.GRAY, scale=2)
        mlabel(top, label.upper(), size=8, fg=theme.GRAY, bg=theme.BLACK).pack(side="left")
        self.value = mlabel(self.body, "…", size=15, fg=theme.WHITE, bg=theme.BLACK, anchor="w")
        self.value.pack(anchor="w", pady=(4, 0))
        self.hint = mlabel(self.body, hint, size=8, fg=theme.MID, bg=theme.BLACK, anchor="w")
        self.hint.pack(anchor="w", pady=(1, 0))

    def set(self, value: str, hint: str | None = None, active: bool | None = None) -> None:
        self.value.configure(text=value, fg=theme.GRAY if active is False else theme.WHITE)
        if active is True:
            self.configure(highlightbackground=theme.ACCENT)
        elif active is False:
            self.configure(highlightbackground=theme.LINE)
        if hint is not None:
            self.hint.configure(text=hint)


class PixelLog(tk.Frame):
    """Console monocromático de saída das tarefas."""

    def __init__(self, parent, height: int = 12):
        super().__init__(parent, bg=theme.BLACK)
        self.text = tk.Text(
            self, height=height, bg=theme.BLACK, fg=theme.SOFT, insertbackground=theme.WHITE,
            font=theme.font_mono(9), relief="flat", wrap="word", padx=10, pady=8,
            highlightbackground=theme.LINE, highlightthickness=1, bd=0,
            selectbackground=theme.WHITE, selectforeground=theme.BLACK,
        )
        self.text.pack(side="left", fill="both", expand=True)
        self.text.bind("<MouseWheel>", self._wheel)
        self.text.tag_configure("ok", foreground=theme.SOFT)
        self.text.tag_configure("dim", foreground=theme.GRAY)
        self.text.tag_configure("err", foreground=theme.WHITE, font=theme.font_mono(9, bold=True))
        self.text.configure(state="disabled")

    def _wheel(self, event) -> None:
        self.text.yview_scroll(int(-event.delta / 120), "units")
        return "break"

    def write(self, data: str, tag: str = "ok") -> None:
        try:
            self.text.configure(state="normal")
            self.text.insert("end", data, tag)
            self.text.see("end")
            self.text.configure(state="disabled")
        except tk.TclError:
            pass

    def is_empty(self) -> bool:
        try:
            return not self.text.get("1.0", "end-1c").strip()
        except tk.TclError:
            return True

    def to_top(self) -> None:
        try:
            self.text.yview_moveto(0.0)
        except tk.TclError:
            pass

    def clear(self) -> None:
        try:
            self.text.configure(state="normal")
            self.text.delete("1.0", "end")
            self.text.configure(state="disabled")
        except tk.TclError:
            pass


class ScrollFrame(tk.Frame):
    """Área rolável com indicador fino; a roda só age quando o mouse está dentro."""

    def __init__(self, parent, height: int = 320):
        super().__init__(parent, bg=theme.BLACK)
        self.canvas = tk.Canvas(self, bg=theme.BLACK, highlightthickness=0, bd=0, height=height)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.thumb = tk.Canvas(self, width=6, bg=theme.BLACK, highlightthickness=0, bd=0)
        self.thumb.pack(side="right", fill="y", padx=(8, 0))
        self._first, self._last = 0.0, 1.0
        self._wheel_id = None
        self.canvas.configure(yscrollcommand=self._on_scroll)
        self.thumb.bind("<Configure>", lambda e: self._draw_thumb())
        self.inner = tk.Frame(self.canvas, bg=theme.BLACK)
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._win, width=e.width))
        self._top = self.winfo_toplevel()
        self._wheel_id = self._top.bind("<MouseWheel>", self._wheel, add="+")
        self._wheel4 = self._top.bind("<Button-4>", self._wheel, add="+")
        self._wheel5 = self._top.bind("<Button-5>", self._wheel, add="+")
        self.bind("<Destroy>", self._on_destroy, add="+")

    def _on_destroy(self, event) -> None:
        if event.widget is not self:
            return
        try:
            top = self._top
            for seq, fid in (("<MouseWheel>", self._wheel_id),
                             ("<Button-4>", self._wheel4), ("<Button-5>", self._wheel5)):
                if fid:
                    top.unbind(seq, fid)
        except (tk.TclError, AttributeError):
            pass

    def _on_scroll(self, first, last) -> None:
        self._first, self._last = float(first), float(last)
        self._draw_thumb()

    def _draw_thumb(self) -> None:
        self.thumb.delete("all")
        h = self.thumb.winfo_height()
        if h <= 1 or self._last - self._first >= 0.999:
            return
        y1 = int(self._first * h)
        y2 = max(y1 + 16, int(self._last * h))
        self.thumb.create_rectangle(1, y1, 5, min(h, y2), fill=theme.GRAY, outline="")

    def _contains_pointer(self, event) -> bool:
        widget = None
        try:
            widget = self.winfo_containing(event.x_root, event.y_root)
        except (tk.TclError, KeyError):
            widget = None
        while widget is not None:
            if widget is self or widget is self.canvas:
                return True
            widget = getattr(widget, "master", None)
        return False

    def _wheel(self, event) -> None:
        if not self._contains_pointer(event):
            return
        if getattr(event, "num", None) == 4:
            steps = -1
        elif getattr(event, "num", None) == 5:
            steps = 1
        else:
            delta = getattr(event, "delta", 0)
            steps = -int(delta / 120) if delta else 0
        if steps:
            self.canvas.yview_scroll(steps * 2, "units")
        return "break"

    def scroll_to_top(self) -> None:
        self.canvas.yview_moveto(0)


class PixelCheck(tk.Frame):
    """Caixa de seleção pixelada com título, detalhe e foco por teclado."""

    def __init__(self, parent, text: str, variable: tk.BooleanVar, detail: str = ""):
        super().__init__(parent, bg=theme.BLACK)
        self.var = variable
        self._hover = False
        self._focused = False
        self._disabled = False
        self._box = tk.Canvas(self, width=18, height=18, bg=theme.BLACK, highlightthickness=0,
                              bd=0, takefocus=1, cursor="hand2")
        self._box.pack(side="left", anchor="n", padx=(0, 9), pady=(1, 0))
        body = tk.Frame(self, bg=theme.BLACK, cursor="hand2")
        body.pack(side="left", fill="x", expand=True)
        self._label = mlabel(body, text, size=10, fg=theme.WHITE, bg=theme.BLACK,
                             anchor="w", justify="left")
        self._label.pack(anchor="w")
        self._detail_label = None
        if detail:
            self._detail_label = mlabel(body, detail, size=9, fg=theme.GRAY, bg=theme.BLACK,
                                        anchor="w", justify="left", wraplength=700)
            self._detail_label.pack(anchor="w", pady=(1, 0))
        self._detail = detail
        targets = [self, self._box, body, self._label] + ([self._detail_label] if self._detail_label else [])
        for w in targets:
            w.bind("<Button-1>", lambda e: self.toggle())
            w.bind("<Enter>", lambda e: self._set_hover(True))
            w.bind("<Leave>", lambda e: self._set_hover(False))
        for w in (self, self._box):
            w.bind("<FocusIn>", lambda e: self._set_focus(True))
            w.bind("<FocusOut>", lambda e: self._set_focus(False))
            w.bind("<Return>", lambda e: (self.toggle(), "break")[-1])
            w.bind("<space>", lambda e: (self.toggle(), "break")[-1])
        self.var.trace_add("write", lambda *a: self._draw())
        self._draw()

    def _set_hover(self, value: bool) -> None:
        self._hover = value
        self._draw()

    def _set_focus(self, value: bool) -> None:
        self._focused = value
        self._draw()

    def toggle(self) -> None:
        if not self._disabled:
            self.var.set(not self.var.get())

    def _draw(self) -> None:
        try:
            if not self.winfo_exists():
                return
        except tk.TclError:
            return
        self._box.delete("all")
        on = self.var.get()
        fg = theme.WHITE if (on or self._hover or self._focused) else theme.GRAY
        if on:
            self._box.create_rectangle(1, 1, 17, 17, fill=theme.ACCENT, outline="")
            theme.draw_icon(self._box, 1, 1, theme.ICONS["check"], color=theme.ACCENT_FG, scale=2)
        else:
            self._box.create_rectangle(1, 1, 17, 17, fill=theme.BLACK, outline="")
            theme.pixel_border(self._box, 1, 1, 17, 17, color=fg, w=1, notch=2)
        if self._focused:
            self._box.create_rectangle(0, 0, 18, 18, outline=theme.MID)
        self._label.configure(fg=theme.WHITE if (on or self._hover) else theme.SOFT)
        if self._detail_label is not None:
            self._detail_label.configure(fg=theme.SOFT if on else theme.GRAY)


class PixelOption(tk.Frame):
    """Seletor estilizado (Menubutton + Menu pretos)."""

    def __init__(self, parent, values: list[str] | None = None, variable: tk.StringVar | None = None,
                 width: int = 34):
        super().__init__(parent, bg=theme.BLACK)
        self.var = variable or tk.StringVar()
        self._values: list[str] = []
        self._menu = tk.Menu(self, tearoff=0, bg=theme.BLACK, fg=theme.WHITE,
                             activebackground=theme.WHITE, activeforeground=theme.BLACK,
                             font=theme.font_mono(10), bd=0, activeborderwidth=0)
        self._btn = tk.Menubutton(
            self, textvariable=self.var, menu=self._menu, bg=theme.BLACK, fg=theme.WHITE,
            activebackground=theme.FAINT, activeforeground=theme.WHITE,
            font=theme.font_mono(10), relief="flat", anchor="w", padx=10, pady=3,
            cursor="hand2", highlightbackground=theme.LINE, highlightcolor=theme.WHITE,
            highlightthickness=1, width=width,
        )
        self._btn.pack(fill="x")
        self.set_values(values or [])

    def set_values(self, values: list[str]) -> None:
        self._values = list(values)
        self._menu.delete(0, "end")
        for value in self._values:
            self._menu.add_command(label=value, command=lambda v=value: self.var.set(v))
        if not self._values:
            self._menu.add_command(label="(nenhum)", state="disabled")


def ask_confirm(root, title: str, message: str, confirm_text: str = "CONFIRMAR",
                cancel_text: str = "CANCELAR") -> bool:
    result = {"value": False}
    top = tk.Toplevel(root)
    top.title(title)
    top.configure(bg=theme.BLACK)
    top.transient(root)
    top.resizable(False, False)
    wrap = tk.Frame(top, bg=theme.BLACK, highlightbackground=theme.LINE, highlightthickness=1)
    wrap.pack(fill="both", expand=True, padx=1, pady=1)
    head = tk.Frame(wrap, bg=theme.BLACK)
    head.pack(fill="x", padx=22, pady=(20, 10))
    ic = tk.Canvas(head, width=16, height=16, bg=theme.BLACK, highlightthickness=0, bd=0)
    ic.pack(side="left", padx=(0, 10))
    theme.draw_icon(ic, 0, 0, theme.ICONS["warn"], color=theme.WHITE, scale=2)
    plabel(head, title.upper(), size=8, fg=theme.WHITE, bg=theme.BLACK).pack(side="left")
    mlabel(wrap, message, size=10, fg=theme.SOFT, bg=theme.BLACK, wraplength=460,
           justify="left").pack(anchor="w", padx=22, pady=(0, 8))
    tk.Frame(wrap, bg=theme.LINE, height=1).pack(fill="x", padx=22, pady=(6, 0))
    row = tk.Frame(wrap, bg=theme.BLACK)
    row.pack(fill="x", padx=22, pady=20)

    def done(value: bool) -> None:
        try:
            if not top.winfo_exists():
                return
        except tk.TclError:
            return
        result["value"] = value
        try:
            top.grab_release()
        except tk.TclError:
            pass
        try:
            top.destroy()
        except tk.TclError:
            pass

    cancel = PixelButton(row, cancel_text, command=lambda: done(False), width=132, height=32, font_size=7)
    cancel.pack(side="left")
    ok = PixelButton(row, confirm_text, command=lambda: done(True), variant="solid",
                     width=140, height=32, font_size=7)
    ok.pack(side="right")
    top.bind("<Escape>", lambda e: done(False))
    top.bind("<Return>", lambda e: done(True))
    top.protocol("WM_DELETE_WINDOW", lambda: done(False))
    try:
        top.grab_set()
    except tk.TclError:
        pass
    top.update_idletasks()
    x = root.winfo_rootx() + (root.winfo_width() - top.winfo_reqwidth()) // 2
    y = root.winfo_rooty() + (root.winfo_height() - top.winfo_reqheight()) // 2
    top.geometry(f"+{max(0, x)}+{max(0, y)}")
    try:
        ok.focus_set()
    except tk.TclError:
        pass
    root.wait_window(top)
    return result["value"]
