# Catálogo de tweaks e flags

Tudo abaixo é reversível: `BraveManager.cmd tweaks revert` / `flags revert`.
Backups ficam em `backups/`.

## Tweaks (`tools/tweaks.py`)

| ID | Onde | O que faz |
|---|---|---|
| `metrics` | Local State | desliga telemetria de uso |
| `background` | Local State | Brave não fica aberto em segundo plano |
| `p3a` | Local State | desliga P3A |
| `ntp_ads` | Preferences | esconde patrocínio da Nova Guia |
| `ntp_news` | Preferences | esconde Brave News |
| `ntp_vpn` | Preferences | esconde cartão do VPN |
| `ntp_rewards` | Preferences | esconde Rewards |
| `ntp_together` | Preferences | esconde Together |
| `ntp_stats` | Preferences | esconde estatísticas |
| `today` | Preferences | desliga Brave Today |
| `media_router` | Preferences | desliga Chromecast/Media Router |
| `ads` | Preferences | desliga ads patrocinados |

Políticas (registro `HKCU\Software\Policies\BraveSoftware\Brave`):

`pol_metrics`, `pol_background`, `pol_media_router`, `pol_rewards`, `pol_wallet`,
`pol_vpn`, `pol_ai`, `pol_news`, `pol_talk`, `pol_discovery`, `pol_p3a`, `pol_stats`.

Ver o que está ativo:

```bat
BraveManager.cmd tweaks status
```

Aplicar só alguns:

```bat
BraveManager.cmd tweaks apply metrics background --close
```

## Flags (`tools/flags.py`)

Ficam em `Local State > browser.enabled_labs_experiments` (as mesmas de `brave://flags`).

| ID | Flag | Efeito |
|---|---|---|
| `gpu_raster` | `enable-gpu-rasterization` | rasterização na GPU |
| `zero_copy` | `enable-zero-copy` | menos cópias de memória |
| `ignore_blocklist` | `ignore-gpu-blocklist` | força GPU na lista negra |
| `canvas_oop` | `canvas-oop-rasterization` | canvas fora do processo |
| `parallel_dl` | `enable-parallel-downloading` | download em várias conexões |
| `quic` | `enable-quic` | HTTP/3 |
| `smooth_off` | `smooth-scrolling` | rolagem instantânea |

> Flags são experimentais: se algo estranhar, `flags revert` resolve.
> O índice `@1` = habilitado e `@2` = desabilitado; confira em `brave://flags`.

## NOIR (`tools/noir.py`)

Modifica:

- `brave.darker_mode = true`
- `browser.theme.color_scheme2 = 2`
- `browser.theme.follows_system_colors = false`
- Windows: `AppsUseLightTheme = 0`, `SystemUsesLightTheme = 0`

Os valores originais vão para `backups/noir_original_*.json` e o `revert` restaura tudo.
