#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BraveFundoAnimado — instala GIFs animados e vídeos como fundo da Nova Guia do Brave (Windows).

Por que isso é necessário?
  O Brave, ao receber uma imagem em "Personalizar > Imagem de fundo > Usar seu próprio",
  decodifica o arquivo e o regrava como PNG estático (CustomBackgroundFileManager::SaveImageAsPNG).
  Por isso todo GIF vira uma imagem parada e vídeos nem são aceitos pelo seletor de arquivos.

O que este script faz?
  - GIF animado de baixa resolução (padrão: menos de 2560 px de largura): amplia com
    Lanczos + nitidez e converte para WebP animado de alta qualidade (q90), para não
    ficar borrado/pixelado quando o Brave estica o fundo em tela cheia.
  - GIF já em alta resolução / WebP animado / APNG: copia os bytes originais (sem
    recomprimir) para a pasta "sanitized_background_images" do perfil.
  - Vídeo (mp4, webm, mkv, mov, ...): converte com FFmpeg para WebP animado em loop,
    sem áudio, mantendo por padrão a resolução, o fps e a duração originais.
  - Com o Brave fechado: adiciona como um NOVO fundo em "Usar seu próprio".
  - Com o Brave aberto: substitui o arquivo do fundo personalizado atualmente selecionado
    (faz backup antes); basta recarregar a Nova Guia (Ctrl+R).

Uso rápido:
  BraveFundoAnimado.cmd "C:\\caminho\\para\\video.mp4"
  BraveFundoAnimado.cmd "C:\\caminho\\para\\animacao.gif"
  BraveFundoAnimado.cmd --list
  BraveFundoAnimado.cmd --remove fundo-animado-xxxxxxxxxx.webp
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

APP_NAME = "BraveFundoAnimado"
MAX_CUSTOM_BACKGROUNDS = 48

VIDEO_EXTS = {
    ".mp4", ".m4v", ".webm", ".mkv", ".mov", ".avi", ".wmv", ".flv",
    ".mpg", ".mpeg", ".ts", ".mts", ".m2ts", ".3gp", ".ogv",
}
IMAGE_EXTS = {".gif", ".webp", ".png", ".apng", ".avif", ".jpg", ".jpeg", ".bmp", ".jfif"}

CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class UserError(Exception):
    """Erro esperado, mostrado de forma amigável ao usuário."""


