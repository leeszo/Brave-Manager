# Como usar o Brave Manager

Guia rápido, com prints, para localizar cada coisa no app.

## 1. Abrir

- **Área de trabalho:** clique em `Brave Manager` (atalho).
- **Direto:** `dist\Brave Manager.exe`.
- **Da fonte:** `BraveManagerApp.cmd`.
- **Menu de terminal:** `BraveManager.cmd` (mesmo visual pixelado).

## 2. Navegar

![Home](screenshots/home.png)

A barra da esquerda é dividida em grupos:

| Grupo | Páginas |
|---|---|
| **SISTEMA** | HOME |
| **PERSONALIZAR** | FUNDO, PATCH, TWEAKS, FLAGS, TEMA NOIR |
| **EXPLORAR** | SIMULADOR, CONFIG, HISTÓRICO |
| **MANUTENÇÃO** | DOCTOR, FILTROS, BACKUPS |

No topo ficam o relógio, o selo de status do Brave (aberto/fechado + versão) e o modo do app
(`MODO USUÁRIO` ou `ADMIN`). O rodapé mostra a **última atividade** registrada e os atalhos
`F5 ATUALIZAR` e `Ctrl+1…9 NAVEGAR`. O cartão no pé da sidebar repete o status ao vivo.

No rodapé da sidebar fica o seletor **TEMA DO APP**:

- **NOIR** (padrão): preto puro, branco e cinzas.
- **CLARO**: fundo papel claro, detalhes em lima e arte em tons pastel.
- **BRAVE**: grafite escuro com laranja e vermelho da identidade do Brave.

A troca é aplicada na hora e fica salva em `%LOCALAPPDATA%\Brave Manager\tema.txt`. Para abrir
com um tema sem gravar a preferência, use `python app_main.py --theme claro` (ou `brave` / `noir`).
Esse seletor muda só a interface do app; o tema aplicado dentro do Brave fica na página
**TEMA NOIR**.

Atalhos de teclado:

| Tecla | Ação |
|---|---|
| `F5` | relê a página atual |
| `Ctrl+1…9` | pula para a página correspondente na ordem da sidebar |
| `Tab` / `Shift+Tab` | move o foco entre botões, itens e caixas |
| `Enter` / `Espaço` | ativa o botão ou alterna a caixa marcada com foco |
| `Esc` | fecha diálogos de confirmação |

A mesma Home nos temas **CLARO** e **BRAVE**:

![Home no tema CLARO](screenshots/claro.png)

![Home no tema BRAVE](screenshots/brave.png)

## 3. Fundo animado

1. Escolha o **PERFIL** (normalmente `Default · Pessoal`).
2. Clique em **PROCURAR** e escolha um GIF, WebP, APNG ou vídeo.
3. Ajuste a qualidade se quiser:
   - **ALVO**: largura final do GIF aprimorado (padrão 2560).
   - **QUALIDADE**: 0–100 do WebP (padrão 90).
   - **LARGURA / FPS / DURAÇÃO**: só vídeo; `0` mantém o original.
   - **APRIMORAR GIF PEQUENO**: converte GIF pequeno em WebP animado (Lanczos + nitidez).
4. Escolha a ação:
   - **ADICIONAR**: cria um fundo novo (exige o Brave fechado).
   - **SUBSTITUIR**: troca o fundo selecionado (funciona com o Brave aberto).
   - **LISTAR**: mostra perfis e fundos sem alterar nada.
   - **REMOVER**: apaga o fundo digitado no campo ao lado (Brave fechado).

O log da página mostra a saída real da operação. Depois dê **Ctrl+R** na Nova Guia.

## 4. Patch nativo

1. Vá em **PATCH** e clique em **VERIFICAR** para ler o estado do `chrome.dll` sem alterar nada.
2. Feche o Brave (o app oferece fechar) e use **RODAR COMO ADMIN** se necessário.
3. Clique em **APLICAR** (o patch só aceita a build validada por SHA-256).
4. No Brave: **Personalizar > Imagem de fundo > Usar seu próprio** e envie o GIF.
5. **RESTAURAR** volta o `chrome.dll` original usando o backup.

