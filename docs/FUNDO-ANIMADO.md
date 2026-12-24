# Fundo animado (GIF e vídeo) na Nova Guia do Brave

Ferramenta para Windows que instala **GIFs animados**, **WebP animados**, **APNG** e **vídeos** como fundo da Nova Guia do Brave, aparecendo normalmente em **Personalizar > Imagem de fundo > Usar seu próprio**.

## Por que o GIF fica parado?

O Brave não "aceita" o GIF animado diretamente: ao enviar uma imagem pelo botão **Usar seu próprio**, ele decodifica o arquivo e **regrava tudo como PNG estático** (`CustomBackgroundFileManager::SaveImageAsPNG`, no código do `brave-core`). O arquivo fica com o nome `.gif`, mas o conteúdo vira um PNG de um quadro só — por isso a animação some. Vídeos nem aparecem no seletor de arquivos (só `jpg`, `jpeg`, `png`, `gif`).

Há duas soluções, e elas se complementam:

1. **Patch nativo do Brave (recomendado para GIF/WebP/APNG)** — corrige o `chrome.dll` para que o botão nativo **Usar seu próprio** grave os bytes originais da imagem em vez de virar PNG estático. Depois de aplicar, **qualquer GIF/WebP/APNG animado enviado pelo próprio Brave já fica animado**, sem script. Veja a seção *Patch nativo do Brave* abaixo.
2. **Script `tools/fundo.py`** — necessário para **vídeos** (mp4, webm, mkv, mov...), que o Brave não aceita no seletor de arquivos e são convertidos para **WebP animado em loop** (sem áudio). Também serve para **aprimorar GIFs de baixa resolução** (upscale + nitidez → WebP animado) e para instalar fundos sem depender do patch.

## Arquivos

- `tools/BraveFundoAnimado.cmd` / `tools/fundo.py` — instala e aprimora fundos animados.
- `tools/BravePatchFundoAnimado.cmd` / `tools/patch.py` — aplica/restaura o patch nativo do Brave (aceitar GIF animado no upload).
- `BraveManagerApp.cmd` — o app desktop reúne essas duas telas em FUNDO e PATCH.
- `backups/` — criada automaticamente: guarda o `Preferences`/arquivo substituído pelo script e o `chrome.dll` original do patch.

## Como usar

### Opção 1 — Arrastar e soltar (mais fácil)

1. Arraste o **GIF animado** ou o **vídeo** (mp4, webm, mkv, mov...) para cima de `tools\BraveFundoAnimado.cmd`.
2. Se o Brave estiver **aberto**: o script substitui o fundo personalizado que está selecionado no momento (faz backup antes). Depois pressione **Ctrl+R** na Nova Guia (ou abra uma nova guia).
3. Se o Brave estiver **fechado**: o script adiciona como um **novo** fundo na lista "Usar seu próprio" e já o deixa selecionado. Abra o Brave e veja.

> Com o Brave aberto e sem nenhum fundo personalizado selecionado, o script pede para fechar o Brave (para adicionar como novo fundo) ou para primeiro enviar qualquer imagem em "Usar seu próprio" e rodar de novo com `--replace`.

### Opção 2 — Dois cliques (interface gráfica)

Dê dois cliques em `tools\BraveFundoAnimado.cmd`. Ele abre uma janela para escolher o perfil (se houver mais de um), depois o arquivo, e pergunta o que fazer se o Brave estiver aberto.

### Opção 3 — Linha de comando

```bat
tools\BraveFundoAnimado.cmd "C:\caminho\video.mp4"
tools\BraveFundoAnimado.cmd "C:\caminho\animacao.gif"
tools\BraveFundoAnimado.cmd --list
tools\BraveFundoAnimado.cmd --remove fundo-animado-xxxxxxxxxx.webp
```

Opções úteis:

| Opção | Para que serve |
|---|---|
| `--add` | Força adicionar como **novo** fundo (exige Brave fechado). |
| `--replace` | Força substituir o fundo personalizado **selecionado** (funciona com Brave aberto). |
| `--profile NOME` | Escolhe o perfil (`Default`, `Profile 1`, ... ou o nome exibido no Brave). |
| `--width 0` | Largura máxima do vídeo convertido; `0` = mantém a resolução original (padrão). |
| `--fps 0` | Quadros por segundo do vídeo convertido; `0` = mantém o fps original (padrão). |
| `--quality 90` | Qualidade dos WebP gerados (GIF aprimorado e vídeo), de 0 a 100 (padrão 90). |
| `--duration 0` | Duração máxima do vídeo em segundos; `0` = vídeo inteiro (padrão). |
| `--enhance` / `--no-enhance` | Amplia e dá nitidez a GIFs de baixa resolução convertendo para WebP animado (padrão: ligado). `--no-enhance` copia o GIF original sem alterar. |
| `--target-width 2560` | Largura-alvo em px do aprimoramento de GIFs (padrão 2560, cobre 1080p/1440p com folga). |
| `--list` | Lista os perfis e os fundos personalizados de cada um, mostrando formato real, quadros e tamanho. |
| `--remove ARQUIVO` | Remove um fundo personalizado da lista e apaga o arquivo (exige Brave fechado). |

### Qualidade: o que mudou

O resultado antigo ficava ruim porque: (a) vídeos eram convertidos com largura 1600 px, 20 fps, 15 s e qualidade 55; (b) GIFs de baixa resolução (os seus têm ~500–720 px de largura) eram copiados como estavam e esticados em tela cheia com `background-size: cover`, ficando borrados/pixelados.

Agora:

