# Release Notes — LocresTools

---

## v1.3

**PT**
> Primeira versão não open-source. Base para todas as versões seguintes.

- Exportar LOCRES → CSV (aba Importar)
- Aba Comparar — remodelação das colunas
- Novo estilo de botões com sistema de cores temáticas
- Botão "Importar no Editor" (Comparar → Editor)
- Layout da aba Editor CSV com 3 cards de ficheiro

**EN**
> First non-open-source version. Foundation for all subsequent versions.

- Export LOCRES → CSV (Import tab)
- Compare tab — column redesign
- New button style with thematic colour system
- "Import to Editor" button (Compare → Editor)
- Editor CSV tab layout with 3 file cards

---

## v1.4

**PT**
> Grande actualização com remodelação geral da interface.

- Editor CSV — edição inline directamente na tabela
- Toolbar e painel inferior do Editor CSV
- Painel de referência (CSV de comparação lado a lado)
- Painel de hotkeys de teclado
- Aba Merge LOCRES
- Janela de Definições redesenhada com painéis
- Auto-update via GitHub Releases
- Sincronização bidirecional Editor ↔ Referência
- Botão "Reordenar por referência"
- Radiobuttons de direcção de sincronização
- 14 temas visuais com carregamento dinâmico
- Geometria da janela guardada entre sessões
- Discord Rich Presence

**EN**
> Major update with full interface redesign.

- Editor CSV — inline editing directly in the table
- Editor CSV toolbar and bottom panel
- Reference panel (side-by-side CSV comparison)
- Keyboard hotkeys panel
- Merge LOCRES tab
- Settings window redesigned with panels
- Auto-update via GitHub Releases
- Bidirectional sync Editor ↔ Reference
- "Reorder by reference" button
- Sync direction radio buttons
- 14 visual themes with dynamic loading
- Window geometry saved between sessions
- Discord Rich Presence

---

## v1.5

**PT**
> Estabilização, correcções e melhorias de usabilidade.

- Lang files — suporte completo PT/EN sem strings hardcoded
- Definições — botão Guardar inactivo até haver alterações
- Rich Presence — correcção do toggle
- Aba Merge — tabela "LOCRES modificado" + barra de botões
- Editor — key strip entre hotkeys e tabela
- Indicadores de cor por linha (novo/modificado/vazio)
- Cores de selecção independentes por tabela
- Diálogo Procurar com painel de referência integrado
- Múltiplas correcções de crash e sincronização

**EN**
> Stabilisation, bug fixes and usability improvements.

- Lang files — full PT/EN support with no hardcoded strings
- Settings — Save button inactive until changes are made
- Rich Presence — toggle fix
- Merge tab — "Modified LOCRES" table + button bar
- Editor — key strip between hotkeys and table
- Per-row colour indicators (new/modified/empty)
- Independent selection colours per table
- Search dialog with integrated reference panel
- Multiple crash and sync fixes

---

## v1.6

**PT**
> Remodelação da aba Importar e melhorias de tema.

- Aba Importar — nova tabela LOCRES + toolbar + PanedWindow
- Todos os cards convertidos para grid layout
- Sistema de temas expandido com novas chaves de personalização
- Tema Gruvbox Dark melhorado
- Janela de Definições — auto-fit e ícone corrigidos
- Botão Info desactivado quando Definições está aberto
- Exportar CSV — selecção de separador (vírgula/tabulação)
- Editor — campo de pesquisa com filtros (Todas/Modificadas/Vazias)
- Correcções de layout e estabilidade

**EN**
> Import tab redesign and theme improvements.

- Import tab — new LOCRES table + toolbar + PanedWindow
- All cards converted to grid layout
- Expanded theme system with new customisation keys
- Gruvbox Dark theme improved
- Settings window — auto-fit and icon fixed
- Info button disabled when Settings is open
- Export CSV — separator selection (comma/tab)
- Editor — search field with filters (All/Modified/Empty)
- Layout and stability fixes

---

## v1.7

**PT**
> Interface refinada e introdução do Style 2 (Modo Ícone).

- **Style 2 (Modo Ícone)** — sidebar de navegação + botões só com ícones
- Sistema de tooltips temáticos com seguimento do rato
- Crash log rotativo melhorado
- Botões Definições + Info redesenhados no header
- Correcções de sincronização Editor ↔ Referência
- Painel de referência — tooltips corrigidos
- Ajustes gerais de layout e estabilidade

**EN**
> Refined interface and introduction of Style 2 (Icon Mode).

- **Style 2 (Icon Mode)** — navigation sidebar + icon-only buttons
- Thematic tooltip system with mouse tracking
- Improved rotating crash log
- Settings + Info buttons redesigned in header
- Editor ↔ Reference sync fixes
- Reference panel — tooltip fixes
- General layout and stability adjustments

---

## v1.8

**PT**
> Introdução do Style 2 completo e Modo Botão Transparente.

- **Style 1 / Style 2** — renomeação e separação clara dos dois modos visuais
- **Modo Botão Transparente** — subopção do Style 2; botões sem fundo, hover subtil com texto mais claro
- Transparente aplicado a todos os botões das abas (Abrir, ✕, toolbar, filtros)
- Toolbar do Editor — reorganização: Reordenar movido para toolbar 1
- **Sidebar** — botões de aba com cores específicas por aba
- **Botão de saída** (⏏) na sidebar em Style 2
- Style 2 — arranque corrigido; subopções só activas quando Style 2 está ligado

