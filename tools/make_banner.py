# -*- coding: utf-8 -*-
"""Gera docs/banner.png (capa 1400x520 do README, pixel art com os 3 temas)."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H = 1400, 520
WHITE = (244, 244, 244)
SOFT = (207, 207, 207)
GRAY = (154, 154, 154)
MID = (102, 102, 102)
LINE = (35, 35, 35)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(ROOT / "assets" / "fonts" / name), size)


def stylize(img: Image.Image, pixel: int = 4, brightness: float = 1.2) -> Image.Image:
    small = img.resize((max(1, img.width // pixel), max(1, img.height // pixel)), Image.Resampling.LANCZOS)
    out = small.resize(img.size, Image.Resampling.NEAREST)
    return out.point(lambda v: min(255, int(v * brightness)))


def main() -> None:
    im = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(im)

    # grade de pontos discreta
    for y in range(0, H, 16):
        for x in range(0, W, 16):
            if (x // 16 + y // 16) % 2 == 0:
                d.point((x, y), fill=(18, 18, 18))
                d.point((x + 1, y), fill=(18, 18, 18))

    # arte noir à direita, com fade para o preto
    art = Image.open(ROOT / "assets" / "pixel_king.webp").convert("L")
    art_w = 640
    ratio = max(art_w / art.width, H / art.height)
    art = art.resize((max(1, round(art.width * ratio)), max(1, round(art.height * ratio))),
                     Image.Resampling.LANCZOS)
    left = max(0, (art.width - art_w) // 2)
    top = max(0, (art.height - H) // 2)
    art = art.crop((left, top, left + art_w, top + H))
    art = stylize(art, pixel=3, brightness=1.48)
    mask = Image.linear_gradient("L").rotate(90, expand=True)  # 0 na esquerda -> 255 na direita
    mask = mask.resize((art_w, H))
    # escurece a borda esquerda da arte para o texto respirar
    mask = mask.point(lambda v: int(255 * min(1.0, max(0.0, (v / 255.0 - 0.24) / 0.56)) ** 0.9))
    im.paste(Image.merge("RGB", [art, art, art]), (W - art_w, 0), mask)

    # base escura para o rodapé ficar legível sobre a arte
    fade = Image.new("L", (1, 96))
    for y in range(96):
        fade.putpixel((0, y), int(235 * (y / 95) ** 1.4))
    im.paste((0, 0, 0), (0, H - 96, W, H), fade.resize((W, 96)))

    # linha inferior: faixa de pixels (dither)
    for x in range(24, W - 24, 2):
        if (x // 2) % 2 == 0:
            d.rectangle([x, H - 30, x + 1, H - 29], fill=LINE)
    d.rectangle([24, H - 36, W - 24, H - 36], fill=LINE)
    d.rectangle([24, 36, W - 24, 36], fill=LINE)

    # coroa (recorte do ícone)
    icon = Image.open(ROOT / "assets" / "icon.png").convert("RGBA").resize((92, 92), Image.Resampling.NEAREST)
    im.paste(icon, (64, 68), icon)

    # títulos
    pixel = "PressStart2P-Regular.ttf"
    mono = "VT323-Regular.ttf"
    d.text((180, 68), "BRAVE MANAGER", font=font(pixel, 54), fill=WHITE)
    # pixels dos três temas: NOIR (branco), CLARO (lima) e BRAVE (laranja)
    theme_pixels = ((WHITE, 0), ((198, 245, 46), 1), ((251, 84, 43), 2))
    sx = 184
    for color, _ in theme_pixels:
        d.rectangle([sx, 138, sx + 12, 150], fill=color)
        sx += 18
    d.text((sx + 6, 134), "N O I R   ·   C L A R O   ·   B R A V E", font=font(pixel, 15), fill=SOFT)
    bar_x = 184
    for color, _ in theme_pixels:
        d.rectangle([bar_x, 176, bar_x + 44, 180], fill=color)
        bar_x += 50

    d.text((184, 202), "Controle pixelado do Brave no Windows", font=font(mono, 38), fill=SOFT)
    d.text((184, 244),
           "Fundo animado · patch nativo · tweaks · flags · temas NOIR, CLARO e BRAVE",
           font=font(mono, 30), fill=GRAY)
    d.text((184, 280),
           "Simulador · filtros · backups com manifesto — tudo reversível.",
           font=font(mono, 30), fill=GRAY)

    # etiquetas
    chip_font = font(pixel, 11)
    bx = 184
    for label in ("BACKUP", "REVERSÍVEL", "OFFLINE", "3 TEMAS"):
        tw = int(d.textlength(label, font=chip_font)) + 28
        d.rectangle([bx, 342, bx + tw, 376], outline=GRAY, width=2)
        d.text((bx + 14, 350), label, font=chip_font, fill=SOFT)
        bx += tw + 12

    # rodapé
    d.text((64, H - 68), "BRAVE MANAGER · v2.2", font=font(pixel, 10), fill=GRAY)
    right_footer = "NOIR · CLARO · BRAVE · 8-BIT"
    d.text((W - 64 - int(d.textlength(right_footer, font=font(pixel, 10))), H - 68),
           right_footer, font=font(pixel, 10), fill=GRAY)

    out = ROOT / "docs" / "banner.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, optimize=True)
    print("banner:", out, im.size)


if __name__ == "__main__":
    main()
