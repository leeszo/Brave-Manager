# -*- coding: utf-8 -*-
"""Backup manual do estado do Brave, com data e manifesto detalhado.

Guarda Preferences, Local State e os fundos personalizados do perfil
em backups/manual/<data-hora>/manifest.json + arquivos.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path

from tools import common

ROOT = common.ROOT
SNAP_ROOT = ROOT / "backups" / "manual"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _collect() -> list[tuple[Path, Path]]:
    """(origem, caminho relativo ao User Data)."""
    ud = common.user_data_dir()
    profile = common.default_profile()
    files: list[tuple[Path, Path]] = [
        (profile / "Preferences", Path(profile.name) / "Preferences"),
        (profile / "Secure Preferences", Path(profile.name) / "Secure Preferences"),
        (ud / "Local State", Path("Local State")),
    ]
    san = profile / "sanitized_background_images"
    if san.is_dir():
        for f in sorted(san.iterdir()):
            if f.is_file():
                files.append((f, Path(profile.name) / "sanitized_background_images" / f.name))
    return [(src, rel) for src, rel in files if src.is_file()]


def create(tag: str = "manual") -> dict:
    ts = datetime.now()
    base = ts.strftime("%Y%m%d-%H%M%S")
    snap_id, n = base, 2
    while (SNAP_ROOT / snap_id).exists():
        snap_id = f"{base}-{n}"
        n += 1
    dest = SNAP_ROOT / snap_id
    dest.mkdir(parents=True, exist_ok=False)
    files_meta = []
    total = 0
    for src, rel in _collect():
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, target)
        size = target.stat().st_size
        total += size
        files_meta.append({"path": rel.as_posix(), "size": size, "sha256": _sha256(target)})
    manifest = {
        "id": snap_id,
        "created": ts.isoformat(timespec="seconds"),
        "tag": tag,
        "profile": common.default_profile().name,
        "profile_name": common.profile_name(common.default_profile()),
        "brave_version": _brave_version(),
        "total_bytes": total,
        "files": files_meta,
    }
    (dest / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def _brave_version() -> str:
    exe = common.brave_exe()
    if not exe:
        return "?"
    versions = [p.name for p in exe.parent.iterdir() if p.is_dir() and (p / "chrome.dll").is_file()]
    versions.sort(key=lambda s: [int(x) if x.isdigit() else -1 for x in s.split(".")])
    return versions[-1] if versions else "?"


def list_snapshots() -> list[dict]:
    if not SNAP_ROOT.is_dir():
        return []
    result = []
    for d in sorted(SNAP_ROOT.iterdir(), reverse=True):
        manifest = d / "manifest.json"
        if d.is_dir() and manifest.is_file():
            try:
                result.append(json.loads(manifest.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError):
                continue
    return result


def restore(snapshot_id: str) -> dict:
    snap = SNAP_ROOT / snapshot_id
    manifest_path = snap / "manifest.json"
    if not manifest_path.is_file():
        raise common.BraveError(f"Snapshot não encontrado: {snapshot_id}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    ud = common.user_data_dir()
    restored = 0
    for item in manifest.get("files", []):
        rel = item.get("path", "")
        src = snap / rel
        dst = ud / rel
        # nunca restaura nada fora da pasta de dados do Brave
        try:
            src.resolve().relative_to(snap.resolve())
            dst.resolve().relative_to(ud.resolve())
        except (ValueError, OSError):
            continue
        if not src.is_file():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        restored += 1
    return {"id": snapshot_id, "restored": restored, "manifest": manifest}


def prune(days: float = 30) -> dict:
    """Remove backups automáticos e snapshots manuais mais antigos que `days` dias."""
    cutoff = datetime.now().timestamp() - float(days) * 86400
    removed_files = 0
    removed_snaps = 0
    backups = common.BACKUPS
    if backups.is_dir():
        for f in backups.glob("*"):
            if f.is_file():
                try:
                    if f.stat().st_mtime < cutoff:
                        f.unlink()
                        removed_files += 1
                except OSError:
                    continue
    if SNAP_ROOT.is_dir():
        for d in SNAP_ROOT.iterdir():
            if not d.is_dir():
                continue
            created = None
            manifest = d / "manifest.json"
            if manifest.is_file():
                try:
                    created = datetime.fromisoformat(
                        json.loads(manifest.read_text(encoding="utf-8")).get("created", "")).timestamp()
                except (OSError, ValueError, json.JSONDecodeError):
                    created = None
            if created is None:
                try:
                    created = d.stat().st_mtime
                except OSError:
                    continue
            if created < cutoff:
                try:
                    shutil.rmtree(d)
                    removed_snaps += 1
                except OSError:
                    continue
    return {"files": removed_files, "snapshots": removed_snaps}


def total_size() -> int:
    if not SNAP_ROOT.is_dir():
        return 0
    return sum(f.stat().st_size for f in SNAP_ROOT.rglob("*") if f.is_file())
