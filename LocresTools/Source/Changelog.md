## v2.0 — 2026-05-24

### ✨ Novidades
- **grupoimportar** — itool com Gerar LOCRES (accent) e Exportar CSV (blue), documentado
- **grupocomparar** — ctool com Comparar (red) e Exportar (blue), documentado
- **grupomerge** — mtool com Analisar (accent) e Guardar LOCRES (blue), documentado
- Aba Comparar: radiobuttons da barra de filtros com Modo Botão Transparente
- `app.header_icon` — ícone do header configurável via lang file

### 🔄 Actualizações
- Guardar LOCRES → `C["blue"]` (igual ao frame section_b da Merge)
- Exportar CSV → `C["blue"]` (igual ao card 2 — CSV Tradução)
- Botão Definições: "Guardar" → "Aplicar" (PT) / "Apply" (EN)
- window_title das Definições sem ícone ⚙ (adicionado programaticamente)
- Labels update trocados: Versão disponível em cima, instalada em baixo
- Janela Definições: não redimensionável, largura 420px, altura auto-fit bloqueada

### 🐛 Bugfixes
- Update checker: regex aceita tags bare `1.8`, `1.7` (sem prefixo)
- Update checker: `_check_update` sem thread, directo com `win.update_idletasks()`
- Logs: pastas em inglês (Error/Warning/Info), entradas bilingues EN+PT
- Crashlogs: ficheiros diários, limite 50, sistema centralizado `_log()`
- Validação CSV: bloqueia save com erros, log em `Error/`

---


## v1.9 — 2026-05-24

### ✨ Novidades
- Containers moverbotoes (itool/ctool/mtool) nas abas Importar, Comparar e Merge — botões de acção laterais com Style 2 e Modo Transparente
- Gruvbox Dark integrado internamente — a app funciona sem pasta Themes/
- Todos os diálogos de guardar têm nome de ficheiro sugerido (initialfile)
- 33 temas corrigidos e adicionados: primeira letra maiúscula, sem underscores

### 🔄 Actualizações
- Toolbar 1 do Editor: botão Reordenar e divider movidos para o lado direito
- Aba Comparar: botão Comparar com cor C["red"] (igual ao frame CSV-A)
- Aba Comparar: radiobutton "Tudo" com cor C["green"] (igual ao botão Guardar LOCRES)
- Painel de referência: sync toggle, direction buttons e _ref_pos_cb no Modo Transparente
- Definições: label "Style" → "Estilo"; checkbox "Estilo 2" / "Style 2"
- Ícone da janela Definições usa _app_icon com fallback para LocresToolsIcon.ico

### 🐛 Bugfixes
- Aba Comparar: hotkeys e barra de filtros escondidas atrás da tabela (ordem de pack corrigida)
- Aba Comparar: ctool duplicado removido após reestruturação
- Aba Comparar: cards em grid para corresponder ao layout da aba Merge
- settings.exit_btn duplicado em [editor] e [settings] — removido

# Changelog — LocresTools

## 🏷 v1.4 · 2026-05-16

v1.3 — Changelog

LocresTools — Sessão de trabalho · 16/05/2026
============================================================



### 1. Exportar locres → CSV (aba Importar)
- Adicionada função locres_to_csv() que lê um .locres e exporta CSV com colunas key / source / target
- ~~Card "4. CSV de saída"~~ → removido posteriormente (ver ponto 9)
- Lang keys: export_csv_btn, export_csv_done



### 2. Aba Comparar — remodelação das colunas
- Removida coluna "Situação" (estado indicado por cor da linha)
- Colunas renomeadas: Texto A / Texto B → Source / Target
- Export gera CSV limpo key, source, target sem coluna de estado
- Lang keys: col_text_a / col_text_b → col_source / col_target



### 3. Lógica de posicionamento no Compare
- Só em A / Só em B → texto vai para source; target só preenchido se existir
- Diferente → source = texto de A, target = texto de B
- Bug fix: _c_browse estava absorvido no corpo de _c_import_to_editor



### 4. Remoção do painel "Detalhes" do Compare
- Eliminado painel inferior com label, "Copiar key" e caixas de pré-visualização
- Filtros movidos para barra inferior; 🔍 Comparar e 💾 Exportar à direita
- Caixa de pesquisa removida da aba Comparar



### 5. Novo estilo de botões (mkbtn_c, mkradio_c, _tint)
- mkbtn_c — botão totalmente preenchido, fundo tintado + texto colorido
- mkradio_c — radio que muda de cor quando seleccionado
- _tint(hex) — calcula automaticamente o fundo escurecido para qualquer tema
- Substituíram mkbtn2 / mkradio2 em toda a app



### 6. Botão "Importar no Editor"
- Removido do Compare; adicionado ao Editor CSV (card 2) com ícone 📥
- Comportamento: requer CSV carregado → browse → merge (actualiza existentes, adiciona novos)
- Força filtro "Todas" e scroll até à última entrada adicionada



### 7. Layout da aba Editor CSV — 3 cards de ficheiro
- Card 1 (roxo): CSV carregado — 📂 Abrir CSV
- Card 2 (azul): CSV de comparação — 📥 Importar no Editor
- Card 3 (verde): CSV de referência (opcional) — browse + ✕
- _ed_path_var actualizado automaticamente ao carregar CSV



### 8. Versão 1.3
- VERSION = "v1.3" no Python e em ambos os lang files
- Título da janela sem versão: LocresTools apenas (versão visível só na barra interna)



### 9. Aba Importar — simplificação do Exportar CSV
- Removido card "4. CSV de saída" e lógica de path manual
- Botão 📊 Exportar CSV abre directamente asksaveasfilename



### 10. Editor CSV — inline editing na tabela
- Duplo-clique em source ou target → tk.Entry directamente sobre a célula
- Enter confirma · Esc cancela · Tab avança coluna (tgt → próxima linha src)
- Coluna Key: duplo-clique copia para clipboard (sem edição)
- Ctrl+C — copia key · Ctrl+T — source → target · Ctrl+Z — repõe entrada



### 11. Toolbar e painel inferior do Editor CSV
- Adicionado ↩ Repor entrada (laranja); ↩ Desfazer tudo mantido (vermelho)
- Removidos do painel inferior: "Repor entrada", hints, radio "Editar coluna", caixas source/target, "Copiar key"
- Painel inferior: Key (label + entry readonly) apenas
- _ed_apply / _ed_cancel → confirmam/cancelam inline editor



### 12. Painel de hotkeys (Editor CSV)
- Full width na base da janela, abaixo do PanedWindow
- 3 colunas com badges coloridos por tema

| Tecla | Acção |
|-------|-------|
| ↑ ↓ | Navegar linhas |
| 2× Click | Editar source / target |
| Enter | Confirmar edição |
| Esc | Cancelar edição |
| Tab | Próxima coluna |
| Ctrl+Z | Repor entrada |
| Ctrl+C | Copiar key |
| Ctrl+T | Source → Target |
| Ctrl+V | Colar |



### 13. Painel de referência (PanedWindow)
- PanedWindow horizontal é o contentor raiz do editor
- Right pane criado/destruído dinamicamente ao carregar/limpar CSV de referência
- Sash a 50% via _center_sash() (80ms após render)
- Treeview read-only; duplo-clique → Entry readonly (só seleccionar/copiar)
- Menu direito: copiar key / source / target
- Scroll sincronizado por key (toggle checkbutton)
- Altura variável por row: hack PhotoImage transparente (1×28N px) — tags lines_1…lines_10
- Barra de pesquisa: botão 🔍 Procurar abre diálogo não-modal independente



