<p align="center">
  <img src="Data/banner.png" alt="LocresTools banner" width="100%">
</p>

<h1 align="center">LocresTools</h1>

<p align="center">
  Translation and management tool for <code>.locres</code> files of <b>Unreal Engine 4</b>-based games.<br>
  Ferramenta de tradução e gestão de ficheiros <code>.locres</code> de jogos baseados em <b>Unreal Engine 4</b>.
</p>

---

# Release Notes — LocresTools

---
## v1.3 — Historical draft
> First non-open-source version. Foundation for every following version.

- Export LOCRES → CSV (Import tab)
- Compare tab — column redesign
- New button style with a themed colour system
- "Import to Editor" button (Compare → Editor)
- CSV Editor tab layout with 3 file cards

<details>
<summary>🇵🇹 Português</summary>


## v1.3 — Draft histórico
> Primeira versão não open-source. Base para todas as versões seguintes.

- Exportar LOCRES → CSV (aba Importar)
- Aba Comparar — remodelação das colunas
- Novo estilo de botões com sistema de cores temáticas
- Botão "Importar no Editor" (Comparar → Editor)
- Layout da aba Editor CSV com 3 cards de ficheiro

</details>

---
## v1.4 — 2026-05-16
> Major update with a general interface overhaul.

**✨ New Features**
- Export LOCRES → CSV — new function in the Import tab
- Compare tab redesigned — Source/Target columns, colour-based filters
- New button system (`mkbtn_c`, `mkradio_c`) with themed colours
- "Import to Editor" button — imports Compare entries into the Editor
- CSV Editor — 3-card file layout (CSV, Comparison, Reference)
- CSV Editor — inline editing with double-click (Enter confirms, Esc cancels)
- Toolbar and hotkey panel in the CSV Editor
- Auto-update via GitHub Releases
- Discord Rich Presence
- 14 visual themes with dynamic loading

**🔄 Updates**
- "Status" column removed from the Compare tab (row colour indicates state)
- Window geometry saved between sessions
- Bidirectional sync Editor ↔ Reference

**🐛 Bugfixes**
- `_c_browse` was absorbed inside `_c_import_to_editor`'s body — fixed
- Multiple stability fixes in the CSV Editor

<details>
<summary>🇵🇹 Português</summary>


## v1.4 — 2026-05-16
> Grande actualização com remodelação geral da interface.

**✨ Novidades**
- Exportar LOCRES → CSV — nova função na aba Importar
- Aba Comparar remodelada — colunas Source/Target, filtros por cor
- Novo sistema de botões (`mkbtn_c`, `mkradio_c`) com cores temáticas
- Botão "Importar no Editor" — importa entradas do Comparar para o Editor
- Editor CSV — layout com 3 cards de ficheiro (CSV, Comparação, Referência)
- Editor CSV — edição inline com duplo-clique (Enter confirma, Esc cancela)
- Toolbar e painel de hotkeys no Editor CSV
- Auto-update via GitHub Releases
- Discord Rich Presence
- 14 temas visuais com carregamento dinâmico

**🔄 Actualizações**
- Coluna "Situação" removida da aba Comparar (cor da linha indica o estado)
- Geometria da janela guardada entre sessões
- Sincronização bidirecional Editor ↔ Referência

**🐛 Bugfixes**
- `_c_browse` estava absorvido no corpo de `_c_import_to_editor` — corrigido
- Múltiplas correcções de estabilidade no Editor CSV

</details>

---
## v1.5 — 2026-05-18
> Stabilisation, fixes and usability improvements.

**✨ New Features**
- Merge LOCRES tab — combines two `.locres` files into a single table
- Reference panel in the Editor (lateral PanedWindow)
- Search dialog with integrated reference panel
- Per-row colour indicators (new / modified / empty)
- Independent selection colours per table

**🔄 Updates**
- Lang files — full PT/EN support with no hardcoded strings
- Settings "Save" button inactive until changes are made
- Synchronised scroll between Editor and Reference

**🐛 Bugfixes**
- Rich Presence — toggle fix
- Multiple crash and sync fixes
- Reference panel layout corrections

<details>
<summary>🇵🇹 Português</summary>


## v1.5 — 2026-05-18
> Estabilização, correcções e melhorias de usabilidade.

**✨ Novidades**
- Aba Merge LOCRES — combina dois ficheiros `.locres` numa só tabela
- Painel de referência no Editor (PanedWindow lateral)
- Diálogo Procurar com painel de referência integrado
- Indicadores de cor por linha (nova / modificada / vazia)
- Cores de selecção independentes por tabela

**🔄 Actualizações**
- Lang files — suporte completo PT/EN sem strings hardcoded
- Botão "Guardar" inactivo nas Definições até haver alterações
- Scroll síncrono entre Editor e Referência

