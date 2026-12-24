# -*- coding: utf-8 -*-
"""Identidade visual pixelada: paletas NOIR / CLARO / BRAVE, fontes pixel, ícones 8x8, arte e desenho."""
from __future__ import annotations

import ctypes
import os
import sys
from functools import lru_cache
from pathlib import Path

# ---------------------------------------------------------------------------
# Marca
# ---------------------------------------------------------------------------
APP_NAME = "Brave Manager"
EDITION = "NOIR Edition"
TAGLINE = "controle pixelado do Brave no Windows"
VERSION = "2.2"

# ---------------------------------------------------------------------------
# Paletas da interface: NOIR (padrão), CLARO (papel + lima) e BRAVE (laranja)
# ---------------------------------------------------------------------------
THEME_LABELS = {"noir": "NOIR", "claro": "CLARO", "brave": "BRAVE"}
THEME_ORDER = ("noir", "claro", "brave")

THEMES = {
    "noir": {
        "BLACK": "#000000",
        "NEAR": "#060606",
        "FAINT": "#121212",
        "LINE": "#232323",
        "DIM": "#343434",
        "MID": "#666666",
        "GRAY": "#9a9a9a",
        "SOFT": "#cfcfcf",
        "WHITE": "#f4f4f4",
        "ACCENT": "#f4f4f4",
        "ACCENT_FG": "#000000",
        "ACCENT_HOVER": "#cfcfcf",
        "ACCENT_PRESSED": "#9a9a9a",
        "NAV_ACTIVE_BG": "#121212",
        "NAV_ACTIVE_FG": "#f4f4f4",
        "NAV_ACTIVE_BAR": "#f4f4f4",
        "NAV_HOVER_BG": "#0b0b0b",
        "MONO": True,
        "TITLEBAR_DARK": True,
        "TITLEBAR_BG": "#000000",
        "TITLEBAR_FG": "#f4f4f4",
    },
    "claro": {
        "BLACK": "#f4f5ef",
        "NEAR": "#e9ede4",
        "FAINT": "#e3e8dc",
        "LINE": "#d2d8cb",
        "DIM": "#aab3a6",
        "MID": "#7c857d",
        "GRAY": "#59615b",
        "SOFT": "#2c322e",
        "WHITE": "#111412",
        "ACCENT": "#c6f52e",
        "ACCENT_FG": "#101312",
        "ACCENT_HOVER": "#b7e620",
        "ACCENT_PRESSED": "#a3cf15",
        "NAV_ACTIVE_BG": "#111412",
        "NAV_ACTIVE_FG": "#f7faf2",
        "NAV_ACTIVE_BAR": "#c6f52e",
        "NAV_HOVER_BG": "#e3e8dc",
        "MONO": False,
        "TITLEBAR_DARK": False,
        "TITLEBAR_BG": "#f4f5ef",
        "TITLEBAR_FG": "#111412",
    },
    "brave": {
        "BLACK": "#17181d",
        "NEAR": "#1e2027",
        "FAINT": "#272a33",
        "LINE": "#363a47",
        "DIM": "#4d5262",
        "MID": "#7f8595",
        "GRAY": "#a9aebb",
        "SOFT": "#d9dce4",
        "WHITE": "#f6f7fa",
        "ACCENT": "#fb542b",
        "ACCENT_FG": "#160e0b",
        "ACCENT_HOVER": "#ff6b47",
        "ACCENT_PRESSED": "#e64720",
        "NAV_ACTIVE_BG": "#fb542b",
        "NAV_ACTIVE_FG": "#160e0b",
        "NAV_ACTIVE_BAR": "#f6f7fa",
        "NAV_HOVER_BG": "#2c2f3a",
        "MONO": False,
        "TITLEBAR_DARK": True,
        "TITLEBAR_BG": "#17181d",
        "TITLEBAR_FG": "#f6f7fa",
    },
}

CURRENT_THEME = "noir"
CURRENT_LABEL = "NOIR"
for _key, _value in THEMES["noir"].items():
    globals()[_key] = _value


