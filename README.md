<div align="center">

<img src="docs/banner.png" alt="Brave Manager ? NOIR, CLARO e BRAVE" width="100%">

**Controle pixelado do Brave no Windows: fundo animado na Nova Guia, patch nativo, tweaks, flags, tema NOIR, simulador e backups com SHA-256.**

Windows 10/11 ? Python 3.10+ ? Licen?a MIT ? v2.2

[Recursos](#recursos) ? [Temas](#temas) ? [Capturas](#capturas) ? [Como usar](#como-usar) ? [Guias](#guias) ? [Releases](https://github.com/leeszo/Brave-Manager/releases)

</div>

---

O **Brave Manager** re?ne em um app desktop o que antes eram v?rios scripts: fundo animado na Nova Guia, patch nativo do `chrome.dll`, 24 tweaks de privacidade, 7 flags experimentais, tema NOIR, simulador e diagn?stico do perfil. Roda local no Windows, sem conta, servidor ou telemetria.

> **Aten??o ? patch nativo:** altera o `chrome.dll` e s? aceita a build validada por SHA-256; o app recusa qualquer outra. Atualiza??es do Brave desfazem o patch; o restante do app n?o toca em bin?rios.

## Temas

O seletor **TEMA DO APP** no rodap? da sidebar troca a interface na hora:

| Tema | Visual |
| --- | --- |
| **NOIR** (padr?o) | Preto puro, branco e cinzas, arte Pixel King em bokeh. |
| **CLARO** | Papel claro, detalhes em lima, arte em tons pastel. |
| **BRAVE** | Grafite escuro com laranja e vermelho da identidade do Brave. |

A escolha fica salva em `%LOCALAPPDATA%\Brave Manager\tema.txt`; `python app_main.py --theme claro` abre em um tema sem gravar. O tema da interface ? independente do m?dulo **TEMA NOIR**, que aplica preto puro dentro do Brave e no tema escuro do Windows.

## Recursos

- **Fundo animado** ? GIF, WebP, APNG ou v?deo na Nova Guia, upscale at? 2560 px e WebP q90.
- **Patch nativo** ? libera GIF animado no upload do `chrome.dll`, com SHA-256 e RESTAURAR pelo backup.
- **24 tweaks + 7 flags** ? privacidade, desempenho e `brave://flags`, com chave e efeito antes de aplicar.
- **Tema NOIR no Brave** ? revers?vel pelos backups `noir_original_*.json`.
- **Simulador, config, DOCTOR, FILTROS e HIST?RICO** ? pr?via da Nova Guia, cat?logo de chaves e diagn?stico.
- **Backups com manifesto** ? data, perfil, vers?o, tamanho e SHA-256; restaurar cria outro snapshot antes.

## Capturas

| Home ? NOIR | Home ? CLARO | Home ? BRAVE |
| :---: | :---: | :---: |
| <img src="docs/screenshots/home.png" alt="Home no tema NOIR" width="280"> | <img src="docs/screenshots/claro.png" alt="Home no tema CLARO" width="280"> | <img src="docs/screenshots/brave.png" alt="Home no tema BRAVE" width="280"> |

| Tema NOIR (no Brave) | Simulador |
| :---: | :---: |
| <img src="docs/screenshots/noir.png" alt="P?gina Tema NOIR" width="360"> | <img src="docs/screenshots/simulador.png" alt="Simulador da Nova Guia" width="360"> |

## Como usar

1. Baixe em **Code ? Download ZIP** ou `git clone https://github.com/leeszo/Brave-Manager.git`.
2. Abra `BraveManagerApp.cmd` (Python 3.10+ com `pillow` e `imageio-ffmpeg`) ou rode `build_exe.cmd` para gerar `dist\Brave Manager.exe`.
3. Escolha um m?dulo na sidebar ou pelos atalhos da Home; feche o Brave quando a p?gina pedir.
4. Use **RESTAURAR / REVERTER** para voltar atr?s ? cada opera??o fica em `logs/activity.jsonl`, e os backups autom?ticos em `backups/`.

`F5` rel? a p?gina, `Ctrl+1?9` navega entre os m?dulos e `BraveManager.cmd` abre o menu de terminal. Snapshots manuais ficam em **BACKUPS ? BACKUP AGORA** (`manifest.json` com SHA-256).

O execut?vel do PyInstaller n?o tem assinatura digital; o SmartScreen pode pedir **Mais informa??es ? Executar assim mesmo**.

## Estrutura e comandos

| Caminho | O que faz |
| --- | --- |
| `app/`, `assets/`, `data/` | Interface, arte/fontes e cat?logos |
| `tools/` | M?dulos e utilit?rios (fundo, patch, tweaks, flags, backups, banner) |
| `docs/` | Guias, banner e prints |
| `BraveManagerApp.cmd` | Abre o app desktop direto da fonte |
| `build_exe.cmd` | Gera `dist\Brave Manager.exe` |
| `BraveManager.cmd` | Menu de terminal (`tweaks status`, `fundo --list`, ?) |
| `python app_main.py --selftest` | Valida m?dulos, temas e imagens sem abrir janela |

## Guias

- [Como usar](docs/COMO-USAR.md) ? [Tweaks e flags](docs/TWEAKS.md) ? [Fundo animado](docs/FUNDO-ANIMADO.md) ? [Sugest?es](docs/SUGESTOES.md) ? [Licen?a MIT](LICENSE)
