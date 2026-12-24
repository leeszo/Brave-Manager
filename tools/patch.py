#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BravePatchFundoAnimado — patch nativo do Brave (Windows) para aceitar GIF/WebP/APNG
animados direto em Personalizar > Imagem de fundo > Usar seu próprio.

Problema: em CustomBackgroundFileManager::SanitizeAndSaveImage o Brave decodifica
a imagem enviada e a regrava como PNG estático (SaveImageAsPNG), matando a animação.
Este patch troca apenas essa função por um stub que grava os bytes originais
enviados em sanitized_background_images (com sufixo -N em caso de colisão de nome)
e chama o callback com o caminho final, exatamente como o Brave espera.

Versão suportada: Brave 159.1.101.67 (chrome.dll x64).
O patch fica gravado em uma nova seção ".stub" do chrome.dll; o original é salvo
em backups/chrome.dll.<versao>.original e pode ser restaurado com --restore.
Atualizações do Brave substituem o chrome.dll e desfazem o patch: rode de novo.

Uso:
  BravePatchFundoAnimado.cmd                (menu simples: status + aplicar/restaurar)
  BravePatchFundoAnimado.cmd --status
  BravePatchFundoAnimado.cmd --apply
  BravePatchFundoAnimado.cmd --restore
"""

from __future__ import annotations

import argparse
import base64
import ctypes
import hashlib
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

APP_NAME = "BravePatchFundoAnimado"
SUPPORTED_VERSION = "159.1.101.67"
ORIGINAL_SHA256 = "e040a71448b7e8f88f66606819c2a4bd92801c358f20ee6eeb96a4030374cc2d"
ORIGINAL_SIZE = 343664208

PREFERRED_BASE = 0x180000000
ENTRY_RVA = 0x3A5AB20
ENTRY_ORIG = bytes.fromhex("4157415641554154565755534883ec78")
NEW_SEC_RVA = 0x14A69000
NEW_SEC_NAME = b".stub\x00\x00\x00"
EXPECTED_SECTIONS = 15
EXPECTED_SIZE_OF_IMAGE = 0x14A69000
STUB_TAG = b"U1VWV0FUQVVBVkFXSIHsiBAAAEyNPeb"  # prefixo em base64 (checado abaixo)

# Stub montado com NASM (origem 0x194a69000 = base preferida + NEW_SEC_RVA).
STUB_B64 = (
    "U1VWV0FUQVVBVkFXSIHsiBAAAEyNPeb///9JidZMiYQkUBAAAEEPtkEXqIB1C02JzIPgf0GJxesHTYshTYtpCEEPtkAXqIB1CkyJxoPgf4nF6wdJizBJi2gITYXtD4RIAgAASIXtD4Q/AgAASIH96AMAAA+DMgIAAEmB/f///38PhyUCAABIjXwkUEiJ6fNmpWbHBwAASI1MJFBB/5cwWx//g/j/D4QiAQAARTHSSYnrSf/LeBVCD7cEXmaD+Fx0BmaD+C916k2NUwFIietJietJ/8tNOdN+DkIPtwReZoP4LnXtTInbvwEAAABMjYQkUAgAADHJSDnZfQ4PtwROZkGJBEhI/8Hr7WZBxwRYLQBMjUsBTI1cJDhIifhBugoAAAAx0kn38oDCMEn/y0GIE0iFwHXtSI1MJDhJOctzEUEPthNmQ4kUSEn/w0n/wevqSInZSDnpfRcPtwROSInKSCnaTAHKZkGJBFBI/8Hr5E2Jykkp2kkB6kmB+ugDAAAPgyYBAABmQ8cEUAAATIlUJDhMicFB/5cwWx//g/j/dRhIi2wkOEjHRCRAAQAAAEiNvCRQCAAA6yNI/8dIgf+ghgEAD4Ik////6d4AAABIx0QkQAAAAABIjXwkUEiJfCRISIn5ugAAAEBBuAcAAABFMcnHRCQgAgAAAMdEJCiAAAAASMdEJDAAAAAAQf+XYFgf/0iD+P8PhJAAAABIicNIidlMieJFiehMjUwkGEjHRCQgAAAAAEH/l9BjH/+FwHQVi0QkGEw56HUMSInZQf+XCFgf/+sYSInZQf+XCFgf/0iLTCRIQf+X+Fgf/+s+SIN8JEAAdQpIi7wkUBAAAOtASI2EJFAIAABIiQQkSIlsJAhIiehIuQAAAAAAAACASAnISIlEJBBIjTwk6xQxwEiJBCRIiUQkCEiJRCQQSI08JEmLHkiF23RtSccGAAAAAEiLQwhIifpIidlB/5fY3B7/8P8LdVBIi0MQSY2PcFzo8kg5yHQMSInZQf+X2Nwe/+s0SItLKEiFyXUPukgAAABIidnoWsyZ8Osc8P8JdQq6CAAAAOhJzJnwukgAAABIidnoPMyZ8EiBxIgQAABBX0FeQV1BXF9eXVvD"
)
STUB = base64.b64decode(STUB_B64)

CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class PatchError(Exception):
    pass


def reconfigure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def format_bytes(n: int) -> str:
    value = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{n} B"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(4 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def brave_is_running() -> bool:
    try:
        out = subprocess.run(
            ["tasklist", "/NH"], capture_output=True, text=True,
            creationflags=CREATE_NO_WINDOW, timeout=15,
        )
        # ignora os serviços BraveCrashHandler/64, que ficam rodando em sessão 0
        return bool(re.search(r"(?im)^brave(?!crashhandler)[^\s]*\.exe\s", out.stdout or ""))
    except Exception:
        return False


def data_dirs() -> list[Path]:
    roots = []
    for env in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        base = os.environ.get(env)
        if not base:
            continue
        roots.append(Path(base) / "BraveSoftware" / "Brave-Browser" / "Application")
        roots.append(Path(base) / "BraveSoftware" / "Brave-Browser-Beta" / "Application")
        roots.append(Path(base) / "BraveSoftware" / "Brave-Browser-Nightly" / "Application")
    return roots


def version_key(name: str):
    parts = []
    for piece in name.split("."):
        try:
            parts.append(int(piece))
        except ValueError:
            parts.append(-1)
    return tuple(parts)


def find_chrome_dll(explicit: str | None) -> tuple[Path, str]:
    if explicit:
        p = Path(explicit).expanduser().resolve()
        if not p.is_file():
            raise PatchError(f"Arquivo não encontrado: {p}")
        return p, p.parent.name

    candidates = []
    for root in data_dirs():
        if not root.is_dir():
            continue
        for child in root.iterdir():
            if child.is_dir() and (child / "chrome.dll").is_file():
                candidates.append((child / "chrome.dll", child.name))
        direct = root / "chrome.dll"
        if direct.is_file():
            candidates.append((direct, root.name))
    if not candidates:
        raise PatchError(
            "Não encontrei o chrome.dll do Brave instalado.\n"
            "Verifique se o Brave está instalado ou passe o caminho com --dll."
        )
    candidates.sort(key=lambda item: (item[1] == SUPPORTED_VERSION, version_key(item[1])), reverse=True)
    return candidates[0]


# ---------------------------------------------------------------------------
# Leitura/escrita do PE (somente o necessário, sem dependências externas)
# ---------------------------------------------------------------------------

def parse_pe(data: bytes | bytearray) -> dict:
    if len(data) < 0x100 or data[:2] != b"MZ":
        raise PatchError("O arquivo não parece ser um PE válido (assinatura MZ ausente).")
    e_lfanew = struct.unpack_from("<I", data, 0x3C)[0]
    if data[e_lfanew:e_lfanew + 4] != b"PE\x00\x00":
        raise PatchError("Cabeçalho PE inválido.")
    machine, num_sec = struct.unpack_from("<HH", data, e_lfanew + 4)
    if machine != 0x8664:
        raise PatchError("chrome.dll não é x64 (machine inesperada).")
    size_opt = struct.unpack_from("<H", data, e_lfanew + 20)[0]
    opt = e_lfanew + 24
    magic = struct.unpack_from("<H", data, opt)[0]
    if magic != 0x20B:
        raise PatchError("Optional header não é PE32+.")
    image_base = struct.unpack_from("<Q", data, opt + 24)[0]
    sec_align, file_align = struct.unpack_from("<II", data, opt + 32)
    size_of_image, size_of_headers = struct.unpack_from("<II", data, opt + 56)
    sec_tab = opt + size_opt
    sections = []
    for i in range(num_sec):
        off = sec_tab + 40 * i
        name = bytes(data[off:off + 8])
        vsize, va, rsize, raw = struct.unpack_from("<IIII", data, off + 8)
        chars = struct.unpack_from("<I", data, off + 36)[0]
        sections.append({
            "index": i, "header_off": off, "name": name, "vsize": vsize,
            "va": va, "rsize": rsize, "raw": raw, "chars": chars,
        })
    return {
        "e_lfanew": e_lfanew, "num_sec": num_sec, "size_opt": size_opt, "opt": opt,
        "image_base": image_base, "sec_align": sec_align, "file_align": file_align,
        "size_of_image": size_of_image, "size_of_headers": size_of_headers,
        "sec_tab": sec_tab, "sections": sections,
    }


def rva_to_offset(pe: dict, rva: int) -> int:
    for s in pe["sections"]:
        span = max(s["vsize"], s["rsize"])
        if s["va"] <= rva < s["va"] + span:
            return s["raw"] + (rva - s["va"])
    raise PatchError(f"RVA {rva:#x} não pertence a nenhuma seção.")


def align_up(value: int, alignment: int) -> int:
    return (value + alignment - 1) // alignment * alignment


def classify(data: bytes | bytearray) -> dict:
    pe = parse_pe(data)
    entry_off = rva_to_offset(pe, ENTRY_RVA)
    entry = bytes(data[entry_off:entry_off + 16])

    stub_sec = None
    for s in pe["sections"]:
        if s["name"].rstrip(b"\x00") == b".stub":
            stub_sec = s
            break

    if entry[:len(ENTRY_ORIG)] == ENTRY_ORIG:
        return {"state": "original", "pe": pe, "entry_off": entry_off,
                "sha256": hashlib.sha256(data).hexdigest()}
    if entry[0] == 0xE9 and len(entry) >= 5:
        rel = struct.unpack_from("<i", entry, 1)[0]
        target = ENTRY_RVA + 5 + rel
        if target == NEW_SEC_RVA and stub_sec is not None:
            raw = stub_sec["raw"]
            got = bytes(data[raw:raw + len(STUB)])
            if got == STUB:
                return {"state": "patched", "pe": pe, "entry_off": entry_off,
                        "stub_sec": stub_sec}
        return {"state": "unknown", "pe": pe, "entry_off": entry_off,
                "reason": "jmp no início de SanitizeAndSaveImage, mas seção .stub ausente ou diferente"}
    return {"state": "unknown", "pe": pe, "entry_off": entry_off,
            "reason": "bytes iniciais de SanitizeAndSaveImage não reconhecidos"}


def build_patched(original: bytes) -> bytes:
    cls = classify(original)
    if cls["state"] != "original":
        raise PatchError("O chrome.dll não está no estado original esperado.")
    pe = cls["pe"]
    data = bytearray(original)

    if len(original) != ORIGINAL_SIZE:
        raise PatchError("Tamanho do chrome.dll diferente do esperado para o Brave 159.1.101.67.")
    if cls["sha256"] != ORIGINAL_SHA256:
        raise PatchError("Conteúdo do chrome.dll diferente da build suportada (159.1.101.67).")
    if pe["num_sec"] != EXPECTED_SECTIONS:
        raise PatchError("Número de seções inesperado.")
    if pe["size_of_image"] != EXPECTED_SIZE_OF_IMAGE or NEW_SEC_RVA != pe["size_of_image"]:
        raise PatchError("SizeOfImage/layout inesperado.")
    if pe["image_base"] != PREFERRED_BASE:
        raise PatchError("ImageBase inesperado.")

    last = pe["sections"][-1]
    if align_up(last["va"] + last["vsize"], pe["sec_align"]) != NEW_SEC_RVA:
        raise PatchError("Fim da última seção não coincide com a nova seção.")

    new_hdr = pe["sec_tab"] + 40 * pe["num_sec"]
    if new_hdr + 40 > pe["size_of_headers"]:
        raise PatchError("Sem espaço para novo cabeçalho de seção.")
    if any(data[new_hdr:new_hdr + 40]):
        raise PatchError("Área do novo cabeçalho de seção não está vazia.")

    raw_ptr = align_up(len(data), pe["file_align"])
    raw_size = align_up(len(STUB), pe["file_align"])
    new_vsize = len(STUB)

    header = bytearray(40)
    header[0:8] = NEW_SEC_NAME
    struct.pack_into("<I", header, 8, new_vsize)
    struct.pack_into("<I", header, 12, NEW_SEC_RVA)
    struct.pack_into("<I", header, 16, raw_size)
    struct.pack_into("<I", header, 20, raw_ptr)
    struct.pack_into("<I", header, 36, 0x60000020)  # CODE | EXECUTE | READ
    data[new_hdr:new_hdr + 40] = header

    struct.pack_into("<H", data, pe["e_lfanew"] + 6, pe["num_sec"] + 1)
    new_size_of_image = align_up(NEW_SEC_RVA + new_vsize, pe["sec_align"])
    struct.pack_into("<I", data, pe["opt"] + 56, new_size_of_image)

    data.extend(b"\x00" * (raw_ptr - len(data)))
    data.extend(STUB)
    data.extend(b"\x00" * (raw_size - len(STUB)))

    entry_off = cls["entry_off"]
    rel = NEW_SEC_RVA - (ENTRY_RVA + 5)
    data[entry_off:entry_off + 5] = b"\xE9" + struct.pack("<i", rel)

    out = bytes(data)
    check = classify(out)
    if check["state"] != "patched":
        raise PatchError("Falha na verificação interna do patch gerado.")
    return out


# ---------------------------------------------------------------------------
# Backup / permissões
# ---------------------------------------------------------------------------

def backups_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "backups"
    return Path(__file__).resolve().parent.parent / "backups"


def backup_path_for(version: str) -> Path:
    return backups_dir() / f"chrome.dll.{version}.original"


def write_bytes_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp-bravepatch", dir=str(path.parent))
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass


def dir_writable_for(path: Path) -> bool:
    try:
        fd, tmp_name = tempfile.mkstemp(prefix=".bravepatch-test-", dir=str(path.parent))
        os.close(fd)
        os.unlink(tmp_name)
        return True
    except OSError:
        return False


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def relaunch_elevated(argv: list[str]) -> bool:
    script = str(Path(__file__).resolve())
    params = subprocess.list2cmdline([sys.executable, script, *argv])
    try:
        rc = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, params, str(Path(__file__).resolve().parent.parent), 1
        )
        return int(rc) > 32
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Ações
# ---------------------------------------------------------------------------

def gather_status(dll: Path, version: str) -> dict:
    data = dll.read_bytes()
    cls = classify(data)
    sha = hashlib.sha256(data).hexdigest() if cls["state"] == "original" else None
    info = {
        "dll": dll, "version": version, "size": len(data),
        "state": cls["state"], "reason": cls.get("reason"),
        "sha256": sha, "supported_version": version == SUPPORTED_VERSION,
        "supported_build": sha == ORIGINAL_SHA256 if sha else False,
        "running": brave_is_running(),
        "writable": dir_writable_for(dll),
        "backup": backup_path_for(version),
    }
    info["backup_exists"] = info["backup"].is_file()
    return info


def print_status(info: dict) -> None:
    print(f"Brave instalado: {info['dll']}")
    print(f"Versão detectada: {info['version']}  (suportada: {SUPPORTED_VERSION})")
    print(f"Tamanho do chrome.dll: {format_bytes(info['size'])}")
    st = info["state"]
    if st == "original":
        if info["supported_version"] and info["supported_build"]:
            print("Estado: ORIGINAL — build suportada, pronto para aplicar o patch.")
        else:
            print("Estado: ORIGINAL — porém esta build NÃO é a suportada (159.1.101.67).")
            if info["sha256"]:
                print(f"  SHA-256: {info['sha256']}")
            print("  O patch não será aplicado nesta versão.")
    elif st == "patched":
        print("Estado: PATCH APLICADO — o Brave aceita GIF/WebP/APNG animados direto no upload.")
    else:
        print(f"Estado: DESCONHECIDO ({info.get('reason') or 'não reconhecido'})")
    print(f"Backup do original: {'sim — ' + str(info['backup']) if info['backup_exists'] else 'não existe ainda'}")
    if info["running"]:
        print("Aviso: o Brave está aberto agora (feche-o antes de aplicar ou restaurar).")
    if not info["writable"] and not is_admin():
        print("Permissão: será necessário executar como administrador.")


def ensure_no_brave(force_running: bool) -> None:
    if brave_is_running() and not force_running:
        raise PatchError(
            "O Brave está aberto. Feche todas as janelas do Brave e rode de novo.\n"
            "(Ele precisa ser fechado para liberar o chrome.dll.)"
        )


def do_apply(dll: Path, version: str, args) -> int:
    ensure_no_brave(getattr(args, "force_running", False))
    data = dll.read_bytes()
    cls = classify(data)
    if cls["state"] == "patched":
        print("O patch já está aplicado neste chrome.dll. Nada a fazer.")
        return 0
    if cls["state"] != "original":
        raise PatchError(f"chrome.dll em estado inesperado: {cls.get('reason')}")
    if version != SUPPORTED_VERSION:
        raise PatchError(
            f"Versão do Brave não suportada: {version} (suportada: {SUPPORTED_VERSION}).\n"
            "Atualizações do Brave mudam o chrome.dll; este patch precisa ser refeito para a nova versão."
        )
    if cls["sha256"] != ORIGINAL_SHA256:
        raise PatchError(
            "O chrome.dll não corresponde à build suportada (159.1.101.67).\n"
            "O patch foi cancelado por segurança."
        )

    if not dir_writable_for(dll) and not getattr(args, "no_elevate", False):
        print("Sem permissão de escrita na pasta do Brave; abrindo novamente como administrador...")
        argv = [a for a in sys.argv[1:]]
        if "--apply" not in argv:
            argv.insert(0, "--apply")
        if relaunch_elevated(argv):
            return 0
        raise PatchError(
            "Não foi possível elevar a permissão automaticamente.\n"
            "Clique com o botão direito em BravePatchFundoAnimado.cmd e escolha 'Executar como administrador'."
        )

    print("Gerando chrome.dll corrigido...")
    patched = build_patched(data)

    backup = backup_path_for(version)
    if backup.is_file() and sha256_file(backup) == ORIGINAL_SHA256:
        print(f"Backup existente aproveitado: {backup}")
    else:
        print(f"Salvando backup do chrome.dll original ({format_bytes(len(data))}) em: {backup}")
        write_bytes_atomic(backup, data)
        if sha256_file(backup) != ORIGINAL_SHA256:
            raise PatchError("Falha ao verificar o backup gerado; patch cancelado.")

    print(f"Gravando chrome.dll corrigido ({format_bytes(len(patched))})...")
    try:
        write_bytes_atomic(dll, patched)
    except PermissionError:
        raise PatchError(
            "Sem permissão para gravar o chrome.dll. Execute como administrador e com o Brave fechado."
        )

    if classify(dll.read_bytes())["state"] != "patched":
        raise PatchError("A verificação após gravar falhou.")

    print("\nPatch aplicado com sucesso!")
    print("Abra o Brave e teste: Personalizar > Imagem de fundo > Usar seu próprio > escolha um GIF animado.")
    print("O GIF deve aparecer animado na Nova Guia sem precisar de script depois.")
    print("Observação: quando o Brave se atualizar, o chrome.dll será substituído e o patch será desfeito;")
    print("basta rodar este mesmo arquivo novamente após a atualização.")
    return 0


def do_restore(dll: Path, version: str, args) -> int:
    ensure_no_brave(getattr(args, "force_running", False))
    backup = backup_path_for(version)
    if not backup.is_file():
        # Tenta localizar qualquer backup desta versão
        candidates = sorted(backups_dir().glob(f"chrome.dll.{version}*.original"))
        if candidates:
            backup = candidates[-1]
        else:
            raise PatchError(
                f"Backup do chrome.dll original não encontrado em {backup}.\n"
                "Não é possível restaurar automaticamente."
            )

    data = dll.read_bytes()
    cls = classify(data)
    if cls["state"] == "original":
        print("O chrome.dll já está no estado original. Nada a fazer.")
        return 0

    if not dir_writable_for(dll) and not getattr(args, "no_elevate", False):
        print("Sem permissão de escrita na pasta do Brave; abrindo novamente como administrador...")
        argv = [a for a in sys.argv[1:]]
        if "--restore" not in argv:
            argv.insert(0, "--restore")
        if relaunch_elevated(argv):
            return 0
        raise PatchError(
            "Não foi possível elevar a permissão automaticamente.\n"
            "Execute BravePatchFundoAnimado.cmd como administrador."
        )

    original = backup.read_bytes()
    if classify(original)["state"] != "original":
        raise PatchError("O arquivo de backup não parece ser o chrome.dll original.")
    print(f"Restaurando chrome.dll original a partir de: {backup}")
    try:
        write_bytes_atomic(dll, original)
    except PermissionError:
        raise PatchError(
            "Sem permissão para gravar o chrome.dll. Execute como administrador e com o Brave fechado."
        )
    if classify(dll.read_bytes())["state"] != "original":
        raise PatchError("A verificação após restaurar falhou.")
    print("\nchrome.dll original restaurado com sucesso.")
    return 0


def main(argv: list[str] | None = None) -> int:
    reconfigure_stdio()
    parser = argparse.ArgumentParser(
        prog=APP_NAME,
        description="Aplica/restaura o patch nativo do Brave que aceita GIF/WebP/APNG animados no upload de fundo da Nova Guia.",
    )
    parser.add_argument("--dll", help="Caminho do chrome.dll (avançado; padrão: detecta a instalação do Brave)")
    parser.add_argument("--status", action="store_true", help="Mostra o estado atual do patch")
    parser.add_argument("--apply", action="store_true", help="Aplica o patch (exige Brave fechado)")
    parser.add_argument("--restore", action="store_true", help="Restaura o chrome.dll original (exige Brave fechado)")
    parser.add_argument("--force-running", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--no-elevate", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    try:
        dll, version = find_chrome_dll(args.dll)
        if args.status:
            print_status(gather_status(dll, version))
            return 0
        if args.apply:
            return do_apply(dll, version, args)
        if args.restore:
            return do_restore(dll, version, args)

        # Sem ação: menu simples (bom para duplo clique no .cmd)
        info = gather_status(dll, version)
        print_status(info)
        print()
        if info["state"] == "patched":
            try:
                ans = input("Deseja restaurar o chrome.dll original? [s/N] ").strip().lower()
            except EOFError:
                return 0
            if ans in ("s", "sim", "y", "yes"):
                return do_restore(dll, version, args)
            print("Nada foi alterado.")
            return 0
        if info["state"] == "original" and info["supported_version"] and info["supported_build"]:
            try:
                ans = input("Deseja aplicar o patch agora? [s/N] ").strip().lower()
            except EOFError:
                return 0
            if ans in ("s", "sim", "y", "yes"):
                return do_apply(dll, version, args)
            print("Nada foi alterado.")
            return 0
        print("Esta instalação não é a build suportada; nenhuma alteração será feita.")
        return 1
    except PatchError as e:
        print(f"\nERRO: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
