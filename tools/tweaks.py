# -*- coding: utf-8 -*-
r"""Tweaks reversíveis de privacidade/desempenho do Brave.

Três tipos de ajuste:
  - prefs  : chave em <perfil>\Preferences
  - local  : chave em <User Data>\Local State
  - policy : política do Brave no registro do Windows (HKCU)
Todos podem ser desfeitos com `revert` e geram backup antes de aplicar.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools import common  # noqa: E402

# id: (rótulo, tipo, chave, valor aplicado, valor padrão)
TWEAKS: dict[str, dict] = {
    "metrics": dict(
        label="Desativar telemetria de uso (métricas)",
        desc="Impede o envio de estatísticas de uso ao Brave/Chromium.",
        kind="local", path="user_experience_metrics.reporting_enabled", value=False, default=True,
    ),
    "background": dict(
        label="Fechar de verdade (sem continuar em segundo plano)",
        desc="O Brave deixa de ficar rodando depois que você fecha a janela.",
        kind="local", path="background_mode.enabled", value=False, default=True,
    ),
    "p3a": dict(
        label="Desativar P3A (telemetria anônima do Brave)",
        desc="Desliga a coleta anônima de uso do Brave.",
        kind="local", path="brave.p3a.enabled", value=False, default=True,
    ),
    "ntp_ads": dict(
        label="Esconder anúncios/patrocínio na Nova Guia",
        desc="Remove imagens patrocinadas do fundo da Nova Guia.",
        kind="prefs", path="brave.new_tab_page.show_sponsored_images", value=False, default=True,
    ),
    "ntp_news": dict(
        label="Esconder Brave News na Nova Guia",
        desc="Tira o feed de notícias da Nova Guia.",
        kind="prefs", path="brave.new_tab_page.show_brave_news", value=False, default=True,
    ),
    "ntp_vpn": dict(
        label="Esconder propaganda do VPN na Nova Guia",
        desc="Remove o cartão do Brave VPN.",
        kind="prefs", path="brave.new_tab_page.show_brave_vpn", value=False, default=True,
    ),
    "ntp_rewards": dict(
        label="Esconder Brave Rewards na Nova Guia",
        desc="Remove o cartão de Rewards.",
        kind="prefs", path="brave.new_tab_page.show_rewards", value=False, default=True,
    ),
    "ntp_together": dict(
        label="Esconder Brave Together na Nova Guia",
        desc="Remove o cartão do Together (chamadas).",
        kind="prefs", path="brave.new_tab_page.show_together", value=False, default=True,
    ),
    "ntp_stats": dict(
        label="Esconder estatísticas na Nova Guia",
        desc="Remove o contador de anúncios bloqueados/tempo economizado.",
        kind="prefs", path="brave.new_tab_page.show_stats", value=False, default=True,
    ),
    "today": dict(
        label="Desativar Brave Today",
        desc="Desliga o feed Brave Today.",
        kind="prefs", path="brave.today.opted_in", value=False, default=True,
    ),
    "media_router": dict(
        label="Desativar Chromecast/Media Router",
        desc="Não inicia o serviço de transmissão de mídia.",
        kind="prefs", path="brave.enable_media_router_on_restart", value=False, default=True,
    ),
    "ads": dict(
        label="Desativar anúncios patrocinados do Brave Ads",
        desc="Desliga anúncios patrocinados do Brave Ads.",
        kind="prefs", path="brave.brave_ads.sponsored.enabled", value=False, default=None,
    ),
}

# Políticas do Brave (registro HKCU\Software\Policies\BraveSoftware\Brave).
# O Brave as lê ao iniciar; desfaça com `revert`.
POLICIES: dict[str, dict] = {
    "pol_metrics": dict(label="Política: desativar métricas", name="MetricsReportingEnabled", value=0),
    "pol_background": dict(label="Política: sem segundo plano", name="BackgroundModeEnabled", value=0),
    "pol_media_router": dict(label="Política: sem Media Router", name="EnableMediaRouter", value=0),
    "pol_rewards": dict(label="Política: desativar Brave Rewards", name="BraveRewardsDisabled", value=1),
    "pol_wallet": dict(label="Política: desativar Brave Wallet", name="BraveWalletDisabled", value=1),
    "pol_vpn": dict(label="Política: desativar Brave VPN", name="BraveVPNDisabled", value=1),
    "pol_ai": dict(label="Política: desativar Leo (IA)", name="BraveAIChatEnabled", value=0),
    "pol_news": dict(label="Política: desativar Brave News", name="BraveNewsDisabled", value=1),
    "pol_talk": dict(label="Política: desativar Brave Talk", name="BraveTalkDisabled", value=1),
    "pol_discovery": dict(label="Política: desativar Web Discovery", name="BraveWebDiscoveryEnabled", value=0),
    "pol_p3a": dict(label="Política: desativar P3A", name="BraveP3AEnabled", value=0),
    "pol_stats": dict(label="Política: desativar stats ping", name="BraveStatsPingEnabled", value=0),
}

ALL = {**TWEAKS, **{k: {**v, "kind": "policy"} for k, v in POLICIES.items()}}

_CACHE: dict[tuple, dict] = {}


def _load_cached(path: Path) -> dict:
    """Cache invalidado automaticamente quando o arquivo muda (mtime/tamanho)."""
    try:
        st = path.stat()
    except OSError:
        return {}
    key = (str(path), st.st_mtime_ns, st.st_size)
    if key not in _CACHE:
        if len(_CACHE) > 64:
            _CACHE.clear()
        _CACHE[key] = common.load_json(path)
    return _CACHE[key]


def _policies_cached() -> dict:
    return common.reg_read_policies()


def _profile_dir(profile: str | None) -> Path:
    if not profile:
        return common.default_profile()
    ud = common.user_data_dir()
    for candidate in common.profiles():
        if candidate.name.lower() == profile.lower() or common.profile_name(candidate).lower() == profile.lower():
            return candidate
    return ud / profile


def _paths(profile_dir: Path) -> tuple[Path, Path]:
    return profile_dir / "Preferences", common.user_data_dir() / "Local State"


def current_value(entry: dict, profile_dir: Path):
    kind = entry["kind"]
    if kind == "policy":
        return _policies_cached().get(entry["name"])
    prefs_path, local_path = _paths(profile_dir)
    data = _load_cached(local_path if kind == "local" else prefs_path)
    return common.deep_get(data, entry["path"], "<ausente>")


def is_applied(tid: str, profile_dir: Path) -> bool:
    entry = ALL.get(tid)
    if not entry:
        return False
    cur = current_value(entry, profile_dir)
    if isinstance(cur, str) and cur.startswith("0x"):
        try:
            cur = int(cur, 16)
        except ValueError:
            pass
    return cur == entry["value"]


def cmd_list(profile_dir: Path) -> int:
    print("Tweaks disponíveis:\n")
    for tid, e in TWEAKS.items():
        mark = "x" if is_applied(tid, profile_dir) else " "
        print(f" [{mark}] {tid:14s} {e['label']}")
        print(f"      {e['desc']}")
    print("\nPolíticas (registro):\n")
    policies = common.reg_read_policies()
    for tid, e in POLICIES.items():
        mark = "x" if policies.get(e["name"]) == e["value"] else " "
        print(f" [{mark}] {tid:14s} {e['label']}  ({e['name']}={e['value']})")
    return 0


def cmd_status(profile_dir: Path) -> int:
    print(f"Perfil: {profile_dir}  ({common.profile_name(profile_dir)})")
    print(f"Brave aberto: {'sim' if common.brave_is_running() else 'não'}")
    applied = [t for t in ALL if is_applied(t, profile_dir)]
    print(f"Tweaks aplicados: {len(applied)} de {len(ALL)}")
    for tid in ALL:
        e = ALL[tid]
        cur = current_value(e, profile_dir)
        state = "APLICADO" if is_applied(tid, profile_dir) else "padrão  "
        print(f"  {state} {tid:14s} atual={cur!r}")
    return 0


def _ensure_closed(close: bool) -> bool:
    if not common.brave_is_running():
        return True
    if not close:
        print("O Brave está aberto. Feche-o ou use --close para fechar automaticamente.", file=sys.stderr)
        return False
    print("Fechando o Brave...")
    if not common.close_brave():
        print("Não foi possível fechar o Brave.", file=sys.stderr)
        return False
    return True


def cmd_apply(profile_dir: Path, ids: list[str], close: bool) -> int:
    ids = ids or list(ALL)
    bad = [i for i in ids if i not in ALL]
    if bad:
        print(f"Tweak(s) desconhecido(s): {', '.join(bad)}", file=sys.stderr)
        return 2
    prefs_needed = [i for i in ids if ALL[i]["kind"] != "policy"]
    if prefs_needed and not _ensure_closed(close):
        return 1

    need_prefs = any(ALL[i]["kind"] == "prefs" for i in ids)
    need_local = any(ALL[i]["kind"] == "local" for i in ids)
    prefs_path, local_path = _paths(profile_dir)
    prefs = common.load_json(prefs_path) if need_prefs and prefs_path.is_file() else {}
    local = common.load_json(local_path) if need_local and local_path.is_file() else {}
    prefs_changed = local_changed = False

    for tid in ids:
        e = ALL[tid]
        if e["kind"] == "policy":
            common.reg_set_policy(e["name"], e["value"])
            print(f"  política aplicada: {e['name']} = {e['value']}")
        elif e["kind"] == "prefs":
            common.deep_set(prefs, e["path"], e["value"])
            prefs_changed = True
            print(f"  prefs: {e['path']} = {e['value']!r}")
        else:
            common.deep_set(local, e["path"], e["value"])
            local_changed = True
            print(f"  local: {e['path']} = {e['value']!r}")

    if prefs_changed:
        bak = common.backup_file(prefs_path, f"{profile_dir.name}_Preferences_tweaks") if prefs_path.is_file() else None
        common.save_json(prefs_path, prefs)
        print(f"  backup Preferences: {bak or '(arquivo novo)'}")
    if local_changed:
        bak = common.backup_file(local_path, "LocalState_tweaks") if local_path.is_file() else None
        common.save_json(local_path, local)
        print(f"  backup Local State: {bak or '(arquivo novo)'}")
    print("\nPronto. Reinicie o Brave para as mudanças valerem.")
    return 0


def cmd_revert(profile_dir: Path, ids: list[str], close: bool) -> int:
    ids = ids or list(ALL)
    bad = [i for i in ids if i not in ALL]
    if bad:
        print(f"Tweak(s) desconhecido(s): {', '.join(bad)}", file=sys.stderr)
        return 2
    prefs_needed = [i for i in ids if ALL[i]["kind"] != "policy"]
    if prefs_needed and not _ensure_closed(close):
        return 1
    need_prefs = any(ALL[i]["kind"] == "prefs" for i in ids)
    need_local = any(ALL[i]["kind"] == "local" for i in ids)
    prefs_path, local_path = _paths(profile_dir)
    prefs = common.load_json(prefs_path) if need_prefs and prefs_path.is_file() else {}
    local = common.load_json(local_path) if need_local and local_path.is_file() else {}
    prefs_changed = local_changed = False
    for tid in ids:
        e = ALL[tid]
        if e["kind"] == "policy":
            common.reg_del_policy(e["name"])
            print(f"  política removida: {e['name']}")
        else:
            target = local if e["kind"] == "local" else prefs
            if e["default"] is None:
                common.deep_del(target, e["path"])
            else:
                common.deep_set(target, e["path"], e["default"])
            print(f"  revertido: {e['path']} -> {e['default']!r}")
            if e["kind"] == "local":
                local_changed = True
            else:
                prefs_changed = True
    if prefs_changed:
        bak = common.backup_file(prefs_path, f"{profile_dir.name}_Preferences_tweaks_revert") if prefs_path.is_file() else None
        common.save_json(prefs_path, prefs)
        print(f"  backup Preferences: {bak or '(arquivo novo)'}")
    if local_changed:
        bak = common.backup_file(local_path, "LocalState_tweaks_revert") if local_path.is_file() else None
        common.save_json(local_path, local)
        print(f"  backup Local State: {bak or '(arquivo novo)'}")
    print("\nPronto. Reinicie o Brave.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tweaks", description="Tweaks reversíveis do Brave.")
    parser.add_argument("action", nargs="?", default="list",
                        choices=["list", "status", "apply", "revert"])
    parser.add_argument("ids", nargs="*", help="IDs dos tweaks (padrão: todos)")
    parser.add_argument("--profile", help="Pasta do perfil (Default, Profile 1...)")
    parser.add_argument("--close", action="store_true", help="Fecha o Brave automaticamente")
    args = parser.parse_args(argv)
    try:
        profile_dir = _profile_dir(args.profile)
        if args.action == "list":
            return cmd_list(profile_dir)
        if args.action == "status":
            return cmd_status(profile_dir)
        if args.action == "apply":
            return cmd_apply(profile_dir, args.ids, args.close)
        return cmd_revert(profile_dir, args.ids, args.close)
    except common.BraveError as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 1
    except (OSError, ValueError) as e:
        print(f"ERRO: não foi possível ler/gravar os dados do Brave: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