### 14. Bug fix — painel inferior desaparecia ao abrir referência
- ep packed com side="bottom" antes de tf.pack() → reserva espaço primeiro



### 15. Geometria guardada entre sessões
- load_settings() lê geometry do Settings.ini
- _on_close() guarda self.geometry() (tamanho + posição)
- Restaurada em App.__init__ após _rebuild()



### 16. Editor CSV — multi-selecção e novos botões
- selectmode="extended" — Shift+Click para range, Ctrl+Click individual
- Key label mostra (N seleccionadas) com múltipla selecção
- 📗 Exportar Seleccionadas — exporta só as rows seleccionadas
- Botão 🔍 Procurar abre diálogo não-modal com:
- Match case · Match whole word · Match entire cell
- Procurar seguinte · Procurar todos · Limpar · Fechar
- transient + topmost — janela principal continua interactiva
- Dois diálogos de procura (editor + referência) podem estar abertos em simultâneo
- Botões de procura desactivados (retornam imediatamente) se CSV não estiver carregado



### 17. Ajustes de temas visuais
- Cyberpunk: bg → #282828
- Synthwave: fundos (bg*, bg_row) → cores Gruvbox; cores neon mantidas; nome sem "Vibrant"
- Tropical: bg_row → #1d2021; nome sem "Vibrant"



### 18. Carregamento automático de temas
- Removido dicionário THEMES fixo do código
- Função load_themes() lê automaticamente todos os .ini da pasta Themes/
- Nome do tema lido de [meta] name
- Para adicionar tema: criar .ini em Themes/; para remover: apagar o ficheiro



### 19. Aba Merge Locres
- Nova tab 🔀 Merge Locres com:
- Card A (roxo): Locres base (a editar) — 📄 Abrir Locres
- Card B (azul): Locres com novas keys — 📄 Abrir Locres
- 🔍 Analisar — compara os dois locres e popula treeview
- 💾 Guardar Locres — abre save dialog (só funciona se analisado)
- Treeview read-only: Key | Source | Target
- Novas entradas (só em B) → linha inteira destacada a azul
- Ordem segue locres B; entradas só em A ficam no fim
- Save: entries com target não vazio usam target; entradas novas de B são adicionadas
- Lang keys: secção [merge] em PT e EN



### 20. Janela de Definições — redesign com painéis
- 3 painéis organizados: Aparência · Funcionalidades · Actualizações
- Botões Guardar/Cancelar fixos no fundo da janela
- Discord Rich Presence toggle — checkbutton; aplica imediatamente ao guardar
- disable() marca _active = False primeiro (bloqueia updates imediatamente)
- Fecha ligação → Discord limpa o status automaticamente
- enable() recria instância do zero
- Métodos RichPresence.enable() e RichPresence.disable() adicionados
- Guardado em Settings.ini como discord_rpc = true/false



### 21. Auto-update via GitHub Releases
- Botão 🔄 Verificar actualizações chama a GitHub API: DarkEsteves/LocresTools
- Tag format: LocresTools-vX.X
- Quando update encontrado: o próprio botão morfa para ⬇ Descarregar e instalar
- Download em background thread com barra de progresso (ttk.Progressbar)
- Extrai ZIP; detecta subfolder automático
- Batch script: aguarda 4s → copia ficheiros → relança o exe → limpa temporários
- _active = False antes de sair para bloquear updates pendentes



### 22. Build scripts
- build.bat: formato idêntico ao original do utilizador + copia Themes/, Lang/, Settings.ini para dist/ após compilação
- build.spec: entry point Data\locres_csv_importer.py; datas inclui Data\banner.png e Data\LocresToolsIcon.ico; hiddenimports: pylocres, pypresence, PIL



### 23. Radiobutton — inserir na posição da referência
- Checkbutton abaixo do card 2 no Editor: "Inserir nas posições do CSV de referência"
- Desactivado por defeito; activa quando CSV de referência é carregado
- Toggle live — trace_add("write", ...) chama _ed_reorder_by_ref():
- ON → reordena _ed_rows pela ordem do CSV de referência (desconhecidos no fim)
- OFF → volta à ordem original do CSV carregado (novas entradas no fim)
- _ed_orig_key_order guardado quando CSV é carregado pela primeira vez



### 24. Bug fixes
- _c_import_to_editor desapareceu — corpo foi absorvido em _ed_reorder_by_ref numa substituição Python; recriado correctamente como método separado
- Settings botões duplicados — segundo par de Guardar/Cancelar removido
- Painel update não aparecia — janela 290px → 360px; botão colocado após _check_update estar definida
- Botão download ficava escondido — pré-criado com grid_remove(); morfagem do botão Verificar elimina necessidade de novo widget



### 25. Janela de Definições — não bloqueia a janela principal
- Removido grab_set() da janela de definições
- Adicionado transient(self) + attributes("-topmost", True)


### 26. Barra de botões no Editor CSV
- Nova barra de botões adicionada entre o label "Key" e o painel de hotkeys
- Botões:
- ↕ Reordenar por referência (amarelo) — esquerda
- 📋 Exportar modificadas (verde) — direita
- 📗 Exportar seleccionadas (cian) — direita
- Correção: ep.pack() agora ocorre ANTES de hk_ed.pack() (painel de hotkeys fica abaixo)


### 27. Correção de crash no selecionar
- Método _ref_sync_to_key() atualizado com verificações de segurança:
- Verifica se _ref_sync existe antes de chamar .get()
- Verifica se _ref_tree existe e está visível
- Verifica se _ref_col_key e _ref_all_iids existem


### 28. Correção de crash no sincronizar scroll por key
- Método _ref_sync_to_editor() atualizado com verificações de segurança:
- Verifica se _ref_sync existe antes de chamar .get()
- Verifica se _ref_tree existe e está visível (winfo_exists())
- Verifica se _ed_all_iids existe
- Verifica se etree existe e está visível
- Método _ref_sync_to_key() atualizado com try/except
- Método _ed_on_select() atualizado com try/except
- Método _ed_ctx() atualizado com try/except
- Método _ref_ctx() atualizado com try/except
- Corrigido selection_set(iid) para selection_set((iid,)) (tuple)
- Método _ed_on_select() atualizado com try/except
- Método _ed_ctx() atualizado com try/except
- A janela de definições fica sempre à frente da principal, mas a janela principal continua totalmente interactiva



### 26. Editor CSV — remoção do botão Guardar da toolbar
- Removido save_btn (Guardar) da toolbar do editor
- Mantidos todos os restantes botões: Guardar como, Repor entrada, Desfazer tudo, Exportar modificadas, Exportar seleccionadas
- Ctrl+S continua funcional (chama _ed_save → _ed_save_as se sem path)



### 27. Aba Comparar — edição inline + menu contextual
- Duplo-clique em Key → Entry readonly (seleccionar e copiar, não editar)
- Duplo-clique em Source ou Target → Entry editável; Enter/FocusOut confirma; Tab avança; Esc cancela
- Edições actualizam _cmp_data e o treeview
- <<TreeviewSelect>> fecha qualquer inline entry aberto
- Menu contextual (clique direito) com: Copy Key / Copy Source / Copy Target / — / Clear Source / Clear Target
- Ctrl+C — copia a key da linha seleccionada
- Ctrl+T — copia source → target
- Barra de hotkeys no fundo da aba Comparar (igual à do Editor): 2× Click, Enter, Esc, Tab, Ctrl+C, Ctrl+T



