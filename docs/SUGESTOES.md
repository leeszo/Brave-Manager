# Sugestões · nome, visual e roadmap

## Nome

| Nome | Vibe | Comentário |
|---|---|---|
| **Brave Manager** | direto | atual; combina com a pasta `Brave-Manager` |
| **Manage Brave** | verbo | bom para comando (`manage-brave tweaks`) |
| **BraveForge** | ferramenta | passa ideia de "forjar/ajustar" |
| **BraveKit** | kit | curto, fácil de digitar |
| **Raven** | sombrio | combina com o tema NOIR |
| **Onyx** | preto | nome do tema, não do app |
| **Kuro** | japonês (preto) | estilo do seu setup |

Sugestão: manter a pasta `Brave-Manager` e usar **Brave Manager · NOIR Edition** como marca.

## Visual (atual)

- **Monocromático de verdade:** preto puro `#000000`, branco `#f4f4f4` e cinzas
  (`#cfcfcf`, `#9a9a9a`, `#666666`, `#333333`, `#242424`, `#141414`).
- **Duas fontes pixel:** Press Start 2P nos títulos e rótulos; VT323 no texto corrido
  (legível em blocos longos). Fallback para Consolas se a fonte não carregar.
- **Arte:** Pixel King inclusa (`assets/pixel_king.webp`) no hero da Home e no fundo
  pontilhado das páginas; se existir `assets/theme_background.webp`, ele tem prioridade.
- **Fundo das páginas** é uma única imagem cacheada (pixelizada, escurecida e com dither
  8-bit), não milhares de retângulos no Canvas.
- **Ícones 8x8** próprios desenhados em grade; cartões com borda fina e cantos 8-bit;
  badges/chips, divisores pontilhados e cantos de destaque.
- **Sidebar agrupada** (Sistema, Personalizar, Explorar, Manutenção) com cartão de status ao vivo;
  **topo** com relógio, status do Brave e modo usuário/admin; **rodapé** com última atividade
  e atalhos (`F5`, `Ctrl+1…9`).
- **Estados claros:** botão primário sólido (branco/preto), secundário em contorno, foco
  com marcadores 8-bit, desabilitado em cinza; toast de feedback e tooltip em cada ação.
- **Console/log** monocromático por página com saída real das tarefas em threads separadas.
- **Terminal (`BraveManager.cmd`)** na mesma paleta monocromática, com caixas `╭─╮` e
  símbolos `■ □ › »`; sem emojis no console.

## O que mudou nesta revisão

- UI reescrita: `app/theme.py`, `app/widgets.py`, `app/main.py` e `app/pages.py`
  (hero, cartões de status, sidebar agrupada, toasts, tooltips, atalhos e tema 100% mono).
- Fundo das páginas virou imagem única cacheada (`theme.backdrop_image` + cache compartilhado),
  eliminando ~26 mil itens de Canvas por página.
- Comunicação worker → UI trocada por um dispatcher na thread principal (`services.post_ui`),
  corrigindo callbacks assíncronos perdidos e saída de tarefas concorrentes.
- `brave_is_running` acelerado com Toolhelp32 via ctypes (caiu de ~1,0 s para ~0,06 s).
- Robustez nas ferramentas: validação de IDs e JSON inválido, backups antes de reverter,
  snapshots com IDs únicos e restauração restrita à pasta do snapshot, `prune(30)` removendo
  backups automáticos e snapshots antigos, caminhos cientes de modo congelado (PyInstaller).
- Menu de terminal e validadores (`--smoke`, `--selftest`) cobrindo hero, backdrop, ícones
  e dispatcher.

## Roadmap (o que ainda dá para adicionar)

### Seguro e útil
- [ ] **Atalho "Turbo"** com flags de linha de comando (`--enable-gpu-rasterization`, `--disable-smooth-scrolling`).
- [ ] **Benchmark simples** de abertura da Nova Guia (tempo até o fundo aparecer).
- [ ] **Gerenciador de perfis**: listar, renomear, abrir cada um, ver tamanho.
- [ ] **Limpeza de cache** seletiva (cache, code cache, GPUCache) sem apagar histórico/logins.
- [ ] **Checagem de atualização** do Brave e aviso de "rode o patch de novo".
- [x] **Backup automático** do `Preferences`/`Local State` antes de cada tweak (já é feito).
- [ ] **Importar/exportar configuração** (um JSON com tudo que você escolheu).
- [ ] **Modo dry-run** no app: prévia do que mudaria antes de gravar.
- [ ] **Instalador de filtros** no `data/filtros.txt` (quando o Brave expuser a tela de listas personalizadas).
- [x] **Atalhos de teclado, tooltips, busca no catálogo, status ao vivo e log por página** (feito).

### Experimental (com aviso)
- [ ] Mais flags de GPU/rendering (medir antes/depois).
- [ ] Patches adicionais no `chrome.dll` (por exemplo, remover upsell da NTP).
- [ ] Tema NOIR completo via extensão de tema própria (CSS do NTP).

### Evitar
- Desativar atualizações do Brave (fica inseguro).
- Mexer em carteira/credenciais/sincronização.
- Patchar assinatura ou mecanismos de segurança.
- "Desbloquear tudo" em sites sem critério.

## Estrutura de comando ideal

```bat
brave                  abre o menu
brave fundo            fundo animado
brave patch            patch nativo
brave tweaks           privacidade/desempenho
brave flags            flags
brave noir             tema
brave doctor           diagnóstico
brave filters          filtros
brave backup           backups
```

Hoje isso já funciona via `BraveManager.cmd <módulo>`.