**🐛 Bugfixes**
- Rich Presence — correcção do toggle
- Múltiplas correcções de crash e sincronização
- Correcções no layout do painel de referência

</details>

---
## v1.6 — 2026-05-21
> Import tab redesign and theme improvements.

**✨ New Features**
- `add_tip()` — global themed tooltip function with mouse tracking
- "Insert at reference CSV positions" checkbox in the Editor panel
- Precise widget positioning with sticky and fixed margin
- Import tab — new LOCRES table + toolbar + PanedWindow
- Export CSV — separator selection (comma/tab)
- Editor — search field with filters (All/Modified/Empty)

**🔄 Updates**
- All cards converted to grid layout
- Expanded theme system with new customisation keys
- Gruvbox Dark theme improved

**🐛 Bugfixes**
- Settings window — auto-fit and icon fixed
- Info button disabled when Settings is open
- General layout and stability fixes

<details>
<summary>🇵🇹 Português</summary>


## v1.6 — 2026-05-21
> Remodelação da aba Importar e melhorias de tema.

**✨ Novidades**
- `add_tip()` — função global de tooltip temático com seguimento do rato
- Checkbox "Inserir nas posições do CSV de referência" no painel Editor
- Posicionamento preciso dos widgets com sticky e margem fixa
- Aba Importar — nova tabela LOCRES + toolbar + PanedWindow
- Exportar CSV — selecção de separador (vírgula/tabulação)
- Editor — campo de pesquisa com filtros (Todas/Modificadas/Vazias)

**🔄 Actualizações**
- Todos os cards convertidos para grid layout
- Sistema de temas expandido com novas chaves de personalização
- Tema Gruvbox Dark melhorado

**🐛 Bugfixes**
- Janela de Definições — auto-fit e ícone corrigidos
- Botão Info desactivado quando Definições está aberto
- Correcções de layout e estabilidade

</details>

---
## v1.7 — 2026-05-22
> Refined interface and introduction of Style 2 (Icon Mode).

**✨ New Features**
- **Style 2 (Button Mode)** — navigation sidebar + icon-only buttons
- Complete `_reg` registration system — all buttons, radios and checkboxes covered
- Tooltips follow the mouse cursor in real time
- Crash log — captures startup errors and unhandled exceptions

**🔄 Updates**
- Settings + Info buttons redesigned and reduced in the header
- Compare tab buttons sized to match the Editor toolbar
- Button Mode renamed from "Compact Mode" to "Button Mode"

**🐛 Bugfixes**
- Editor ↔ Reference sync fixes
- Reference panel — tooltip fixes

<details>
<summary>🇵🇹 Português</summary>


## v1.7 — 2026-05-22
> Interface refinada e introdução do Style 2 (Modo Ícone).

**✨ Novidades**
- **Style 2 (Modo Botão)** — sidebar de navegação + botões só com ícones
- Sistema de registos `_reg` completo — todos os botões, radios e checkboxes cobertos
- Tooltips seguem a ponta do rato em tempo real
- Crash log — captura erros de arranque e excepções não tratadas

**🔄 Actualizações**
- Botões Definições + Info redesenhados e reduzidos no header
- Botões da aba Comparar com dimensões igualadas ao Editor
- Modo Botão renomeado de "Modo Compacto" para "Modo Botão"

**🐛 Bugfixes**
- Correcções de sincronização Editor ↔ Referência
- Painel de referência — tooltips corrigidos

</details>

---
## v1.8 — 2026-05-22
> Transparent Button Mode and Style 2 refinements.

**✨ New Features**
- Transparent Button Mode — Style 2 sub-option; buttons without background, subtle hover with lighter text
- Exit button (⏏) in the Style 2 sidebar
- Sidebar — tab buttons with individual colours per tab

**🔄 Updates**
- Style 1 / Style 2 — clear separation of both visual modes
- Editor toolbar reorganised in Style 2
- Style 2 sub-options only active when Style 2 is enabled

**🐛 Bugfixes**
- Transparent widget registration fixed across all panels
- Hover and button states in Transparent Mode stabilised

<details>
<summary>🇵🇹 Português</summary>


## v1.8 — 2026-05-22
> Modo Botão Transparente e refinamentos do Style 2.

**✨ Novidades**
- Modo Botão Transparente — subopção do Style 2; botões sem fundo, hover subtil com texto mais claro
- Botão de saída (⏏) na sidebar em Style 2
- Sidebar — botões de aba com cores específicas por aba

**🔄 Actualizações**
- Style 1 / Style 2 — separação clara dos dois modos visuais
- Toolbar do Editor reorganizada em Style 2
- Subopções do Style 2 só activas quando Style 2 está ligado

**🐛 Bugfixes**
- Registo de widgets transparentes corrigido em todos os painéis
- Hover e estados de botão em Modo Transparente estabilizados

</details>