> Se a build do Brave for diferente da suportada, o estado aparece como `NÃO SUPORTADO` e o app
> se recusa a aplicar. Atualizações do Brave substituem o `chrome.dll` e desfazem o patch.

## 5. Tweaks e flags

- Cada item tem uma **nota pequena** embaixo explicando o que faz e qual chave mexe.
- O resumo no topo mostra quantos itens estão aplicados e quantos estão marcados.
- Marque o que quer e clique em **APLICAR** ou **REVERTER** (itens de `Preferences` e
  `Local State` exigem o Brave fechado; políticas do Windows vão ao registro).
- **ATUALIZAR ESTADO** relê tudo; **MARCAR TODOS / DESMARCAR** ajudam em lote.
- A roda do mouse rola a lista; o traço fino à direita mostra a posição.

- **FLAGS** funciona igual, com as flags de `brave://flags` (ficam em `Local State` e valem
  depois de reabrir o Brave).

## 6. Tema NOIR e simulador

![Tema NOIR](screenshots/noir.png)

- **TEMA NOIR**: mostra o valor atual de cada chave, aplica preto puro no Brave e, se a caixa
  estiver marcada, também o tema escuro do Windows. **RESTAURAR** usa o backup mais recente e
  **VER ESTADO** só lê.

![Simulador](screenshots/simulador.png)

- **SIMULADOR**: veja antes de aplicar, sem alterar nada.
  - **TEMA: NOIR / ESCURO / CLARO**: muda o tema da prévia.
  - **PAPEL DE PAREDE**: alterna `FUNDO: PIXEL KING` (arte inclusa), `FUNDO: ATUAL`
    (primeiro fundo do perfil) e `FUNDO: DESLIGADO`.
  - **ATUALIZAR**: relê os fundos do perfil e redesenha a prévia.

## 7. Config

A página **CONFIG** é o catálogo pesquisável: cada tweak, flag e chave do tema NOIR com a
explicação do efeito, onde é aplicado, a chave real e o valor. Digite na busca para filtrar e
use quando quiser saber “o que esse negócio faz?” antes de marcar.

## 8. Histórico e backups

- **HISTÓRICO**: console com data/hora e resultado de cada operação (também gravado em
  `logs/activity.jsonl`). **ABRIR LOG** abre o arquivo e **LIMPAR** apaga o histórico.

- **BACKUPS**:
  - **BACKUP AGORA**: cria um snapshot manual com `Preferences`, `Secure Preferences`,
    `Local State`, fundos do perfil e um `manifest.json` (data, perfil, versão, tamanho e SHA-256).
  - **RESTAURAR**: volta o snapshot selecionado (faz outro snapshot de segurança antes).
  - **ABRIR PASTA / ABRIR PASTA GERAL**: abre a pasta no Explorer.
  - **LIMPAR +30 DIAS**: apaga backups automáticos e snapshots com mais de 30 dias.
  - O log lista os backups automáticos de `backups/`, do mais novo para o mais antigo.

## 9. Doctor e filtros

- **DOCTOR > VERIFICAR TUDO**: valida JSONs do perfil e `Local State`, fundos listados sem
  arquivo, fundo selecionado ausente, imagens estáticas disfarçadas de GIF e o estado do
  patch no `chrome.dll`. **CORRIGIR** limpa a lista e ajusta a seleção (com backup).

- **FILTROS**: **STATUS** mostra o arquivo e onde usar, **VALIDAR** confere a sintaxe de
  `data/filtros.txt` e **EDITAR** abre o arquivo no Bloco de Notas.

## 10. Dicas

- Passe o mouse nos botões: aparece uma **nota curta** explicando a ação.
- Toda página que executa tarefa tem um **console (log)** com a saída real; erros aparecem
  destacados e também no rodapé (toast).
- **Tab** troca o foco entre botões/itens e **Enter** (ou **Espaço**) ativa.
- Tudo que altera o Brave passa por backup; em caso de dúvida, use **RESTAURAR/REVERTER**.