- **GIFs com menos de `--target-width` (2560 px por padrão)**: cada quadro é ampliado com Lanczos + nitidez (`UnsharpMask` raio 2,2 / 80% / limite 2) e recodificado em **WebP animado qualidade 90** (configurável com `--quality`), preservando o número de quadros, as durações de cada quadro e o loop infinito. Exemplo: `reze.gif` (640x266, 36 quadros, 3,6 s, 2,3 MB) → WebP 2560x1064, 36 quadros, ~2,8 MB, bem mais definido em tela cheia. O tempo de conversão é de ~20 s para esse GIF e ~30–60 s para os maiores (o maior deles, 63 quadros, gera ~47 MB em 2560 px).
- **GIFs já em alta resolução, WebP animados e APNG**: copiados byte a byte (sem recomprimir).
- **Vídeos**: por padrão mantêm a **resolução, o fps e a duração originais** (só reduz a largura se `--width` for informado) e usam qualidade 90. Exemplo testado: vídeo 1920x1080 30 fps 6 s → WebP 1920x1080, 180 quadros, ~11,5 MB (antes: 1600 px, 20 fps, qualidade 55, ~3,3 MB e visivelmente pior). Use `--width`, `--fps`, `--duration` ou `--quality` para controlar tamanho x qualidade.

> **Importante sobre o patch nativo:** o patch preserva os bytes originais do GIF enviado pelo Brave, ou seja, mantém a resolução original (os seus GIFs têm ~500–720 px de largura e ficam esticados em tela cheia). Para a versão ampliada e nítida, use o script (`--replace` substitui o fundo selecionado mesmo com o Brave aberto; depois Ctrl+R).

## Patch nativo do Brave

`tools\BravePatchFundoAnimado.cmd` corrige o `chrome.dll` para que o upload nativo de fundo grave o arquivo original em vez de recodificar como PNG estático. Depois de aplicado:

1. Feche o Brave, rode `tools\BravePatchFundoAnimado.cmd` e confirme, ou use `--apply`.
2. Abra o Brave e vá em **Personalizar > Imagem de fundo > Usar seu próprio** e escolha um GIF/WebP/APNG animado.
3. A animação fica ativa direto na Nova Guia, sem script e sem reabrir nada.

Comandos:

| Comando | Para que serve |
|---|---|
| `tools\BravePatchFundoAnimado.cmd --status` | Mostra versão detectada, estado do `chrome.dll` e existência de backup. |
| `tools\BravePatchFundoAnimado.cmd --apply` | Aplica o patch (exige Brave fechado; pede elevação se necessário). |
| `tools\BravePatchFundoAnimado.cmd --restore` | Restaura o `chrome.dll` original a partir do backup. |

Observações importantes:

- Suporta **exatamente** o Brave **159.1.101.67** (Windows x64), validado por SHA-256 do `chrome.dll`; em outras builds o patch se recusa a aplicar por segurança.
- O original fica salvo em `backups/chrome.dll.159.1.101.67.original`.
- **Atualizações do Brave substituem o `chrome.dll` e desfazem o patch** — basta rodar `--apply` de novo após atualizar.
- O patch só afeta o upload de imagem de fundo da Nova Guia (a função `SanitizeAndSaveImage` passa a gravar os bytes recebidos). Vídeos continuam precisando do script para virar WebP animado.
- Em teste com uma cópia do Brave corrigida, o navegador iniciou normalmente (a checagem de assinatura não bloqueou) e a Nova Guia animou tanto o GIF enviado pelo upload nativo quanto o WebP gerado pelo script. O `--restore` volta ao estado original a qualquer momento.

## Requisitos

- Windows com Brave instalado.
- Python 3 no PATH, com:
  - `Pillow` (usado para validar o arquivo e contar quadros)
  - `imageio-ffmpeg` (fornece o FFmpeg para converter vídeos) — ou `ffmpeg` no PATH

Nesta máquina os dois já estão instalados. Se precisar reinstalar:

```bat
pip install pillow imageio-ffmpeg
```

## Observações e limitações

- Sem o patch, o painel nativo do Brave continua só aceitando upload de imagens estáticas (que ele converte para PNG). Sempre que quiser trocar o fundo animado, rode o script de novo; **não** reenvie o GIF pelo botão "Usar seu próprio". Com o patch aplicado, o upload nativo já preserva a animação.
- O fundo animado aparece na grade **Usar seu próprio** junto com os outros fundos personalizados e pode ser selecionado por lá normalmente. Remover pela lixeira do Brave também funciona (apaga o arquivo).
- Vídeo vira **WebP animado silencioso e em loop** (não é um elemento `<video>`: não tem som nem controles de reprodução). O FFmpeg descarta o áudio.
- Arquivos muito grandes deixam a abertura de cada nova guia mais lenta. O padrão agora prioriza qualidade (resolução/fps/duração originais, qualidade 90; GIFs ampliados para 2560 px), então vídeos longos em 1080p podem gerar WebPs de dezenas de MB e levar mais tempo para converter. Se quiser arquivos menores, use `--quality 80`, `--width 1600`, `--fps 24` ou `--duration`, ou `--no-enhance --target-width 1280` para GIFs.
- Tudo que é substituído fica salvo em `backups/` com data e hora.

## Fontes

- Brave Community — *GIF wallpapers are not supported on the brave 'tab'*: https://community.brave.app/t/gif-wallpapers-are-not-supported-on-the-brave-tab/568057
- Brave Community — *Animated Wallpaper*: https://community.brave.app/t/animated-wallpaper/370229
- Código do Brave (`brave-core`): `browser/ntp_background/custom_background_file_manager.cc` (decodifica e regrava como PNG) e `components/ntp_background_images/browser/ntp_custom_images_source.cc` (serve o arquivo da pasta `sanitized_background_images`).
- Issue relacionada: https://github.com/brave/brave-browser/issues/61861 (confirma que o pipeline de imagem do NTP decodifica e recodifica a imagem enviada).