---
## v1.8.5 — 2026-05-23
> Minor Import tab layout revision.

**🔄 Updates**
- Import tab — action buttons repositioned: the frame moved to the column beside the 3 file cards
- "Generate LOCRES" and "Export CSV" buttons switched to a vertical layout — "Generate LOCRES" on top, "Export CSV" at the bottom
- The table (PanedWindow) now spans both columns of the tab

<details>
<summary>🇵🇹 Português</summary>


## v1.8.5 — 2026-05-23
> Pequena revisão de layout da aba Importar.

**🔄 Actualizações**
- Aba Importar — botões de acção reposicionados: frame movido para a coluna ao lado dos 3 cards de ficheiro
- Botões "Gerar LOCRES" e "Exportar CSV" passaram a layout vertical — "Gerar LOCRES" no topo, "Exportar CSV" no fundo
- A tabela (PanedWindow) passou a ocupar as duas colunas da aba

</details>

---

---

## v2.0 — in development *(last updated: 2026-06-14)*

**✨ New Features**
- Theme-driven table colours — 10 new `tbl_*` keys applied across all 33 themes
- "List Options" window — right-click any table to customise font, size, style, row height, column width/alignment/visibility and cursor; settings persist across restarts
- "Replace" dialog in the Editor (find & replace with match case, whole word, entire cell)
- clonarX — ✕ button on every file card to clear path and data instantly
- Smart button states in the Editor (Undo, Save As, Export, etc. auto-enable/disable)
- Import — output LOCRES entry order follows the translation CSV; new entries highlighted in orange
- LOCRES file validation before any read/write operation
- Per-launch session log (`Data/Logs/Info/session_*.log`, max 10 files)

**🔄 Updates**
- "Info" and "Settings" windows — OS title bar removed; both are draggable by their header
- "Info" window auto-sizes to its actual content
- "Settings" window always stays on top after repeated opens and closes
- App subtitle corrected to "LOCRES Translation Tool"
- Editor toolbar moved inside the "CSV Loaded" card
- Compare tab — filter radio buttons now actually filter; Export respects active filter
- Settings — Style 1/2 buttons in vertical column; Apply/Exit colours from theme

**🐛 Bugfixes**
- "Find" (Ctrl+F) in the Editor wasn't finding text — critical fix
- `save_settings()` was wiping table-specific settings on every save — critical persistence fix
- Compare tab ✕ button height aligned with other buttons
- Settings window stays on top after multiple open/close cycles

<details>
<summary>🇵🇹 Português</summary>

## v2.0 — em desenvolvimento *(última actualização: 2026-06-14)*

**✨ Novidades**
- Cores das tabelas controladas pelo tema — 10 novas chaves `tbl_*` aplicadas a todos os 33 temas
- Janela "Opções de Lista" — clique direito em qualquer tabela para personalizar fonte, tamanho, estilo, altura de linha, largura/alinhamento/visibilidade de colunas e cursor; configurações guardadas entre sessões
- Diálogo "Substituir" no Editor (encontrar e substituir com maiúsculas, palavra completa, célula inteira)
- clonarX — botão ✕ em todos os cards de ficheiro para limpar caminho e dados de imediato
- Estado inteligente de botões no Editor (Desfazer, Guardar Como, Exportar, etc. activam/desactivam automaticamente)
- Importar — a ordem das entradas do LOCRES de saída segue o CSV de tradução; entradas novas destacadas a laranja
- Validação de ficheiros LOCRES antes de qualquer leitura/escrita
- Log de sessão por arranque (`Data/Logs/Info/session_*.log`, máx. 10 ficheiros)

**🔄 Actualizações**
- Janelas "Info" e "Definições" — barra de título do sistema removida; arrastáveis pelo cabeçalho
- Janela "Info" adapta-se automaticamente ao tamanho do conteúdo
- Janela "Definições" fica sempre em primeiro plano após sucessivas aberturas/fechos
- Subtítulo corrigido para "LOCRES Translation Tool"
- Toolbar do Editor movida para dentro do card "CSV Carregado"
- Aba Comparar — radiobuttons de filtro funcionais; Exportar respeita filtro activo
- Definições — botões Estilo 1/2 em coluna vertical; cores Aplicar/Sair lidas do tema

**🐛 Bugfixes**
- "Localizar" (Ctrl+F) no Editor não encontrava texto — correcção crítica
- `save_settings()` apagava configurações de tabelas a cada gravação — correcção crítica de persistência
- Altura do botão ✕ da aba Comparar alinhada com os restantes
- Janela de Definições mantém-se em primeiro plano após múltiplos abrir/fechar

</details>

<p align="center"><i>v2.0 in development — see Changelog.txt for the latest progress.</i><br>
<i>v2.0 em desenvolvimento — consultar Changelog.txt para o progresso mais recente.</i></p>
