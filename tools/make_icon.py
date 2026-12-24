# -*- coding: utf-8 -*-
"""Gera assets/icon.png e assets/icon.ico (256 px, pixel art monocromática NOIR)."""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
CROWN = (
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


def make(size: int = 256) -> Image.Image:
    scale = size // 256 if size >= 256 else 1
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # quadrado branco com cantos em degrau (estilo 8-bit)
    d.rectangle([20, 20, 235, 235], fill=(244, 244, 244, 255))
    for (x, y) in ((20, 20), (236, 20), (20, 236), (236, 236)):
        d.rectangle([x - 1, y - 1, x + 9, y + 9], fill=(0, 0, 0, 0))
    d.rectangle([0, 0, 255, 255], fill=(0, 0, 0, 0))
    # borda preta interna
    d.rectangle([26, 26, 229, 229], outline=(0, 0, 0, 255), width=4)
    d.rectangle([34, 34, 221, 221], outline=(0, 0, 0, 255), width=2)
    # coroa
    cell = 10
    ox = (256 - 16 * cell) // 2
    oy = (256 - 16 * cell) // 2
    for r, row in enumerate(CROWN):
        for c, ch in enumerate(row):
            if ch == "#":
                d.rectangle([ox + c * cell, oy + r * cell,
                             ox + (c + 1) * cell - 1, oy + (r + 1) * cell - 1],
                            fill=(0, 0, 0, 255))
    return im


def main() -> None:
    master = make(256).convert("RGBA")
    # recorta a margem transparente para o png do app (fica quadrado cheio)
    master.save(ROOT / "assets" / "icon.png")
    master.save(ROOT / "assets" / "icon.ico",
                sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (24, 24), (16, 16)])
    print("icon ok")


if __name__ == "__main__":
    main()