def runtime_root() -> Path:
    """Pasta de dados do app: pasta do .exe quando congelado (PyInstaller), senão a raiz do projeto."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def default_backups_dir() -> Path:
    return runtime_root() / "backups"


# ---------------------------------------------------------------------------
# Utilidades gerais
# ---------------------------------------------------------------------------

def reconfigure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def run_hidden(cmd, **kwargs):
    """Executa um comando sem abrir janela de console (quando possível)."""
    return subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=CREATE_NO_WINDOW,
        **kwargs,
    )


def brave_user_data_dir() -> Path:
    local = os.environ.get("LOCALAPPDATA")
    if not local:
        raise UserError("Variável LOCALAPPDATA não encontrada. Este script é para Windows.")
    candidates = [
        Path(local) / "BraveSoftware" / "Brave-Browser" / "User Data",
        Path(local) / "BraveSoftware" / "Brave-Browser-Beta" / "User Data",
        Path(local) / "BraveSoftware" / "Brave-Browser-Nightly" / "User Data",
    ]
    for c in candidates:
        if c.is_dir():
            return c
    raise UserError(
        "Não encontrei a pasta de dados do Brave. "
        "Verifique se o Brave está instalado normalmente (LocalAppData\\BraveSoftware\\Brave-Browser\\User Data)."
    )


def load_json(path: Path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_bytes_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp-bravefundo")
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def write_json_atomic(path: Path, data) -> None:
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    write_bytes_atomic(path, text.encode("utf-8"))


def backup_file(src: Path, backups_dir: Path, tag: str) -> Path:
    backups_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    suffix = src.suffix or ".bak"
    base = f"{tag}_{ts}"
    dst = backups_dir / f"{base}{suffix}"
    n = 1
    while dst.exists():
        dst = backups_dir / f"{base}-{n}{suffix}"
        n += 1
    shutil.copy2(src, dst)
    return dst


def format_bytes(n: int) -> str:
    value = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{n} B"


def brave_is_running() -> bool:
    try:
        out = run_hidden(["tasklist", "/NH"])
        # ignora os serviços BraveCrashHandler/64, que ficam rodando em sessão 0
        return bool(re.search(r"(?im)^brave(?!crashhandler)[^\s]*\.exe\s", out.stdout or ""))
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Perfis
# ---------------------------------------------------------------------------

def list_profiles(user_data: Path) -> list[dict]:
    local_state = {}
    ls_path = user_data / "Local State"
    if ls_path.is_file():
        try:
            local_state = load_json(ls_path)
        except Exception:
            local_state = {}

    profile_info = local_state.get("profile", {}) if isinstance(local_state, dict) else {}
    info_cache = profile_info.get("info_cache", {}) or {}
    last_used = profile_info.get("last_used")

    profiles = []
    for entry in os.listdir(user_data):
        p = user_data / entry
        if not p.is_dir():
            continue
        if not (entry == "Default" or entry.startswith("Profile ")):
            continue
        prefs_path = p / "Preferences"
        if not prefs_path.is_file():
            continue
        display = entry
        if isinstance(info_cache, dict):
            display = (info_cache.get(entry) or {}).get("name") or entry
        profiles.append({
            "dir": entry,
            "path": p,
            "name": display,
            "last_used": entry == last_used,
            "prefs_path": prefs_path,
        })

    profiles.sort(key=lambda pr: (not pr["last_used"], pr["dir"] != "Default", pr["dir"].lower()))
    return profiles


def select_profile(profiles: list[dict], requested: str | None) -> dict:
    if not profiles:
        raise UserError("Nenhum perfil do Brave foi encontrado (pasta Default/Profile com Preferences).")

    if requested:
        key = requested.strip().lower()
        matches = [
            p for p in profiles
            if p["dir"].lower() == key or p["name"].lower() == key
        ]
        if not matches:
            listing = "\n".join(f"  - {p['dir']} ({p['name']})" for p in profiles)
            raise UserError(f"Perfil '{requested}' não encontrado. Perfis disponíveis:\n{listing}")
        return matches[0]

    for p in profiles:
        if p["last_used"]:
            return p
    return profiles[0]


def read_ntp_state(profile: dict) -> dict:
    """Lê o estado do fundo da Nova Guia de um perfil."""
    result = {
        "type": None,
        "random": False,
        "selected": "",
        "list": [],
        "show_background": None,
        "sanitized_dir": profile["path"] / "sanitized_background_images",
    }
    try:
        prefs = load_json(profile["prefs_path"])
    except Exception as e:
        result["error"] = f"não foi possível ler Preferences: {e}"
        return result

    ntp = ((prefs.get("brave") or {}).get("new_tab_page") or {}) if isinstance(prefs, dict) else {}
    if not isinstance(ntp, dict):
        ntp = {}
    bg = ntp.get("background") if isinstance(ntp.get("background"), dict) else {}
    lst = ntp.get("custom_background_image_list")
    result["type"] = bg.get("type")
    result["random"] = bool(bg.get("random", False))
    result["selected"] = bg.get("selected_value") or ""
    result["list"] = [x for x in lst if isinstance(x, str)] if isinstance(lst, list) else []
    result["show_background"] = ntp.get("show_background_image")
    return result


def describe_profile(profile: dict) -> str:
    st = read_ntp_state(profile)
    bits = []
    if profile["last_used"]:
        bits.append("último usado")
    if st.get("error"):
        bits.append(st["error"])
    else:
        if st["type"] == "custom_image" and st["selected"]:
            sel = st["selected"]
            exists = (st["sanitized_dir"] / sel).is_file()
            bits.append(f"fundo personalizado selecionado: {sel}" + ("" if exists else " [arquivo ausente]"))
        elif st["type"]:
            bits.append(f"tipo de fundo: {st['type']}")
        bits.append(f"{len(st['list'])} fundo(s) personalizado(s) na lista")
    return f"{profile['dir']} — {profile['name']}" + (f" ({'; '.join(bits)})" if bits else "")


# ---------------------------------------------------------------------------
# Preparação do arquivo (GIF / WebP / APNG / vídeo)
# ---------------------------------------------------------------------------

def inspect_image(path: Path) -> dict | None:
    try:
        from PIL import Image
        with Image.open(path) as im:
            fmt = (im.format or "").upper()
            n_frames = int(getattr(im, "n_frames", 1) or 1)
            return {
                "format": fmt,
                "frames": n_frames,
                "width": im.width,
                "height": im.height,
                "animated": n_frames > 1,
            }
    except Exception:
        return None


def find_ffmpeg() -> str:
    try:
        import imageio_ffmpeg  # type: ignore
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and os.path.isfile(exe):
            return exe
    except Exception:
        pass
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    raise UserError(
        "FFmpeg não encontrado para converter o vídeo.\n"
        "Instale com:  pip install imageio-ffmpeg\n"
        "(ou instale o FFmpeg e coloque-o no PATH)."
    )


def enhance_gif_to_webp(src: Path, target_width: int, quality: int) -> Path:
    """
    Aprimora um GIF animado de baixa resolução:
      - redimensiona cada quadro com Lanczos até target_width (altura par, proporcional);
      - aplica nitidez suave (UnsharpMask) para compensar o upscale;
      - recodifica como WebP animado preservando quadros, durações e loop infinito.

    Retorna o caminho do WebP temporário. Em caso de erro, levanta UserError.
    """
    try:
        from PIL import Image, ImageFilter
    except Exception as e:
        raise UserError(f"Pillow não está instalado ({e}). Instale com: pip install pillow")

    tmp_dir = Path(tempfile.mkdtemp(prefix="bravefundo_"))
    out = tmp_dir / "aprimorado.webp"
    try:
        frames = []
        durations = []
        resample = Image.Resampling.LANCZOS
        with Image.open(src) as im:
            n_frames = int(getattr(im, "n_frames", 1) or 1)
            src_w, src_h = im.size
            has_alpha = im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info
            new_w = target_width
            new_h = max(2, round(src_h * target_width / src_w / 2) * 2)
            for i in range(n_frames):
                im.seek(i)
                im.load()
                frame = im.convert("RGBA" if has_alpha else "RGB")
                if new_w != src_w:
                    frame = frame.resize((new_w, new_h), resample)
                    # nitidez para compensar a ampliação (halo leve, bordas mais definidas)
                    frame = frame.filter(ImageFilter.UnsharpMask(radius=2.2, percent=80, threshold=2))
                dur = int(im.info.get("duration", 0) or 0)
                durations.append(dur if dur > 0 else 100)
                frames.append(frame.copy())
        if len(frames) < 2:
            raise UserError("O GIF não tem quadros suficientes para animação.")
        frames[0].save(
            out,
            format="WEBP",
            save_all=True,
            append_images=frames[1:],
            duration=durations,
            loop=0,
            quality=int(quality),
            method=2,  # bom equilíbrio entre tamanho e tempo de codificação
            lossless=False,
        )
        if not out.is_file() or out.stat().st_size == 0:
            raise UserError("O WebP aprimorado ficou vazio.")
        return out
    except UserError:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise
    except Exception as e:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise UserError(f"Falha ao aprimorar o GIF: {e}")


def convert_video_to_webp(src: Path, width: int, fps: int, quality: int, duration: float) -> Path:
    ffmpeg = find_ffmpeg()
    tmp_dir = Path(tempfile.mkdtemp(prefix="bravefundo_"))
    out = tmp_dir / "convertido.webp"

    filters = []
    if width and width > 0:
        # reduz apenas se o vídeo for maior que o limite; nunca aumenta o vídeo
        filters.append(f"scale='min({width},iw)':-2:flags=lanczos")
    if fps and fps > 0:
        filters.append(f"fps={fps}")

    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src)]
    if duration and duration > 0:
        cmd += ["-t", str(duration)]
    if filters:
        cmd += ["-vf", ",".join(filters)]
    cmd += [
        "-c:v", "libwebp_anim",
        "-lossless", "0",
        "-q:v", str(quality),
        "-loop", "0",
        "-an", "-sn", "-dn",
        str(out),
    ]
    proc = run_hidden(cmd)
    if proc.returncode != 0 or not out.is_file() or out.stat().st_size == 0:
        err = (proc.stderr or proc.stdout or "").strip()
        tail = "\n".join(err.splitlines()[-8:])
        raise UserError(f"Falha ao converter o vídeo com FFmpeg.\n{tail}")
    return out


def prepare_asset(src: Path, args) -> dict:
    """
    Retorna dict com:
      bytes, ext, kind, description, cleanup_path (opcional)
    """
    src = src.expanduser().resolve()
    if not src.is_file():
        raise UserError(f"Arquivo não encontrado: {src}")

    ext = src.suffix.lower()
    cleanup = None

    if ext in VIDEO_EXTS:
        width_desc = "resolução original" if not args.width else f"largura máx. {args.width}px"
        fps_desc = "fps original" if not args.fps else f"{args.fps} fps"
        dur_desc = "vídeo inteiro" if not args.duration else f"{args.duration:g}s"
        print(f"Convertendo vídeo para WebP animado ({width_desc}, {fps_desc}, qualidade {args.quality}, {dur_desc})...")
        converted = convert_video_to_webp(src, args.width, args.fps, args.quality, args.duration)
        cleanup = converted.parent
        data = converted.read_bytes()
        info = inspect_image(converted)
        if not info or not info.get("animated"):
            raise UserError("A conversão gerou uma imagem sem animação. Verifique se o vídeo tem mais de um quadro.")
        desc = (f"vídeo convertido para WebP animado — {info['width']}x{info['height']}, "
                f"{info['frames']} quadros, {format_bytes(len(data))}")
        return {"bytes": data, "ext": ".webp", "kind": "video→webp", "description": desc, "cleanup": cleanup}

    if ext not in IMAGE_EXTS:
        # Tenta tratar como vídeo (ffmpeg decide) se não parecer imagem.
        info = inspect_image(src)
        if info is None:
            print("Extensão desconhecida; tentando converter como vídeo...")
            converted = convert_video_to_webp(src, args.width, args.fps, args.quality, args.duration)
            cleanup = converted.parent
            data = converted.read_bytes()
            info = inspect_image(converted)
            if not info or not info.get("animated"):
                raise UserError("Não foi possível reconhecer o arquivo como imagem animada nem como vídeo.")
            desc = (f"convertido para WebP animado — {info['width']}x{info['height']}, "
                    f"{info['frames']} quadros, {format_bytes(len(data))}")
            return {"bytes": data, "ext": ".webp", "kind": "vídeo→webp", "description": desc, "cleanup": cleanup}
        raise UserError(
            f"Formato não suportado: {src.suffix or '(sem extensão)'}. "
            "Use GIF animado, WebP animado, APNG ou um vídeo (mp4, webm, mkv, mov...)."
        )

    info = inspect_image(src)
    if info is None:
        raise UserError("Não consegui abrir este arquivo como imagem. Ele está corrompido ou não é uma imagem suportada.")

    if not info.get("animated"):
        raise UserError(
            "Este arquivo é uma imagem estática (ou um GIF com apenas 1 quadro).\n"
            "Para imagens estáticas, use o próprio botão 'Usar seu próprio' em Personalizar > Imagem de fundo.\n"
            "Para animação, escolha um GIF animado, WebP animado, APNG ou um vídeo."
        )

    fmt = info["format"]
    ext_map = {"GIF": ".gif", "WEBP": ".webp", "PNG": ".png", "AVIF": ".avif"}
    out_ext = ext_map.get(fmt, ext)

    # GIF de baixa resolução: ampliar com qualidade e recodificar em WebP animado
    # para não ficar borrado/pixelado quando o Brave estica o fundo em tela cheia.
    enhance = getattr(args, "enhance", True)
    target_width = getattr(args, "target_width", 1920)
    if fmt == "GIF" and enhance and target_width and info["width"] < target_width:
        print(
            f"GIF de baixa resolução ({info['width']}x{info['height']}): aprimorando para "
            f"{target_width}px com Lanczos + nitidez e convertendo para WebP animado "
            f"(qualidade {args.quality})... isso pode levar alguns segundos."
        )
        try:
            enhanced = enhance_gif_to_webp(src, target_width, args.quality)
        except UserError as e:
            print(f"AVISO: não foi possível aprimorar o GIF ({e}). Usando o GIF original sem alterações.")
            enhanced = None
        if enhanced is not None:
            cleanup = enhanced.parent
            data = enhanced.read_bytes()
            out_info = inspect_image(enhanced)
            if out_info and out_info.get("animated"):
                desc = (
                    f"GIF aprimorado → WebP animado — {info['width']}x{info['height']} → "
                    f"{out_info['width']}x{out_info['height']}, {out_info['frames']} quadros, "
                    f"{format_bytes(len(data))}"
                )
                return {"bytes": data, "ext": ".webp", "kind": "gif aprimorado→webp",
                        "description": desc, "cleanup": cleanup}
            print("AVISO: o WebP aprimorado não ficou animado; usando o GIF original.")
            shutil.rmtree(cleanup, ignore_errors=True)
            cleanup = None

    data = src.read_bytes()
    desc = f"{fmt} animado — {info['width']}x{info['height']}, {info['frames']} quadros, {format_bytes(len(data))}"
    return {"bytes": data, "ext": out_ext, "kind": "imagem animada", "description": desc, "cleanup": cleanup}


# ---------------------------------------------------------------------------
# Instalação
# ---------------------------------------------------------------------------

def asset_file_name(asset: dict) -> str:
    digest = hashlib.sha1(asset["bytes"]).hexdigest()[:10]
    return f"fundo-animado-{digest}{asset['ext']}"


def install_add(profile: dict, asset: dict, backups_dir: Path) -> dict:
    if brave_is_running():
        raise UserError(
            "O Brave está aberto. Para adicionar como um NOVO fundo personalizado, feche o Brave e rode o script de novo.\n"
            "Ou use --replace para substituir o fundo personalizado já selecionado (funciona com o Brave aberto)."
        )

    prefs_path = profile["prefs_path"]
    try:
        prefs = load_json(prefs_path)
    except Exception as e:
        raise UserError(f"Não consegui ler o Preferences do perfil: {e}")
    if not isinstance(prefs, dict):
        raise UserError("O arquivo Preferences do perfil não tem o formato esperado.")

    brave_section = prefs.get("brave")
    if not isinstance(brave_section, dict):
        brave_section = {}
        prefs["brave"] = brave_section
    ntp = brave_section.get("new_tab_page")
    if not isinstance(ntp, dict):
        ntp = {}
        brave_section["new_tab_page"] = ntp

    lst = ntp.get("custom_background_image_list")
    if not isinstance(lst, list):
        lst = []
    lst = [x for x in lst if isinstance(x, str)]

    file_name = asset_file_name(asset)
    if file_name not in lst and len(lst) >= MAX_CUSTOM_BACKGROUNDS:
        raise UserError(
            f"O Brave limita a {MAX_CUSTOM_BACKGROUNDS} fundos personalizados e a lista já está cheia.\n"
            "Remova algum fundo em Personalizar > Imagem de fundo > Usar seu próprio e tente novamente."
        )

    san_dir = profile["path"] / "sanitized_background_images"
    target = san_dir / file_name

    backup = backup_file(prefs_path, backups_dir, f"{profile['dir']}_Preferences")
    existed_before = target.exists()

    try:
        write_bytes_atomic(target, asset["bytes"])
        if file_name not in lst:
            lst.append(file_name)
        ntp["custom_background_image_list"] = lst
        bg = ntp.get("background")
        if not isinstance(bg, dict):
            bg = {}
        bg["type"] = "custom_image"
        bg["random"] = False
        bg["selected_value"] = file_name
        ntp["background"] = bg
        ntp["show_background_image"] = True
        write_json_atomic(prefs_path, prefs)
    except Exception:
        if not existed_before:
            try:
                target.unlink()
            except OSError:
                pass
        raise

    return {"mode": "add", "file": str(target), "name": file_name, "backup": str(backup)}


def install_replace(profile: dict, asset: dict, backups_dir: Path) -> dict:
    prefs_path = profile["prefs_path"]
    try:
        prefs = load_json(prefs_path)
    except Exception as e:
        raise UserError(f"Não consegui ler o Preferences do perfil: {e}")

    ntp = (((prefs or {}).get("brave") or {}).get("new_tab_page") or {})
    bg = ntp.get("background") if isinstance(ntp, dict) and isinstance(ntp.get("background"), dict) else {}
    if bg.get("type") != "custom_image" or not bg.get("selected_value"):
        raise UserError(
            "Não há um fundo personalizado selecionado neste perfil.\n"
            "Para criar um novo fundo automaticamente, feche o Brave e rode o script novamente.\n"
            "Ou, com o Brave aberto: abra Personalizar > Imagem de fundo > Usar seu próprio, envie qualquer imagem "
            "para o Brave criar o espaço, e depois rode o script de novo com --replace."
        )

    name = str(bg["selected_value"])
    target = profile["path"] / "sanitized_background_images" / name
    if not target.is_file():
        raise UserError(
            f"O arquivo do fundo selecionado não existe: {target}\n"
            "Selecione outro fundo personalizado no Brave ou feche o Brave e rode o script para adicionar um novo."
        )

    backup = backup_file(target, backups_dir, f"{profile['dir']}_{target.stem}")
    write_bytes_atomic(target, asset["bytes"])
    return {"mode": "replace", "file": str(target), "name": name, "backup": str(backup)}


def remove_background(profile: dict, name: str, backups_dir: Path) -> dict:
    if brave_is_running():
        raise UserError("Feche o Brave antes de remover um fundo personalizado (para o Brave não sobrescrever as preferências).")

    prefs_path = profile["prefs_path"]
    try:
        prefs = load_json(prefs_path)
    except Exception as e:
        raise UserError(f"Não consegui ler o Preferences do perfil: {e}")

    ntp = (((prefs or {}).get("brave") or {}).get("new_tab_page") or {})
    if not isinstance(ntp, dict):
        raise UserError("Preferências da Nova Guia não encontradas neste perfil.")
    lst = ntp.get("custom_background_image_list")
    lst = [x for x in lst if isinstance(x, str)] if isinstance(lst, list) else []
    if name not in lst:
        raise UserError(f"O fundo '{name}' não está na lista de fundos personalizados deste perfil.")

    backup = backup_file(prefs_path, backups_dir, f"{profile['dir']}_Preferences")
    lst = [x for x in lst if x != name]
    ntp["custom_background_image_list"] = lst

    bg = ntp.get("background") if isinstance(ntp.get("background"), dict) else {}
    if bg.get("type") == "custom_image" and bg.get("selected_value") == name:
        if lst:
            bg["selected_value"] = lst[0]
            bg["random"] = False
        else:
            bg["type"] = "brave"
            bg["selected_value"] = ""
            bg["random"] = True
        ntp["background"] = bg

    write_json_atomic(prefs_path, prefs)

    target = profile["path"] / "sanitized_background_images" / name
    removed_file = False
    if target.is_file():
        target.unlink()
        removed_file = True
    return {"backup": str(backup), "removed_file": removed_file}


# ---------------------------------------------------------------------------
# Interface interativa (tkinter)
# ---------------------------------------------------------------------------

def interactive_mode() -> int:
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox
    except Exception as e:
        print("Não foi possível abrir a interface gráfica (tkinter):", e)
        print("Use pela linha de comando: BraveFundoAnimado.cmd \"caminho\\do\\arquivo\"")
        return 1

    root = tk.Tk()
    root.withdraw()
    root.title(APP_NAME)

    def ask_profile(profiles: list[dict]) -> dict | None:
        if len(profiles) == 1:
            return profiles[0]
        win = tk.Toplevel(root)
        win.title(APP_NAME + " — escolher perfil")
        win.resizable(False, False)
        tk.Label(win, text="Escolha o perfil do Brave que receberá o fundo:").pack(padx=14, pady=(14, 8), anchor="w")
        lb = tk.Listbox(win, width=95, height=min(10, len(profiles)), activestyle="dotbox", exportselection=False)
        for pr in profiles:
            lb.insert("end", describe_profile(pr))
        lb.pack(padx=14, pady=4)
        lb.selection_set(0)
        chosen = {"value": None}

        def ok(_event=None):
            sel = lb.curselection()
            if sel:
                chosen["value"] = profiles[sel[0]]
                win.destroy()

        def cancel(_event=None):
            chosen["value"] = None
            win.destroy()

        btns = tk.Frame(win)
        btns.pack(pady=(8, 14))
        tk.Button(btns, text="Continuar", width=14, command=ok).pack(side="left", padx=6)
        tk.Button(btns, text="Cancelar", width=14, command=cancel).pack(side="left", padx=6)
        win.bind("<Return>", ok)
        win.bind("<Escape>", cancel)
        win.update_idletasks()
        x = (win.winfo_screenwidth() - win.winfo_reqwidth()) // 2
        y = (win.winfo_screenheight() - win.winfo_reqheight()) // 3
        win.geometry(f"+{x}+{y}")
        win.transient(root)
        win.grab_set()
        root.wait_window(win)
        return chosen["value"]

    try:
        user_data = brave_user_data_dir()
        profiles = list_profiles(user_data)
        profile = ask_profile(profiles)
        if profile is None:
            return 0

        src_str = filedialog.askopenfilename(
            title="Escolha um GIF animado ou vídeo para o fundo da Nova Guia",
            filetypes=[
                ("GIF animado / vídeo", "*.gif *.webp *.apng *.png *.mp4 *.m4v *.webm *.mkv *.mov *.avi *.wmv *.flv *.mpg *.mpeg *.ts"),
                ("GIF animado", "*.gif"),
                ("Vídeos", "*.mp4 *.m4v *.webm *.mkv *.mov *.avi *.wmv *.flv *.mpg *.mpeg *.ts"),
                ("WebP / APNG", "*.webp *.png *.apng"),
                ("Todos os arquivos", "*.*"),
            ],
        )
        if not src_str:
            return 0
        src = Path(src_str)

        args = argparse.Namespace(
            width=0, fps=0, quality=90, duration=0.0,
            enhance=True, target_width=2560, profile=None, add=False, replace=False,
        )

        running = brave_is_running()
        action = "add"
        if running:
            state = read_ntp_state(profile)
            can_replace = (
                not state.get("error")
                and state.get("type") == "custom_image"
                and state.get("selected")
                and (state["sanitized_dir"] / state["selected"]).is_file()
            )
            if can_replace:
                answer = messagebox.askyesnocancel(
                    APP_NAME,
                    "O Brave está aberto.\n\n"
                    "• Sim: substituir AGORA o fundo personalizado selecionado (funciona sem fechar o Brave; "
                    "depois recarregue a Nova Guia com Ctrl+R).\n"
                    "• Não: cancelar (para adicionar como um NOVO fundo na lista, feche o Brave e rode o script de novo).",
                    icon="question",
                )
                if answer is None or answer is False:
                    return 0
                action = "replace"
            else:
                messagebox.showinfo(
                    APP_NAME,
                    "O Brave está aberto e não há um fundo personalizado selecionado para substituir.\n\n"
                    "Opção 1: feche o Brave e rode o script de novo para adicionar automaticamente como novo fundo.\n"
                    "Opção 2: em Personalizar > Imagem de fundo > Usar seu próprio, envie qualquer imagem para criar o espaço "
                    "e depois rode o script novamente escolhendo substituir.",
                )
                return 0

        asset = prepare_asset(src, args)
        backups_dir = default_backups_dir()
        if action == "add":
            res = install_add(profile, asset, backups_dir)
        else:
            res = install_replace(profile, asset, backups_dir)

        if res["mode"] == "add":
            extra = (
                "O fundo já está selecionado no perfil e também aparece em Personalizar > Imagem de fundo > Usar seu próprio.\n"
                "Abra o Brave (ou uma nova guia) para ver a animação."
            )
        else:
            extra = (
                "O fundo selecionado foi substituído no mesmo arquivo.\n"
                "Recarregue a Nova Guia com Ctrl+R (ou abra uma nova guia) para ver a animação.\n"
                "Se ainda aparecer parado, feche e abra a guia novamente."
            )
        messagebox.showinfo(
            APP_NAME + " — pronto!",
            f"Arquivo preparado: {asset['description']}\n\n"
            f"Perfil: {profile['dir']} — {profile['name']}\n"
            f"Fundo: {res['name']}\n"
            f"Backup: {res['backup']}\n\n{extra}",
        )
        return 0
    except UserError as e:
        messagebox.showerror(APP_NAME, str(e))
        return 1
    except Exception as e:
        messagebox.showerror(APP_NAME, f"Erro inesperado: {e}")
        return 1
    finally:
        try:
            root.destroy()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def print_profiles_and_backgrounds(profiles: list[dict]) -> None:
    for pr in profiles:
        print(f"\nPerfil: {pr['dir']} — {pr['name']}" + ("  [último usado]" if pr["last_used"] else ""))
        st = read_ntp_state(pr)
        if st.get("error"):
            print("  ", st["error"])
            continue
        if st["type"] == "custom_image" and st["selected"]:
            print(f"  Fundo selecionado: {st['selected']}" + (" (aleatório)" if st["random"] else ""))
        elif st["type"]:
            print(f"  Tipo de fundo: {st['type']}")
        if not st["list"]:
            print("  Nenhum fundo personalizado na lista.")
        for i, name in enumerate(st["list"], 1):
            path = st["sanitized_dir"] / name
            mark = "*" if name == st["selected"] and st["type"] == "custom_image" else " "
            if path.is_file():
                info = inspect_image(path)
                if info:
                    status = f"{info['format']}, {info['frames']} quadro(s), {format_bytes(path.stat().st_size)}"
                else:
                    status = f"{format_bytes(path.stat().st_size)}"
            else:
                status = "ARQUIVO AUSENTE"
            print(f"   {mark} {i}. {name}  [{status}]")
        if st["show_background"] is False:
            print("  AVISO: 'Mostrar imagens de plano de fundo' está desativado nas preferências.")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="BraveFundoAnimado",
        description="Instala GIFs animados e vídeos como fundo da Nova Guia do Brave (Windows).",
    )
    p.add_argument("arquivo", nargs="?", help="GIF animado, WebP animado, APNG ou vídeo para usar como fundo")
    p.add_argument("--profile", help="Nome da pasta do perfil (Default, Profile 1, ...) ou nome exibido no Brave")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--add", action="store_true", help="Adiciona como NOVO fundo personalizado (exige Brave fechado)")
    mode.add_argument("--replace", action="store_true", help="Substitui o fundo personalizado selecionado (funciona com Brave aberto)")
    p.add_argument("--width", type=int, default=0,
                   help="Largura máxima do vídeo convertido em px; 0 = mantém a resolução original (padrão: 0)")
    p.add_argument("--fps", type=int, default=0,
                   help="Quadros por segundo do vídeo convertido; 0 = mantém o fps original (padrão: 0)")
    p.add_argument("--quality", type=int, default=90,
                   help="Qualidade dos WebP gerados (GIF aprimorado e vídeo), de 0 a 100 (padrão: 90)")
    p.add_argument("--duration", type=float, default=0.0,
                   help="Duração máxima do vídeo em segundos; 0 = vídeo inteiro (padrão: 0)")
    p.add_argument("--enhance", action=argparse.BooleanOptionalAction, default=True,
                   help="Amplia e dá nitidez a GIFs de baixa resolução, convertendo para WebP animado (padrão: ligado; use --no-enhance para copiar o GIF original)")
    p.add_argument("--target-width", type=int, default=2560,
                   help="Largura-alvo em px para o aprimoramento de GIFs (padrão: 2560; cobre telas 1080p/1440p com folga)")
    p.add_argument("--list", action="store_true", help="Lista perfis e fundos personalizados instalados")
    p.add_argument("--remove", metavar="ARQUIVO", help="Remove um fundo personalizado da lista (exige Brave fechado)")
    return p


def main(argv: list[str] | None = None) -> int:
    reconfigure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)

    # Sem argumento e sem ações: abre interface gráfica.
    if args.arquivo is None and not args.list and not args.remove:
        return interactive_mode()

    try:
        user_data = brave_user_data_dir()
        profiles = list_profiles(user_data)
        profile = select_profile(profiles, args.profile)

        if args.list:
            print_profiles_and_backgrounds(profiles)
            return 0

        if args.remove:
            res = remove_background(profile, args.remove, default_backups_dir())
            print(f"Fundo '{args.remove}' removido do perfil {profile['dir']} — {profile['name']}.")
            print(f"Backup das preferências: {res['backup']}")
            if res["removed_file"]:
                print("Arquivo de imagem removido da pasta sanitized_background_images.")
            print("Abra o Brave para ver a mudança.")
            return 0

        if args.width != 0 and (args.width < 160 or args.width > 7680):
            raise UserError("--width deve ser 0 (resolução original) ou estar entre 160 e 7680.")
        if args.fps != 0 and (args.fps < 1 or args.fps > 60):
            raise UserError("--fps deve ser 0 (fps original) ou estar entre 1 e 60.")
        if args.quality < 0 or args.quality > 100:
            raise UserError("--quality deve estar entre 0 e 100.")
        if args.duration < 0:
            raise UserError("--duration deve ser 0 (vídeo inteiro) ou positivo.")
        if args.target_width < 320 or args.target_width > 7680:
            raise UserError("--target-width deve estar entre 320 e 7680.")

        running = brave_is_running()
        if args.add:
            action = "add"
        elif args.replace:
            action = "replace"
        else:
            if running:
                st = read_ntp_state(profile)
                can_replace = (
                    not st.get("error")
                    and st.get("type") == "custom_image"
                    and st.get("selected")
                    and (st["sanitized_dir"] / st["selected"]).is_file()
                )
                if can_replace:
                    print("Brave está aberto: vou substituir o fundo personalizado selecionado "
                          f"({st['selected']}) — o original fica salvo em backups/.")
                    action = "replace"
                else:
                    raise UserError(
                        "O Brave está aberto e não há fundo personalizado selecionado para substituir.\n"
                        "Feche o Brave e rode o script novamente para adicionar automaticamente como novo fundo,\n"
                        "ou use --replace depois de criar um espaço em Personalizar > Imagem de fundo > Usar seu próprio."
                    )
            else:
                action = "add"

        asset = prepare_asset(Path(args.arquivo), args)
        backups_dir = default_backups_dir()
        try:
            if action == "add":
                res = install_add(profile, asset, backups_dir)
            else:
                res = install_replace(profile, asset, backups_dir)
        finally:
            if asset.get("cleanup"):
                shutil.rmtree(asset["cleanup"], ignore_errors=True)

        print(f"\nPronto! {asset['description']}")
        print(f"Perfil: {profile['dir']} — {profile['name']}")
        if res["mode"] == "add":
            print(f"Novo fundo adicionado e selecionado: {res['name']}")
            print("Ele também aparece em Personalizar > Imagem de fundo > Usar seu próprio.")
            print("Abra o Brave para ver a animação.")
        else:
            print(f"Fundo selecionado substituído: {res['name']}")
            print("Recarregue a Nova Guia com Ctrl+R (ou abra uma nova guia) para ver a animação.")
            print("Se ainda aparecer parado, feche e abra a guia novamente.")
        print(f"Backup: {res['backup']}")
        return 0
    except UserError as e:
        print(f"\nERRO: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nCancelado.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