**EN**
> Full Style 2 implementation and Transparent Button Mode.

- **Style 1 / Style 2** — clear naming and separation of both visual modes
- **Transparent Button Mode** — Style 2 sub-option; buttons without background, subtle hover with lighter text
- Transparent mode applied to all tab buttons (Open, ✕, toolbar, filters)
- Editor toolbar — reorganised: Reorder moved to toolbar 1
- **Sidebar** — tab buttons with specific colours per tab
- **Exit button** (⏏) in Style 2 sidebar
- Style 2 — startup fix; sub-options only active when Style 2 is enabled

---

## v1.8.5

**PT**
> Pequena revisão de layout da aba Importar.

- Aba Importar — botões de acção reposicionados: frame movido para a coluna ao lado dos 3 cards de ficheiro
- Botões "Gerar LOCRES" e "Exportar CSV" em layout vertical — "Gerar LOCRES" no topo, "Exportar CSV" no fundo
- A tabela (PanedWindow) passou a ocupar as duas colunas da aba

**EN**
> Minor Import tab layout revision.

- Import tab — action buttons repositioned: frame moved to the column beside the 3 file cards
- "Generate LOCRES" and "Export CSV" in vertical layout — "Generate LOCRES" at top, "Export CSV" at bottom
- The table (PanedWindow) now spans both columns of the tab

---

## v2.0 *(em desenvolvimento / in development)*

**PT**
> Grande actualização com novas funcionalidades, remodelação visual e correcções críticas.

✨ Novidades
- Diálogo "Substituir" no Editor — encontra e substitui texto em source/target, com opções de maiúsculas, palavra completa e célula inteira
- clonarX — botão ✕ em todos os cards de ficheiro para limpar caminho e dados de imediato
- Estado inteligente de botões no Editor (Desfazer, Guardar Como, Exportar, etc. activam/desactivam automaticamente)
- Importar — a ordem das entradas do LOCRES de saída segue o CSV de tradução; entradas novas destacadas a laranja
- Validação de ficheiros LOCRES antes de qualquer leitura/escrita
- Log de sessão por arranque (`Data/Logs/Info/session_*.log`, máx. 10 ficheiros)
- Cores das tabelas controladas pelo tema — 10 novas chaves `tbl_*` aplicadas a todos os 33 temas
- Janela "Opções de Lista" — clique direito em qualquer tabela (Editor, Comparar, Importar, Referência, Merge) para personalizar fonte, tamanho, estilo, altura de linha, largura/alinhamento/visibilidade de colunas e cursor; configurações guardadas entre sessões

🔄 Actualizações
- Definições — radiobuttons de Estilo (1/2) em coluna vertical; cores dos botões Aplicar/Sair lidas do tema
- Janelas "Info" e "Definições" — barra de título do sistema removida; arrastáveis pelo cabeçalho
- Janela "Info" adapta-se automaticamente ao tamanho do conteúdo
- Janela "Definições" fica sempre em primeiro plano após sucessivas aberturas/fechos
- Subtítulo da app corrigido para "LOCRES Translation Tool"
- Editor — toolbar movida para dentro do card "CSV Carregado"
- Aba Comparar — radiobuttons de filtro funcionais; Exportar respeita filtro activo
- Parser de temas passou a ler ficheiros .ini com BOM (UTF-8 com assinatura)

🐛 Bugfixes
- "Localizar" (Ctrl+F) não encontrava texto — correcção crítica
- `save_settings()` apagava configurações de tabelas a cada gravação — correcção crítica de persistência
- Botão ✕ da aba Comparar alinhado em altura com os restantes
- Aba Comparar — hotkeys/filtros escondidos atrás da tabela; ctool duplicado

**EN**
> Major update with new features, visual overhaul and critical fixes.

✨ New Features
- "Replace" dialog in the Editor — find and replace text in source/target, with match case, whole word and entire cell options
- clonarX — ✕ button on every file card to clear path and data instantly
- Smart button states in the Editor (Undo, Save As, Export, etc. auto-enable/disable)
- Import — output LOCRES entry order follows the translation CSV; new entries highlighted in orange
- LOCRES file validation before any read/write operation
- Per-launch session log (`Data/Logs/Info/session_*.log`, max 10 files)
- Theme-driven table colours — 10 new `tbl_*` keys applied across all 33 themes
- "List Options" window — right-click any table (Editor, Compare, Import, Reference, Merge) to customise font, size, style, row height, column width/alignment/visibility and cursor; settings persist across restarts

🔄 Updates
- Settings — Style 1/2 radio buttons in vertical column; Apply/Exit button colours from theme
- "Info" and "Settings" windows — OS title bar removed; draggable by their header
- "Info" window auto-sizes to its actual content
- "Settings" window always stays on top after repeated opens and closes
- App subtitle corrected to "LOCRES Translation Tool"
- Editor — toolbar moved inside the "CSV Loaded" card
- Compare tab — filter radio buttons now functional; Export respects active filter
- Theme parser now reads .ini files with a BOM (UTF-8 with signature)

🐛 Bugfixes
- "Find" (Ctrl+F) wasn't finding text — critical fix
- `save_settings()` was wiping table-specific settings on every save — critical persistence fix
- Compare tab ✕ button height aligned with other buttons
- Compare tab — hotkeys/filters hidden behind the table; duplicate ctool