def apply_theme(name: str) -> str:
    """Troca a paleta em memória e limpa os caches de imagem do tema."""
    global CURRENT_THEME, CURRENT_LABEL
    key = (name or "noir").strip().lower()
    if key not in THEMES:
        key = "noir"
    CURRENT_THEME = key
    CURRENT_LABEL = THEME_LABELS[key]
    for attr, value in THEMES[key].items():
        globals()[attr] = value
    if "backdrop_image" in globals():
        backdrop_image.cache_clear()
    if "hero_image" in globals():
        hero_image.cache_clear()
    return key


def _pref_path() -> Path:
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / "Brave Manager" / "tema.txt"


def saved_theme() -> str:
    try:
        name = _pref_path().read_text(encoding="utf-8").strip().lower()
    except OSError:
        return "noir"
    return name if name in THEMES else "noir"


def save_theme(name: str) -> None:
    if name not in THEMES:
        return
    try:
        path = _pref_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name, encoding="utf-8")
    except OSError:
        pass


FONT_PIXEL = "Press Start 2P"
FONT_MONO = "VT323"
FONT_UI = "Segoe UI"

# Arte do app: usa o fundo do tema se existir; senão, a arte Pixel King inclusa.
ART_CANDIDATES = ("assets/theme_background.webp", "assets/pixel_king.webp")