### 28. Temas — carregamento dinâmico da pasta Themes/
- load_themes() lê automaticamente todos os .ini da pasta Themes/
- Sem prefixo theme_ — o nome do ficheiro deve coincidir com [meta] name
- Exemplo: Catppuccin.ini com [meta] name = Catppuccin
- Para adicionar um tema: criar o .ini em Themes/ com a secção [colors] e [meta] name
- Para remover um tema: apagar o ficheiro .ini
- Zero alterações no .py necessárias



### 29. Editor CSV — botão ✕ no card 2 (CSV de comparação)
- Adicionado botão ✕ (vermelho) ao lado do botão "Importar no Editor" no card 2
- Ao clicar: limpa o path do CSV de comparação E remove da tabela todas as entradas que foram adicionadas por esse CSV
- Entradas que já existiam antes do import ficam intactas
- As keys adicionadas são rastreadas em _ed_cmp_added_keys (preenchido em _c_import_to_editor)
- Método _ed_clear_cmp() implementado



### 30. Editor CSV + Referência — indicadores de cor por linha
- Quando o painel de referência é aberto (_ref_load): _ref_is_open = True
- Rows do editor ficam com fundo verde escuro (#0d1a0d) — tag ind_green
- Rows modificadas ficam com fundo laranja escuro (#1a0d00) — tag ind_orange
- Quando o painel de referência é fechado (_clear_ref): _ref_is_open = False
- Rows do editor voltam às cores normais (modified/empty/normal)
- Rows do painel de referência têm sempre fundo vermelho escuro (#1a0505) — tag ind_red
- _ed_tags() verifica _ref_is_open para decidir o esquema de cores
- _ed_retag_all() reaplica tags a todas as rows após abrir/fechar referência



### 31. Temas — correcção do carregamento dinâmico
- Removido dicionário THEMES hardcoded que impedia a leitura da pasta
- Adicionada função load_themes() antes de THEMES = load_themes()
- load_theme(tid) corrigido: usa f"{tid}.ini" sem prefixo theme_
- _open_settings faz global THEMES; THEMES = load_themes() em cada abertura para detectar novos/removidos temas em tempo real



### 32. Posição da barra de hotkeys
- Editor CSV: barra de hotkeys movida de parent (tab frame) para dentro de _ed_left_pane, entre o edit panel (ep) e a treeview (tf). Ordem de pack: ep (bottom) → hk (bottom, acima de ep) → tf (expand, preenche restante)
- Comparar: barra de botões (bot) passa a ser packed com side="bottom" ANTES da barra de hotkeys. Ordem: bot (absolute bottom) → hk (above bot) → tf (expand). Hotkeys ficam imediatamente abaixo da tabela em ambas as abas



### 33. Cores de selecção por tabela
- Adicionado estilo REF.Treeview (painel de referência) com selecção a vermelho (#3a1a1a bg, C["red"] fg)
- ED.Treeview (editor) e LT.Treeview (compare, merge) com selecção a verde (#1a3a1a bg, C["green"] fg)
- Painel de referência mudado de ED.Treeview para REF.Treeview
- Rows do painel de referência voltam a cores normais (sem fundo vermelho constante); só ficam vermelhas quando seleccionadas
- Removidas: toda a lógica _ref_is_open, tags ind_green/ind_orange/ind_red, método _ed_retag_all e recoloração em massa das rows
- Modificadas (laranja) mantidas com tag modified no editor e compare



### 34. Sincronização bidirecional Editor ↔ Referência
- _ed_on_select passa a chamar _ref_sync_to_key(key) directamente
- Seleccionar uma row na tabela da esquerda (editor) → a tabela da direita (referência) salta para a key correspondente e selecciona-a automaticamente
- Se a key não existir na tabela da direita → não faz nada, sem aviso (comportamento silencioso)
- Comportamento original (RIGHT→LEFT) mantido: seleccionar na referência sincroniza com editor



### 35. Aba Comparar — reestruturação do layout
- Tabela (tf) sem padx → alarga ao mesmo tamanho que o painel de hotkeys abaixo
- Barra de filtros (radiobuttons Só em A/B/Diferente/Tudo) separada da barra de acção e movida para cima, entre a tabela e o painel de hotkeys — mesma altura visual que o painel de hotkeys
- Botões Comparar + Exportar separados em btn_bar própria, no fundo absoluto, com ipady=3 para ficarem mais visíveis
- Ordem final (de baixo para cima): btn_bar → hk (hotkeys) → filter_bar (filtros) → tf (tabela)



### 36. Aba Editor — key label panel acima dos hotkeys
- ep (painel com label de Key) deslocado para acima do painel de hotkeys
- Novo pack order dentro de _ed_left_pane: hk_ed (hotkeys, absolute bottom) → ep (acima dos hotkeys) → tf (tabela, preenche restante)
- Ordem final (de baixo para cima): hk_ed → ep → tf



### 37. Aba Comparar — barra de filtros estilo botões
- filter_bar mudada de bg=C["bg3"] (estilo hotkeys) para bg=C["bg2"] com separador bg3 no topo — aspecto idêntico à barra de botões (btn_bar)
- Radiobuttons com px=6 (mais pequenos) e pady=5 no container
- Ordem final: btn_bar (fundo) → hk (hotkeys) → filter_bar (filtros estilo btn) → tf



### 38. Editor — sincronização bidirecional Referência → Editor
- Adicionado binding <<TreeviewSelect>> na _ref_tree → chama _ref_sync_to_editor()
- _ref_sync_to_editor(): procura a key seleccionada na tabela da direita na tabela da esquerda → etree.see(iid) + etree.selection_set(iid)
- Se a key não existir no editor → silencioso (sem aviso)
- Toggle "Sincronizar scroll por key" respeita ambas as direcções



### 39. Editor — botão "Reordenar por referência"
- Adicionado ↕ Reordenar por referência na barra de pesquisa (sb), lado direito (antes do label de status)
- Chama _ed_reorder_by_ref_btn() — reordena _ed_rows pela ordem do CSV de referência
- Itens que existem na referência: reordenados pela posição da referência
- Itens que NÃO existem na referência: adicionados no final para review
- Requer CSV carregado + CSV de referência; mostra contagens no final
- Lang keys: editor.reorder_ref_btn, editor.reorder_done, editor.err_no_ref



### 40. Diálogo Procurar — referência igualado ao editor
- Geometria do diálogo de procura da referência: 400x175 → 400x210
- Botões com os mesmos tamanhos do diálogo do editor: px=12/12/10/16, ipady=4



### 41. Sincronização Editor ↔ Referência — controlo de direcção
- Adicionados radiobuttons "Sincronizar: Editor → / ← Referência" na barra de pesquisa do painel de referência (ao lado do botão Procurar)
- Nova variável _sync_master (StringVar, default "editor") — define qual tabela conduz a sincronização
- _ed_on_select só sincroniza para a referência se _sync_master == "editor"
- _ref_sync_to_editor só sincroniza para o editor se _sync_master == "ref"
- Binding <<TreeviewSelect>> da _ref_tree reactivado (estava comentado)
- Causa do bug "esquerda→direita não funcionava": o evento virtual <<TreeviewSelect>> é disparado de forma assíncrona (diferida), por isso os flags _sync_lr/_sync_rl com try/finally já estavam repostos quando o handler diferido corria — o guarda de recursão não cobria eventos assíncronos, gerando ping-pong de selecção entre as tabelas
- Solução: com o radiobutton de direcção só uma direcção fica activa de cada vez → o ciclo de realimentação deixa de ser possível
- Nota: labels dos radiobuttons hardcoded em PT (lang files não disponíveis na altura da edição)


### 42. Correção — desligar Discord Rich Presence não funcionava
- Bug: RichPresence.disable() tinha "if not self._active: return" no início
- update() põe _active = False em qualquer erro transitório de comunicação; nessa situação a ligação _rpc continuava viva mas disable() saía logo sem chamar clear()/close()
- Resultado: o status ficava preso no Discord mesmo com a opção desligada
- Correcção: disable() põe _active = False e a seguir limpa/fecha _rpc sempre que _rpc não for None (deixou de depender de _active)


### 43. Barra de progresso do update — estilo temático
- Criado estilo ttk "Themed.Horizontal.TProgressbar" em _apply_ttk_style
- Cores do tema: troughcolor = bg3, background/light/dark = green, borderwidth = 0
- thickness = 18 — barra mais espessa e visível (antes usava o estilo default fino)
- Progressbar do painel Actualizações passa a usar style="Themed.Horizontal.TProgressbar"
- Removido length=260 fixo; mantém sticky="ew" para acompanhar a largura do painel


### 44. Aba Editor — cards encostados à margem esquerda
- Frame "top" (contentor dos 3 cards de ficheiro) tinha padx=10 → criava recuo nos dois lados
- Toolbar e barra de pesquisa não tinham padx (já encostavam às margens) → assimetria visível
- padx alterado de 10 para 0; pady ajustado de (10,0) para (6,0)
- Os cards (CSV carregado / comparação / referência) ficam agora alinhados com a toolbar, a pesquisa e a tabela



### 45. Correcção definitiva — sincronização Editor → Referência não funcionava
- Diagnóstico real do bug (substitui a explicação do ponto 41):
- _ed_on_select() punha self._sync_rl = True logo no início (guarda de recursão)
- a seguir chamava _ref_sync_to_key(), cujo PRIMEIRO statement era "if self._sync_rl: return"
- como _sync_rl já estava True, _ref_sync_to_key() saía sempre sem fazer nada
- resultado: a direcção Editor→Referência estava morta; só Referência→Editor funcionava
- a causa não eram eventos assíncronos — era o mesmo flag a ser usado como guarda em dois sítios
- Sincronização reescrita de raiz:
- novo método único _sync_select(target, iids, key, master) — selecciona/scrolla a linha com a key
- flag única _syncing substitui o par _sync_lr / _sync_rl confuso
- verificação idempotente: se a linha-alvo já está seleccionada, não faz nada (corta qualquer ciclo)
- _ref_sync_to_key() e _ref_sync_to_editor() passam a ser invólucros finos sobre _sync_select()
- _ed_on_select() deixou de manipular flags de sincronização


### 46. Painel de Referência — radiobuttons de direcção da sincronização
- Adicionados na barra de pesquisa do painel de referência (ao lado do botão Procurar):
- "Sincronizar:" + radio "Editor →" + radio "← Referência"
- Variável _sync_master (StringVar, default "editor") controla qual tabela conduz
- _sync_select() só sincroniza se o master coincidir com a tabela que desencadeou a selecção
- Com apenas uma direcção activa de cada vez, o ciclo de realimentação é impossível
- Binding <<TreeviewSelect>> da _ref_tree reactivado
- Nota: labels dos radiobuttons hardcoded em PT (lang files não disponíveis na edição)


### 47. Cards de todas as abas encostados às margens da janela
- Aba Importar: frame "wrap" — padx 14 → 0
- Aba Merge Locres: frame "wrap" — padx 14 → 0
- Aba Comparar: frame "top" — padx 10 → 0
- Aba Editor já tinha sido ajustada (ponto 44)
- Todos os cards de ficheiro ficam agora alinhados com as tabelas, à largura total da janela


### 48. Tabelas dentro de frames titulados (Editor e Comparar)
- Aba Editor: a treeview passa a estar dentro de um tk.Frame "etbl"
- linha de destaque azul no topo (mesma cor do card "2. CSV de comparação")
- título do frame: "CSV carregado"
- Aba Comparar: a treeview passa a estar dentro de um tk.Frame "ctbl"
- linha de destaque azul no topo (mesma cor do card "CSV B")
- título do frame: "CSV de comparação"
- Em ambos os casos a treeview e as scrollbars passam a ser filhas do frame interior;
a ordem de empacotamento (hotkeys/painéis em baixo) mantém-se


### 49. Painel de Referência — renomeado
- Título do cabeçalho do painel: "Referência" → "CSV de Referência"
- Linha de destaque verde do cabeçalho mantida


### 50. Aba Comparar — barra de botões no lugar da status bar
- A antiga status bar (label "Selecciona dois CSVs e clica em Comparar") substituída
por uma barra de botões _cmp_btn_bar (estilo toolbar, bg2 + separador no topo)
- Lado esquerdo da barra reservado para futuras adições de botões
- O texto de estado (vc_status) foi reposicionado no lado direito da mesma barra
para não se perder o feedback das comparações


### 51. Re-aplicação de correcções da sessão anterior
- Os pontos 41–44 não estavam presentes no ficheiro carregado nesta iteração;
foram reaplicados em conjunto com as alterações 45–50
- RichPresence.disable(): deixou de depender de _active; fecha _rpc sempre que existir
- Barra de progresso do update: estilo "Themed.Horizontal.TProgressbar" (thickness 18)



### 52. Lang files — novas keys e correcção de strings hardcoded
- Identificadas 6 strings hardcoded no .py (sem suporte a lang files):
- "CSV carregado" (título do frame da tabela do editor)
- "CSV de comparação" (título do frame da tabela do Comparar)
- "CSV de Referência" (cabeçalho do painel de referência)
- "Sincronizar:" (label dos radiobuttons de direcção)
- "Editor →" e "← Referência" (textos dos próprios radiobuttons)
- lang_pt.ini — alterações:
- ref_panel_title: "Referência" → "CSV de Referência"
- Adicionado em [editor]: table_csv_title, sync_dir_label, sync_dir_editor, sync_dir_ref
- Adicionado em [compare]: table_title
- lang_en.ini — alterações:
- ref_panel_title: "Reference" → "CSV Reference"
- Adicionado em [editor]: table_csv_title = Loaded CSV; sync_dir_label = Sync:; sync_dir_editor = Editor →; sync_dir_ref = ← Reference
- Adicionado em [compare]: table_title = CSV comparison
- .py corrigido: todas as 6 strings substituídas por T() com as chaves correspondentes
- Nota: T("editor.ref_panel_title") também é usado no título do diálogo de pesquisa da referência (linha 2013) — ficará automaticamente correcto nos dois idiomas



### 53. Definições — botão Guardar inativo até haver alterações + aviso removido
- Rastreamento de alterações: variáveis _init_lang, _init_theme, _init_discord guardam os valores iniciais
- Trace em lang_var, theme_var, discord_var: ao mudar qualquer valor, _check_dirty activa/desactiva save_btn_w
- Botão Guardar criado com state="disabled" (cinzento) e só fica "normal" (verde) quando há alterações
- messagebox.showinfo removido do _save() — o botão a cinzento já serve de feedback de estado guardado


### 54. Rich Presence — continuava sempre activo mesmo ao desligar
- Causa raiz: RichPresence.__init__() chama sempre _connect() → liga ao Discord independentemente das definições
- O disable() nunca era chamado ao arranque mesmo com discord_rpc = "false" nas definições
- Correcção: no bloco de arranque (if __name__ == "__main__"), após criar rpc:
se s.get("discord_rpc", "true") == "false" → rpc.disable()
- A partir de agora, a preferência guardada é respeitada desde o primeiro segundo


### 55. Aba Merge — tabela dentro de frame "LOCRES modificado" + barra de botões
- Treeview da aba Merge envolvida num tk.Frame "mtbl" (row=5 no grid de wrap)
- Linha de destaque no topo: cor do card "1. Locres base" = C["accent"]
- Título do frame: T("merge.table_title") → PT="LOCRES modificado" / EN="Modified LOCRES"
- Barra de botões _mg_btn_bar para futuras adições (lado direito do header, como na aba Comparar)
- lang_pt.ini e lang_en.ini: adicionada chave table_title na secção [merge]


### 56. Aba Importar — segundo card (CSV traduzido) com cor azul
- Função file_card recebeu parâmetro color=None; usa C["accent"] como cor default
- file_card(1, ..., color=C["blue"]) → linha lateral e ícone do card 2 ficam azuis (igual ao CSV B)


### 57. Aba Editor — key strip entre hotkeys e tabela; botões maiores; minsize ajustada
- _ed_key_var criado antecipadamente (antes de ep.pack) para ser partilhado pelos dois painéis
- Novo frame "ks" (key strip) adicionado com side="bottom" entre hk_ed e etbl:
- linha de destaque accent no topo + label "Key:" + Entry readonly com _ed_key_var
- mostra sempre a key seleccionada mesmo sem o painel de edição expandido
- Botões do frame do fundo (reordenar / exportar) com ipady=4 — ligeiramente maiores
- minsize da janela principal: 960×700 → 960×740


### 58. Janela de Definições — mais alta para a barra de progresso não ficar escondida
- Geometria de abertura: 460×360 → 460×420 — dá espaço ao Progressbar (thickness=18 + padding)


### 59. Auto-update — timeout do batch aumentado
- "timeout /t 4" → "timeout /t 8" — mais tempo para o processo anterior terminar antes de copiar e relançar


### 60. Erro "Failed to load Python DLL" após update (imagem 1) — explicação
- Causa mais provável: antivírus (ex. Windows Defender) bloqueia a extracção de python314.dll
para a pasta _MEI... do PyInstaller ao relançar o novo exe
- Solução: adicionar a pasta da aplicação e o Temp do utilizador às exclusões do antivírus
- O timeout aumentado (ponto 59) atenua casos de conflito de timing, mas não resolve o AV
- Alternativa definitiva: compilar com --onedir em vez de --onefile (elimina a extracção temp)


### 61. Sobreposição Discord (overlay) — posição não controlável pelo código
- A posição dos ícones da sobreposição Discord (voz/chamada) é gerida pelo próprio Discord
- Não existe API pypresence nem parâmetro RPC que controle onde o Discord renderiza o overlay
- O utilizador pode ajustar a posição nas Definições do Discord → Sobreposição no jogo



### 62. Aba Editor — key strip "Key:" removido
- Frame ks (key strip entre hotkeys e tabela) eliminado — era redundante com o painel de edição
- minsize da janela principal: 960x700 (reposto ao valor anterior)


### 63. Aba Merge — status bar acima do frame substituída por barra de botões
- Substituída a antiga tk.Frame bg3 com o label "Selecciona os dois ficheiros..."
por uma barra de botões _mg_btn_bar_top (estilo bg2 + separador no topo)
- Status vm_status movido para o lado direito da barra (igual ao Comparar)


### 64. Painel CSV de Referência — reorganização da barra de pesquisa
- Checkbutton "Sincronizar scroll por key" removido do cabeçalho e movido para a barra sb
- Radiobuttons de direcção passaram para tk.Radiobutton nativo para suportar state=disabled
- Trace em _ref_sync: _upd_radios activa/desactiva os radios conforme o estado do checkbox
- Organização: [Procurar] | [checkbox Sincronizar] | [Radio Editor] [Radio Referencia]


### 65. Definições — barra de progresso sempre visível
- Removido pb.grid_remove() — progressbar sempre visível
- Estilo revertido para default ttk — tamanho normal
- Janela de Definições: geometria 460x420 → 460x440


### 66. Definições — botão Guardar: comportamento visual corrigido
- Removida a mudança de bg em _check_dirty (causava flash visual ao activar)
- Botão criado com bg="#2a4a2a", fg=green; só o state muda (disabled/normal)


### 67. Ícone da janela — caminhos de fallback + reaplicar após rebuild
- App.__init__: procura o .ico em ASSETS/Data/ e BASE/Data/ (fallback pós-update)
- Armazena em self._app_icon para ser partilhado por todos os diálogos
- _rebuild(): reaplicar via after(50,...) — reaparece após mudança de tema
- Se .ico não estiver no pacote PyInstaller é um problema de build (add-data no spec)



### 68. Build spec — corrigido para PyInstaller 6+ e assets em falta
- Removido block_cipher (eliminado no PyInstaller 6.0) e todas as referências a cipher=block_cipher
- Removido a.zipfiles do EXE (não existe no PyInstaller 6+)
- PYZ simplificado: PYZ(a.pure)
- Adicionado à datas: ('Lang', 'Lang') e ('Themes', 'Themes') — sem estes, idioma e temas não carregam
- Data/LocresToolsIcon.ico e Data/banner.png mantidos


### 69. Janela de Definições — altura auto-ajustada ao conteúdo
- Após construir todos os widgets: win.update_idletasks() + win.geometry com winfo_reqheight()
- A janela passa a ter sempre a altura certa independentemente do conteúdo ou tema


### 70. Aba Comparar — frame "CSV de comparação": cor alterada para red (CSV A)
- Linha de destaque e título do frame ctbl: C["blue"] → C["red"]


### 71. Aba Importar — labels dos cards com cor igual ao ícone
- file_card: label do título fg=C["fg3"] → fg=color (a cor do card)


### 72. Aba Merge — labels dos cards com cor igual ao ícone; ícone no frame "LOCRES modificado"
- file_card_m: label do título fg=C["fg3"] → fg=color
- Frame "LOCRES modificado" (mtbl_hdr): adicionado ícone U+1F4E6 do lado esquerdo do título


### 73. Aba Comparar — ícones nos cards CSV A e CSV B
- Loop dos cards reestruturado para incluir campo icon; adicionados U+1F4C4 (CSV A) e U+1F4CA (CSV B)


### 74. Aba Editor — ícones nos 3 cards + checkbox inserir movido
- Card 1 (CSV carregado): ícone U+1F4C2 (pasta aberta), cor accent
- Card 2 (CSV comparação): ícone U+1F50D (lupa), cor blue
- Card 3 (CSV referência): ícone U+1F4CB (clipboard), cor green
- Checkbox "Inserir nas posições do CSV" movido para dentro de inn2_hdr (card 2), side=right
- Removido o Checkbutton standalone de top


### 75. Painel CSV de Referência — ícone no cabeçalho
- hdr_inn: adicionado label com U+1F4CB (clipboard) verde antes do título


### 76. Aba Editor — key strip restaurado; Key row removido do ep
- Frame ks (Key strip entre hotkeys e tabela) restaurado
- Key row (kr) removido do ep — agora só o key strip mostra a key seleccionada
- ep fica apenas com a linha de destaque + barra de botões (bb)


### 77. Painel CSV de Referência — barra de pesquisa: aspecto de buttons + estilo do Comparar
- sb alterado de bg3 para bg2 com separador no topo (igual a _cmp_btn_bar do Comparar)
- Checkbutton Sincronizar: indicatoron=0 — aspecto de botão toggle
- Radiobuttons Editor/Referência: indicatoron=0 — aspecto de botões radio
- Enable/disable dos radios via trace em _ref_sync mantido



### 78. Instrução: .txt apenas (sem .md até novo aviso)
- A partir desta iteracção só é actualizado o .txt; .md será gerado quando pedido


### 79. Aba Importar — file_card refactorizada (pack) + botões coloridos + novas captions
- file_card migrada de grid para pack (icon imediatamente à direita da barra de cor)
- Adicionado parâmetro btn_key; botões usam mkbtn_c com a cor do card
- Card 1 (Locres original): ícone 📦, botão T('import.open_locres')
- Card 2 (CSV traduzido): ícone 📊, botão T('import.open_csv')
- Card 3 (Locres saída): ícone 💾 cor green, botão T('import.save_locres')
- Lang PT e EN: adicionados open_locres, open_csv, save_locres


### 80. Aba Comparar + Aba Editor — ícones nos frames de tabela
- Compare: ctbl recebe header row com ícone 📄/red + título
- Editor: etbl cor alterada de blue para accent; header row com ícone 📂/accent + título


### 81. Aba Editor — wrapper frame laranja (ed_tools) para as barras de ferramentas
- Novo tk.Frame ed_tools com linha laranja no topo, sem título
- tb (toolbar) e sb (search bar) passam a ser filhos de ed_tools
- ed_tools posicionado entre os cards e o frame CSV carregado


### 82. Aba Editor — botão 'Procurar...' no card 3 renomeado
- Botão do ref_r2 usa T('import.open_csv') = '📂 Abrir CSV'


### 83. Aba Merge — ícones dos cards 1 e 2 alterados para 📦
- file_card_m(0): 📦 (LOCRES base)
- file_card_m(1): 📦 (LOCRES novas keys)


### 84. Painel CSV de Referência — barra de pesquisa: toggle mkbtn_c + mkradio_c
- Checkbutton Sincronizar substituído por toggle frame+label com hover/select igual a mkbtn_c
- Radiobuttons de direcção restaurados para mkradio_c (aspecto de botão)
- _upd_radios: cursor hand2/vazio para indicar estado enable/disable


### 85. Abas — aspecto de botões + ícones melhorados
- TNotebook.Tab: background/foreground do tema; selected usa tab_active_bg/tab_active_fg
- Hover state: tab_hover_bg
- Editor CSV: ✏️ → 📝 nos lang files
- Merge Locres: 🔀 → 📦 nos lang files


### 86. Progressbar — cores do tema + estilo reaplicado
- _apply_ttk_style: Themed.Horizontal.TProgressbar usa C['pb_trough'] e C['pb_fill']
- pb widget volta a usar style='Themed.Horizontal.TProgressbar'
- thickness=14 (tamanho razoável e visível)


### 87. Temas — novas chaves de cor
- load_theme(): adicionados pb_trough, pb_fill, tab_bg, tab_fg, tab_active_bg, tab_active_fg, tab_hover_bg
- Gruvbox_Dark.ini: pb_trough=#3c3836, pb_fill=#b8bb26, tab_active_bg=#fabd2f, tab_active_fg=#282828
- Todos os outros temas herdam valores-padrão das cores já existentes



### 88. Tema padrão alterado para Gruvbox Dark
- load_settings fallback, load_theme na startup, e combo das Definições: 'catppuccin' → 'Gruvbox Dark'


### 89. Posição dos ícones nos cards: alinhados com o topo (como na aba Merge)
- Compare, Editor e Import: padx=(10,6), pady=(8,0) nos icon labels (era pady=8 = centrado)
- Merge já estava correcto — não foi alterado


### 90. Janelas de Definições e Info: uma só instância
- _settings_win e _info_win armazenam referência; se janela existe, faz lift() e sai
- WM_DELETE_WINDOW limpa o atributo ao fechar


### 91. Definições: ícone 🛠️ no cabeçalho + botões coloridos
- Header da janela: row com 🛠️ + label 'Definições' (antes era só label)
- Botão Definições na barra: mkbtn_c accent + T('app.settings_btn') = '🛠️  Definições'
- Botão Info: mkbtn_c blue + T('app.info_btn') = 'ℹ  Info'
- Lang PT/EN: settings_btn e info_btn actualizados


### 92. Janela Definições: auto-fit melhorado
- update() em vez de update_idletasks() + min height 400px + width 480px


### 93. Aba Comparar: botões de selecção de ficheiro coloridos + chaves de tradução separadas
- CSV A: mkbtn_c red, T('compare.browse_a') = '📂 Abrir CSV A'
- CSV B: mkbtn_c blue, T('compare.browse_b') = '📂 Abrir CSV B'
- browse_a e browse_b adicionados a lang PT e EN


### 94. Cores dos filtros e botões
- Editor 'Todas': C['fg'] → C['yellow'] (= 'Exportar modificadas')
- Compare 'Tudo': C['accent'] → C['yellow']
- Compare label 'Mostrar': bg corrigido de C['bg'] para C['bg2'] (corresponde à toolbar)
- Editor 'Guardar como...': C['fg'] → C['blue'] (= 'Importar no Editor')


### 95. Card 2 do Editor: checkbox 'Inserir nas posições' → aspecto de botão
- indicatoron=0, bg=bg3, selectcolor=tint(blue), relief=flat, bd=1, padx=8, pady=3
- .config(state=...) continua a funcionar (tk.Checkbutton nativo)


### 96. LOCRES capitalizado em toda a app
- Lang PT e EN: 'locres'/'Locres' → 'LOCRES' nas strings visíveis ao utilizador
- Não alteradas variáveis, funções, extensões de ficheiro, nem imports do Python



---
## PEDIDOS REGISTADOS PARA PROXIMAS ITERACOES
- Import tab: novo tk.Frame com tabela para mostrar LOCRES aberto/final (PanedWindow)
- Hotkeys panels: collapsible/expandable
- TODAS as cores como entradas separadas no ficheiro de tema
- TODOS os labels/icones nas ficheiros de Lang
- Sync checkbox: activar só quando etree tiver conteúdo
- Radiobuttons de direcção: activar só quando sync ON



### 97. Logging de crash automático
- sys.excepthook = _crash_handler: interceta qualquer excepção não tratada
- Log guardado em BASE/Data/Logs/YYYY-MM-DD_HH-MM-SS.log
- Conteúdo: data, versão, traceback completo
- A pasta Logs é criada automaticamente se não existir


### 98. Aba Importar — nova tabela LOCRES + toolbar + PanedWindow
- Toolbar com linha laranja (accent), sem título, com botão 'Atualizar tabela'
- PanedWindow vertical: painel 1 = tabela LOCRES, painel 2 = log existente
- Tabela LOCRES: header accent (📦 + 'Ficheiro LOCRES'), colunas Key + Source
- _i_refresh_locres(): chama locres_to_csv para temp, lê CSV, popula treeview
- vi_locres.trace_add: auto-refresh 300ms após mudar o caminho do ficheiro
- Lang PT/EN: refresh_locres_btn, locres_table_title, open_locres, open_csv, save_locres


### 99. Posição dos ícones — todos os cards convertidos para grid layout
- Import file_card: pack → grid (icon row=0, col=1; título row=0, col=2; entry row=1; btn col=3)
- Compare loop: pack → grid idêntico
- Editor fr1, fr2, ref_fr: pack → grid; fr2 usa sub-frame _hdr2 para título + checkbox
- Todas as tabs ficam visúlmente iguais ao Merge (Image 6)


### 100. Editor card 2 — checkbox 'Inserir nas posições' → aspecto de mkbtn_c
- indicatoron=0, bg=tint(orange), fg=orange, selectcolor=orange, relief=flat, bd=0, padx=12, pady=4
- Cor orange para distinguir de 'Importar no Editor' (blue)
- .config(state=...) continua a funcionar nas chamadas existentes


### 101. Tema Gruvbox Dark — chaves avançadas de personalização
- Adicionadas 24 novas chaves: card_bg, card_accent1-3, entry_bg, entry_fg,
btn_default_bg, btn_default_fg, toolbar_bg, toolbar_sep, header_bg, header_fg,
tbl_bg, tbl_fg, tbl_hdr_bg, tbl_hdr_fg, tbl_sel_bg, tbl_sel_fg,
tbl_ref_sel_bg, tbl_ref_sel_fg, tbl_alt_row, hotkey_bg, hotkey_fg,
log_bg, log_fg, status_fg, dialog_bg, dialog_accent, pane_sash
- Todos com valores do Gruvbox Dark; outros temas herdarão defaults das chaves base



### 102. Ficheiros de tema — actualizados com novas chaves + comentários
- 7 temas actualizados: Nord, One Dark, Synthwave, Tokyo Night, Tropical, Cyberpunk, Monokai
- Cada tema tem agora 50 chaves de cor (15 base + 35 avançadas)
- Chaves base decoradas com comentário inline a explicar o propósito
- Chaves avançadas organizadas em secções com cabeçalhos de comentário:
- Barra de Progresso (pb_trough, pb_fill)
- Abas de Navegação (tab_bg, tab_fg, tab_active_*, tab_hover_bg)
- Cards de Ficheiro (card_bg, card_accent1-3)
- Campos de Texto (entry_bg, entry_fg)
- Botões (btn_default_bg, btn_default_fg)
- Barras de Ferramentas (toolbar_bg, toolbar_sep)
- Cabeçalhos de Secção (header_bg, header_fg)
- Tabelas e Listas (tbl_bg, tbl_fg, tbl_hdr_*, tbl_sel_*, tbl_ref_sel_*, tbl_alt_row)
- Painéis Especiais (hotkey_*, log_*, status_fg, dialog_*, pane_sash)
- Valores derivados coerentemente das cores base de cada tema
- Nomes das chaves mantidos em inglês para compatibilidade com load_theme()


### 103. Janela de Definições — auto-fit corrigido definitivamente
- Bug: x e y só estavam definidos no ramo else do if reopen_geo → NameError ao re-abrir
- Correcção: usa win.winfo_x() e win.winfo_y() APÓS a geometria ser aplicada
- after(1, _fit) garante que o cálculo corre depois do layout estar completo
- req_h + 4px de margem para evitar corte do último elemento



### 104. Botão Info desactivado quando Definições está aberto
- Novo método _set_info_btn_enabled(bool): altera cor/cursor do botão Info
- _open_settings(): chama _set_info_btn_enabled(False) ao abrir
- WM_DELETE_WINDOW das Definições: chama _set_info_btn_enabled(True) ao fechar
- _open_info(): retorna imediatamente se _settings_win existir
- self._info_btn_w: referencia guardada ao criar o botão Info


### 105. Cabeçalho da janela de Definições — ícone e texto alinhados
- Substituídos dois tk.Label separados por um único label com 🛠️ + texto
- No mesmo Label: fonte, cor e padding uniformes — sem desalinhamento de baseline


### 106. Aba Importar — tabela LOCRES: coluna Target + overlay CSV laranja
- Adicionada coluna 'tgt' (Target) à tabela; selectmode='extended'
- Tag 'translated': foreground = C['orange'] (laranja)
- _i_key_to_iid: dicionário {key: iid} construido em _i_refresh_locres
- vi_csv.trace_add: auto-chama _i_update_csv_overlay 300ms após mudar o CSV
- _i_update_csv_overlay: lê CSV, preenche coluna tgt, marca rows a laranja, selecciona todas
- _i_on_locres_select: ligado a <<TreeviewSelect>>; re-adiciona à seleção qualquer iid traduzido que saia
- _i_refresh_locres: chama _i_update_csv_overlay no final (para manter overlay se CSV já estava carregado)



### 107. Hotkeys colapsáveis — Editor e Comparar
- Editor: hk_ed dividido em _hk_hdr (cabeçalho clícavel) + hk_body (conteúdo)
- Cabeçalho mostra seta ▾/▸ + primeiro fragmento do hint
- Click em qualquer ponto do cabeçalho colapsa/expande hk_body via pack_forget/pack
- Comparar: filter_bar igualmente dividido em _fb_hdr + fb_inn colapsável
- Label 'Mostrar:' permanece visível no cabeçalho mesmo quando colapsado


### 108. Botão 'Inserir nas posições do CSV' — cor corrigida + grey quando inativo
- Estado inativo (disabled): bg=bg3, fg=fg3 (cinzento)
- Estado ativo (normal): bg=tint(yellow), fg=yellow (igual a 'Exportar modificadas')
- Estado selecionado (checked): selectcolor=yellow
- Os dois sítios que chamam .config(state=...) passam a actualizar também bg e fg


### 109. Janela Definições — auto-fit corrigido definitivamente
- Causa raiz: inner.pack(expand=True) fazia o frame expandir para preencher a janela
e winfo_reqheight() devolvia a altura actual da janela, não a altura mínima do conteúdo
- Correção: inner.pack(fill='x') sem expand — o frame tem a altura natural do conteúdo
- Geometria inicial: 480x1 (altura mínima) para que winfo_reqheight seja correcto
- _sx/_sy sempre definidos (tanto no ramo reopen_geo como no ramo normal)
- after(10, _fit): tempo suficiente para o tkinter processar o layout



### 110. Hotkeys — estado persistido no .ini
- hk_ed_open e hk_cmp_open adicionados ao load_settings() com fallback "1"
- _toggle_hk e _toggle_hk_cmp: guardam o estado via save_settings(self._s) a cada click
- Na reconstrução, o painel abre/fecha conforme o estado guardado (começa no estado anterior)


### 111. Editor — cabeçalho dos hotkeys: "Hotkeys Info"
- Substituído o fragmento do hint ("Duplo-clique...") pelo texto fixo "Hotkeys Info"


### 112. Comparar — troca do colapsável: filtros estáticos, hotkeys colapsáveis
- filter_bar (Mostrar: + radiobuttons) ficou estático — sempre visível
- _hk_cmp_outer (hotkeys) ficou colapsável com cabeçalho ▾/▸ + "Hotkeys Info"
- Estado persistido em hk_cmp_open
- Ordem de pack corrigida: filter_bar packed depois de _hk_cmp_outer → fica entre hotkeys e tabela


### 113. Janela Definições — cabeçalho com ⚙️ + texto próximo
- Substituído label único "⚙️ {T(...)}" — ícone ⚙️ não tem a largura dupla do 🛠️
- info_title e window_title actualizados nos lang files com ícones (ℹ, ⚙️)
- Código limpo: T("info.info_title") e T("settings.window_title") sem prefixos hardcoded


### 114. Ícones movidos do código para os lang files
- merge.browse_btn: removido "📂 " + T(...) do código; ícone no lang file
- info.info_title: removido "ℹ  " do f-string; ícone no lang file (ℹ  Info)
- settings.window_title: removido "⚙️ " do f-string; ícone no lang file (⚙️ Definições)
- merge.browse_btn: ícone corrigido de 📄 para 📦 (ícone correcto do LOCRES)


### 115. Botão "Inserir nas posições" — texto legível quando seleccionado
- trace em _ed_insert_at_ref: fg=C["bg"] (escuro) quando checked, fg=C["yellow"] quando unchecked
- selectcolor=_tint(C["yellow"]) para fundo amarelo claro quando marcado
- Estado disabled: bg=bg3, fg=fg3 (cinzento)


### 116. Settings — "Guardar" → "Aplicar"
- Botão de gravar usa T("settings.apply_btn")
- apply_btn já existia nos lang files do utilizador (✔  Aplicar [Enter])


### 117. Settings — "Cancelar" → "Sair"
- Botão usa T("settings.exit_btn")
- exit_btn = Sair / Exit adicionado aos lang files output


### 118. Aba Importar — toolbar itool: botões de acção integrados, refresh removido
- btn_row eliminado (row=3); botões Gerar LOCRES + Exportar CSV movidos para itool_inn
- Botão "Atualizar tabela" removido do itool
- itool mantém linha accent no topo; PanedWindow desceu de row=5 para row=4


### 119. Editor — search bar (sb) com a mesma cor da toolbar (tb)
- sb: bg=C["bg3"] → bg=C["bg2"] (uniforme com o frame toolbar acima)
- Radiobuttons, labels e separador de sb actualizados para bg2


### 120. Aba Importar — overlay CSV reescrito completamente
- Entradas EXISTENTES (no LOCRES e CSV): Target preenchido só se CSV tiver tradução; tag original mantida (sem laranja)
- Entradas NOVAS (só no CSV): inseridas na posição relativa do CSV via tree.index(last_ref_iid)+1
- _i_new_iids: set de iids das linhas novas; apagadas no reset do overlay
- _i_original_tags: dict iid→tag original para reset correcto
- Sem selecção forçada — laranja vem só do tag (selecção normal = verde)
- IL.Treeview: estilo com selecção verde (igual a LT/ED); laranja só do tag "translated"


### 121. Aba Importar — contadores Entradas/Novas no cabeçalho da tabela
- _i_count_total (StringVar): "Entradas: X" — actualizado em _i_refresh_locres
- _i_count_new (StringVar): "Novas: X" em laranja negrito — actualizado em _i_update_csv_overlay
- Posição: à direita do frame loc_hdr, mesmo nível que "Ficheiro LOCRES"
- Ficam vazios enquanto não há ficheiros carregados; "Novas" só aparece se existirem


### 122. Crash logging — limite de 5 ficheiros com rotação
- MAX_LOGS = 5: lista logs existentes ordenados por data de modificação
- Se ≥ 5 ficheiros: reutiliza o nome do mais antigo (sobrescreve)
- Se < 5 ficheiros: cria novo com timestamp actual


### 123. Fixes de crash / regressões
- card 2 editor: r2 = tk.Frame(...) estava em falta após revert do botão checkbox → NameError corrigido
- pack(in_=r2) eliminado (tkinter não permite reparenting) — checkbox permanece em _hdr2
- ConfigParser inline_comment_prefixes: só ";" (não "#") para não comer cores hex



### 124. Aba Editor — tag "cmp_new" (teal) para entradas novas do CSV de comparação
- etree.tag_configure("cmp_new", foreground=C["cyan"], background="#0a1e20")
- _ed_pop_all: se key ∈ _ed_cmp_added_keys → substitui tag base por "cmp_new"
- Laranja da tabela já estava associado a outra situação; teal/azul distingue entradas novas


### 125. Radiobuttons Editor/Referência — completamente inertes quando sync desactivado
- Substituídos mkradio_c por botões custom com guard: verificam _ref_sync.get() antes de qualquer evento
- Quando desactivados: <Enter>, <Leave>, <Button-1> retornam imediatamente (sem efeito visual/funcional)
- Ambos usam C["accent"] (mesma cor)
- _sync_master.trace_add adicionado para actualizar cores quando selecção muda
- _upd_radios: greying completo (bg3/fg3) quando sync OFF; restaura estado seleccionado quando ON


### 126. Checkbox "Inserir nas posições do CSV" — cores iguais ao sync toggle
- Desactivado (state=disabled): bg=bg3, fg=fg3
- Enabled+desmarcado: bg=bg2, fg=fg3 (igual ao sync OFF)
- Enabled+marcado: bg=C["accent"], fg=C["bg"] (igual ao radio Editor seleccionado)
- Hover: activebackground=C["accent"], activeforeground=C["bg"]


### 127. Checkbox "Sincronizar scroll por key" — cor de activado = "Importar no Editor" (blue)
- _stint = _tint(C["blue"]) (era green)
- ON: bg=_tint(blue), fg=blue; hover ON: bg=blue, fg=C["bg"]


### 128. Ícones adicionados aos lang files (PT e EN) para botões/radios/checkboxes sem ícone
- filter_only_a: "A→", filter_only_b: "←B"
- filter_diff: "≠", filter_all (compare): "≡ Tudo", filter_all (editor): "≡ Todas"
- filter_modified: "✏", filter_empty: "○"
- ref_sync_label: "🔗 Sincronizar scroll por key"
- insert_at_ref: "📌 Inserir nas posições..."
- exit_btn: "✕ Sair"


---
## PENDENTES
- Ícones nos radiobuttons/checkboxes do lang: verificar se todos ficaram com ícone correcto

---

## 🏷 v1.6 · 2026-05-21

## 129 · Função `add_tip()` — tooltip temático global
- Nova função utilitária `add_tip(widget, text, delay=600, font_size=9, offset=(0,4))`
- Usa cores do tema actual (`C` dict global): `bg=bg3`, `fg=fg`, borda=`accent`
- `delay`, `font_size` e `offset` configuráveis por chamada
- Prova de conceito testada no checkbox `_ref_pos_cb` com sucesso
- Função mantida no código para uso futuro (ver ToDo #4)

## 130 · Checkbox "Inserir nas posições" — posicionamento corrigido
- `sticky="e"` em coluna com `weight=1` → margem direita fixa de **190px**
- Borda direita do checkbox alinhada com a borda direita do entry abaixo
- Posição respeitada ao redimensionar a janela

## 131 · Tooltip no checkbox `_ref_pos_cb`
- `add_tip(self._ref_pos_cb, T("editor.insert_at_ref"))`
- Aparece após 600ms de hover com caption completo

---

## 🏷 v1.7 · 2026-05-22

## 132 · Ícone checkbox "Inserir nas posições" → `⋮→`
- Substituído `📌` por `⋮→` — símbolo Unicode que responde ao `fg` do tema
- Alterado apenas nos lang files (`insert_at_ref` em `[editor]`)

## 133 · Modo Botão — implementação completa
- Renomeado de "Modo Compacto" para **Modo Botão**
- Checkbox nas Definições → Aparência; estado guardado em `Settings.ini`
- Sistema `_reg` / `_reg_lbl` / `_reg_radio` — só muda `text`, mantém dimensões
- Tooltips automáticos em todos os widgets registados via `_reg`
- `_check_dirty` inclui `icons_only` — botão Guardar activa ao mudar

## 134 · Registo completo no Modo Botão
- Todos os botões, radiobuttons e checkboxes da UI registados
- Header, Import, Compare, Editor, Merge — cobertura total

## 135 · Tooltip segue ponta do rato
- Posição: `e.x_root + 12`, `e.y_root + 16` — aparece junto ao cursor
- `<Motion>` mantém posição actualizada enquanto o rato se move

## 136 · Botões Definições + Info — tamanho reduzido
- `px=6`, `width=4` — metade do tamanho anterior
- Ambos com dimensões iguais; ícone `🛠️` reposto

## 137 · Botões Compare — dimensões igualadas ao Editor
- `px=8`, `ipady=4` — igual à barra `ep` do Editor

## 138 · Crash log — captura erros de arranque
- `try/except` à volta de `App(s, rpc)` + `report_callback_exception` override
- `import datetime, traceback` movidos para o topo


---

## 🏷 v1.8 · 2026-05-22