def resource_path(rel: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / rel


def load_pixel_font() -> bool:
    """Registra as fontes pixel só neste processo (Windows)."""
    ok = False
    for name in ("PressStart2P-Regular.ttf", "VT323-Regular.ttf"):
        path = resource_path(f"assets/fonts/{name}")
        if path.is_file() and os.name == "nt":
            try:
                ctypes.windll.gdi32.AddFontResourceExW(str(path), 0x10, 0)
                ok = True
            except Exception:
                pass
    return ok


def font_pixel(size: int = 8, bold: bool = False) -> tuple:
    # tamanho em pixels (negativo): não escala com o DPI do Windows e mantém o pixel nítido
    px = max(8, int(round(size * 1.08)))
    return (FONT_PIXEL, -px, "bold" if bold else "normal")


def font_mono(size: int = 10, bold: bool = False) -> tuple:
    # VT323 é pequena: compensa o tamanho para manter a legibilidade (também em pixels)
    px = max(12, int(round(size + 5)))
    return (FONT_MONO, -px, "bold" if bold else "normal")


# ---------------------------------------------------------------------------
# Desenho pixelado
# ---------------------------------------------------------------------------
def pixel_border(cv, x1: int, y1: int, x2: int, y2: int, color: str = WHITE, w: int = 2, notch: int = 3) -> None:
    """Borda com cantos em degrau (estilo 8-bit)."""
    cv.create_rectangle(x1 + notch, y1, x2 - notch, y1 + w, fill=color, outline="")
    cv.create_rectangle(x1 + notch, y2 - w, x2 - notch, y2, fill=color, outline="")
    cv.create_rectangle(x1, y1 + notch, x1 + w, y2 - notch, fill=color, outline="")
    cv.create_rectangle(x2 - w, y1 + notch, x2, y2 - notch, fill=color, outline="")
    for cx, cy in ((x1 + notch, y1), (x2 - notch - 1, y1), (x1 + notch, y2 - 1), (x2 - notch - 1, y2 - 1)):
        cv.create_rectangle(cx, cy, cx + 1, cy + 1, fill=color, outline="")


def dither(cv, x1: int, y1: int, x2: int, y2: int, color: str = DIM, step: int = 4) -> None:
    """Pontilhado xadrez sutil para preencher áreas."""
    for y in range(y1, y2, step):
        for x in range(x1 + ((y // step) % 2) * (step // 2), x2, step):
            cv.create_rectangle(x, y, x + 1, y + 1, fill=color, outline="")


def draw_bitmap(cv, x: int, y: int, grid: list[str] | tuple[str, ...], color: str = WHITE,
                scale: int = 2) -> None:
    """Desenha uma grade de caracteres ('#' = pixel) com escala inteira."""
    for row, line in enumerate(grid):
        for col, ch in enumerate(line):
            if ch == "#":
                cv.create_rectangle(
                    x + col * scale, y + row * scale,
                    x + (col + 1) * scale, y + (row + 1) * scale,
                    fill=color, outline="",
                )


draw_icon = draw_bitmap


# Coroa pixel (marca do app) — 16x16, usada no ícone do executável
CROWN_GRID: tuple[str, ...] = (
    "................",
    "................",
    "................",
    ".......##.......",
    "..##...##...##..",
    "..###..##..###..",
    "..####.##.####..",
    "..############..",
    "..############..",
    "..############..",
    "..##..####..##..",
    "...##########...",
    "...##########...",
    "................",
    "................",
    "................",
)

# Ícones 8x8 próprios (todos com exatamente 8 colunas e 8 linhas)
ICONS: dict[str, list[str]] = {
    "home": [
        "...##...",
        "..####..",
        ".######.",
        "########",
        ".##..##.",
        ".#.##.#.",
        ".#.##.#.",
        ".######.",
    ],
    "image": [
        "########",
        "#......#",
        "#..##..#",
        "#......#",
        "#....#.#",
        "#..###.#",
        "#.######",
        "########",
    ],
    "shield": [
        ".######.",
        "#......#",
        "#..##..#",
        "#.####.#",
        "#..##..#",
        "#......#",
        ".#....#.",
        "..####..",
    ],
    "sliders": [
        ".#.####.",
        "........",
        ".####.#.",
        "........",
        "#.######",
        "........",
        ".###..#.",
        "........",
    ],
    "flag": [
        "##......",
        "########",
        "#######.",
        "######..",
        "####....",
        "##......",
        "##......",
        "##......",
    ],
    "moon": [
        "..##....",
        ".##.....",
        "##......",
        "##......",
        "###.....",
        "###.....",
        ".###....",
        "..####..",
    ],
    "wrench": [
        "....####",
        "...#..#.",
        "...#.##.",
        "....##..",
        "...##...",
        "..##....",
        ".##.....",
        "##......",
    ],
    "filter": [
        "########",
        "########",
        ".######.",
        "..####..",
        "...##...",
        "...##...",
        "...##...",
        "........",
    ],
    "disk": [
        "########",
        "#.##.##.",
        "#.##.##.",
        "#......#",
        "#.####.#",
        "#.#..#.#",
        "#.#..#.#",
        "########",
    ],
    "power": [
        "...##...",
        "..#..#..",
        ".#.##.#.",
        ".#.##.#.",
        ".#....#.",
        ".#....#.",
        "..#..#..",
        "...##...",
    ],
    "clock": [
        "..####..",
        ".#....#.",
        "#...#..#",
        "#...#..#",
        "#...####",
        "#......#",
        ".#....#.",
        "..####..",
    ],
    "list": [
        "###.##..",
        "........",
        "###.##..",
        "........",
        "###.##..",
        "........",
        "###.##..",
        "........",
    ],
    "monitor": [
        "########",
        "#......#",
        "#.####.#",
        "#......#",
        "#......#",
        "########",
        "...##...",
        "..####..",
    ],
    "play": [
        "##......",
        "####....",
        "######..",
        "########",
        "######..",
        "####....",
        "##......",
        "........",
    ],
    "refresh": [
        "..####..",
        ".#....#.",
        "#....###",
        "#.....#.",
        "#.....#.",
        "###...#.",
        ".#....#.",
        "..####..",
    ],
    "check": [
        "........",
        "......##",
        ".....##.",
        "....##..",
        "##.##...",
        ".###....",
        "..#.....",
        "........",
    ],
    "x": [
        "#......#",
        ".#....#.",
        "..####..",
        "...##...",
        "..####..",
        ".#....#.",
        "#......#",
        "........",
    ],
    "warn": [
        "...##...",
        "...##...",
        "...##...",
        "...##...",
        "...##...",
        "........",
        "...##...",
        "........",
    ],
    "lock": [
        "..####..",
        ".#....#.",
        ".#....#.",
        "########",
        "##.##.##",
        "##.##.##",
        "########",
        "........",
    ],
    "folder": [
        ".###....",
        "#...#...",
        "########",
        "#......#",
        "#......#",
        "#......#",
        "########",
        "........",
    ],
    "trash": [
        "..####..",
        "########",
        ".#....#.",
        ".#.##.#.",
        ".#.##.#.",
        ".#.##.#.",
        ".#....#.",
        "..####..",
    ],
    "star": [
        "...##...",
        "...##...",
        "########",
        ".######.",
        "..####..",
        ".##..##.",
        "##....##",
        "........",
    ],
    "search": [
        "..###...",
        ".#...#..",
        "#.....#.",
        "#.....#.",
        "#.....#.",
        ".#...#..",
        "..###.#.",
        ".......#",
    ],
    "bolt": [
        "....##..",
        "...##...",
        "..##....",
        ".#####..",
        "...##...",
        "..##....",
        ".##.....",
        "#.......",
    ],
    "plus": [
        "........",
        "...##...",
        "...##...",
        "########",
        "########",
        "...##...",
        "...##...",
        "........",
    ],
    "crown": [
        "........",
        "#..##..#",
        "##.##.##",
        "########",
        "########",
        "##.##.##",
        "########",
        "########",
    ],
    "info": [
        ".######.",
        "#......#",
        "#..##..#",
        "#......#",
        "#..##..#",
        "#..##..#",
        "#......#",
        ".######.",
    ],
}


# ---------------------------------------------------------------------------
# Arte (fundo/hero) com cache — nada de reler/redimensionar a cada resize
# ---------------------------------------------------------------------------
def art_path() -> Path | None:
    for rel in ART_CANDIDATES:
        p = resource_path(rel)
        if p.is_file():
            return p
    return None


@lru_cache(maxsize=16)
def _load_art(path_str: str, mtime_ns: int, max_side: int = 1600):
    from PIL import Image
    with Image.open(path_str) as im:
        try:
            if getattr(im, "is_animated", False):
                im.seek(0)
        except Exception:
            pass
        rgb = im.convert("L").convert("RGB")
        if max(rgb.size) > max_side:
            ratio = max_side / max(rgb.size)
            rgb = rgb.resize((max(1, int(rgb.width * ratio)), max(1, int(rgb.height * ratio))),
                             Image.Resampling.LANCZOS)
        return rgb.copy()


def load_art():
    path = art_path()
    if path is None:
        return None
    try:
        return _load_art(str(path), path.stat().st_mtime_ns)
    except Exception:
        return None


def fit_cover(img, w: int, h: int):
    """Recorta a imagem em 'cover' para preencher w x h sem distorcer."""
    from PIL import Image
    w, h = max(1, int(w)), max(1, int(h))
    ratio = max(w / img.width, h / img.height)
    size = (max(1, round(img.width * ratio)), max(1, round(img.height * ratio)))
    resized = img.resize(size, Image.Resampling.LANCZOS)
    left = (resized.width - w) // 2
    top = (resized.height - h) // 2
    return resized.crop((left, top, left + w, top + h))


def stylize_background(img, pixel: int = 8, brightness: float = 0.5):
    """Imagem em tons de cinza, pixelada 8-bit e com brilho reduzido."""
    from PIL import Image, ImageEnhance
    gray = img.convert("L").convert("RGB")
    w, h = gray.size
    if pixel > 1 and w >= pixel and h >= pixel:
        small = gray.resize((max(1, w // pixel), max(1, h // pixel)), Image.Resampling.BILINEAR)
        gray = small.resize((w, h), Image.Resampling.NEAREST)
    return ImageEnhance.Brightness(gray).enhance(brightness)


def _rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def _gradient(w: int, h: int, start: str, end: str, horizontal: bool = False):
    """Gradiente linear simples entre duas cores hex."""
    from PIL import Image
    a, b = _rgb(start), _rgb(end)
    w, h = max(1, int(w)), max(1, int(h))
    if horizontal:
        strip = Image.new("RGB", (max(2, w), 1))
        px = strip.load()
        for x in range(strip.width):
            t = x / max(1, strip.width - 1)
            px[x, 0] = tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))
    else:
        strip = Image.new("RGB", (1, max(2, h)))
        px = strip.load()
        for y in range(strip.height):
            t = y / max(1, strip.height - 1)
            px[0, y] = tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))
    return strip.resize((w, h), Image.Resampling.BILINEAR)


def _soft_blobs(w: int, h: int, blobs, blur_factor: float = 0.12):
    """Camada RGBA de manchas desfocadas (calculada em baixa resolução para ser rápida)."""
    from PIL import Image, ImageDraw, ImageFilter
    scale = 3
    sw, sh = max(48, w // scale), max(24, h // scale)
    layer = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for cx, cy, rx, ry, color, alpha in blobs:
        r, g, b = _rgb(color)
        draw.ellipse(((cx - rx) * sw, (cy - ry) * sh, (cx + rx) * sw, (cy + ry) * sh),
                     fill=(r, g, b, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(radius=max(3, int(min(sw, sh) * blur_factor))))
    return layer.resize((w, h), Image.Resampling.LANCZOS)


def _fade_mask(art_w: int, h: int, power: float = 1.4):
    from PIL import Image
    ramp = bytes(min(255, int(255 * (x / max(1, art_w - 1)) ** power)) for x in range(art_w))
    return Image.frombytes("L", (art_w, 1), ramp).resize((art_w, h))


@lru_cache(maxsize=18)
def backdrop_image(w: int, h: int):
    """Fundo das páginas: bokeh monocromático no NOIR e brilhos coloridos nos temas claros/BRAVE."""
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps
    w, h = max(1, int(w)), max(1, int(h))
    if CURRENT_THEME == "claro":
        base = _gradient(w, h, "#fbfcf8", "#edf1e8").convert("RGBA")
        glow = _soft_blobs(w, h, [
            (0.88, -0.02, 0.40, 0.55, "#d7ff54", 150),
            (0.10, 0.58, 0.34, 0.48, "#8fdcff", 95),
            (0.84, 1.04, 0.34, 0.44, "#ddbcff", 115),
            (-0.02, 1.02, 0.26, 0.36, "#ffd0a0", 95),
        ], 0.12)
        return Image.alpha_composite(base, glow).convert("RGB")
    if CURRENT_THEME == "brave":
        base = _gradient(w, h, "#1b1d24", "#121318").convert("RGBA")
        glow = _soft_blobs(w, h, [
            (0.88, 0.02, 0.40, 0.52, "#fb542b", 120),
            (0.98, 0.58, 0.24, 0.40, "#f50a48", 80),
            (-0.02, 0.98, 0.28, 0.38, "#ff7a3c", 55),
            (0.45, -0.10, 0.24, 0.28, "#ff9d5c", 42),
        ], 0.12)
        return Image.alpha_composite(base, glow).convert("RGB")
    base_art = load_art()
    if base_art is None:
        return None
    img = fit_cover(base_art, w, h).convert("L")
    radius = max(10, min(w, h) // 28)
    img = img.filter(ImageFilter.GaussianBlur(radius=radius))
    img = ImageOps.autocontrast(img, cutoff=1)
    img = ImageEnhance.Contrast(img).enhance(1.1)
    img = ImageEnhance.Brightness(img).enhance(0.64)
    # véu preto: o blur aparece como brilho suave nas bordas/vãos; painéis ficam pretos
    black = Image.new("L", (w, h), 0)
    veil = Image.new("L", (w, h), 165)
    return Image.composite(img, black, veil).convert("RGB")


@lru_cache(maxsize=24)
def hero_image(w: int, h: int):
    """Faixa do topo da Home: arte à direita com fade, no clima de cada tema."""
    from PIL import Image, ImageChops, ImageEnhance, ImageFilter, ImageOps
    w, h = max(1, int(w)), max(1, int(h))
    base = load_art()
    if CURRENT_THEME == "claro":
        canvas = _gradient(w, h, "#fbfcf8", "#eef4e8", horizontal=True).convert("RGBA")
        art_w = min(w, max(260, int(w * 0.54)))
        if base is not None:
            gray = fit_cover(base, art_w, h).convert("L")
            gray = ImageOps.autocontrast(gray, cutoff=1)
            gray = gray.filter(ImageFilter.GaussianBlur(radius=0.6))
            gray = ImageEnhance.Contrast(gray).enhance(1.18)
            duotone = ImageOps.colorize(gray, black="#14352b", white="#ffffff").convert("RGB")
            tint_a = _gradient(art_w, h, "#b8ff38", "#57c9ff", horizontal=True)
            tint_b = _gradient(art_w, h, "#b8ff38", "#d7a2ff", horizontal=True)
            tint = Image.blend(tint_a, tint_b, 0.45)
            colored = ImageChops.multiply(
                duotone, Image.blend(Image.new("RGB", (art_w, h), "#ffffff"), tint, 0.58))
            art = colored.convert("RGBA")
            art.putalpha(_fade_mask(art_w, h, 1.55))
            canvas.alpha_composite(art, (w - art_w, 0))
        glow = _soft_blobs(w, h, [
            (0.94, 0.02, 0.28, 1.0, "#d7ff54", 120),
            (0.76, 1.05, 0.26, 0.9, "#8fd8ff", 85),
            (1.02, 0.70, 0.20, 0.9, "#e0b6ff", 85),
        ], 0.24)
        return Image.alpha_composite(canvas, glow).convert("RGB")
    if CURRENT_THEME == "brave":
        canvas = _gradient(w, h, "#15171c", "#1d1618", horizontal=True).convert("RGBA")
        art_w = min(w, max(260, int(w * 0.54)))
        if base is not None:
            gray = fit_cover(base, art_w, h).convert("L")
            gray = ImageOps.autocontrast(gray, cutoff=1)
            gray = gray.filter(ImageFilter.GaussianBlur(radius=0.6))
            gray = ImageEnhance.Contrast(gray).enhance(1.10)
            gray = ImageEnhance.Brightness(gray).enhance(1.05)
            duotone = ImageOps.colorize(gray, black="#1b0e0a", white="#ffd9c7").convert("RGB")
            tint = _gradient(art_w, h, "#fb542b", "#f50a48", horizontal=True)
            colored = ImageChops.multiply(
                duotone, Image.blend(Image.new("RGB", (art_w, h), "#ffffff"), tint, 0.45))
            art = colored.convert("RGBA")
            art.putalpha(_fade_mask(art_w, h, 1.45))
            canvas.alpha_composite(art, (w - art_w, 0))
        glow = _soft_blobs(w, h, [
            (0.92, -0.05, 0.32, 1.0, "#fb542b", 115),
            (0.99, 0.90, 0.24, 0.9, "#f50a48", 95),
            (0.58, 0.35, 0.22, 0.8, "#ff8a4c", 50),
        ], 0.24)
        return Image.alpha_composite(canvas, glow).convert("RGB")
    if base is None:
        return None
    art_w = min(w, max(240, int(w * 0.48)))
    img = fit_cover(base, art_w, h).convert("L")
    img = ImageOps.autocontrast(img, cutoff=1)
    img = img.filter(ImageFilter.GaussianBlur(radius=4.5))
    img = ImageEnhance.Contrast(img).enhance(1.12)
    img = ImageEnhance.Brightness(img).enhance(1.08)
    fade = _fade_mask(art_w, h, 1.4)
    faded = Image.composite(img, Image.new("L", (art_w, h), 0), fade)
    canvas = Image.new("RGB", (w, h), (0, 0, 0))
    canvas.paste(Image.merge("RGB", (faded, faded, faded)), (w - art_w, 0))
    return canvas


@lru_cache(maxsize=8)
def cover_file(path_str: str, mtime_ns: int, w: int, h: int):
    """Cobre w x h com um arquivo qualquer (fundo atual no simulador)."""
    from PIL import Image
    with Image.open(path_str) as im:
        try:
            if getattr(im, "is_animated", False):
                im.seek(0)
        except Exception:
            pass
        rgb = im.convert("RGB")
        return fit_cover(rgb, w, h).copy()
