# LocresTools — Steps Log

> **⚠ INSTRUÇÃO PARA IA — OBRIGATÓRIO ANTES DE QUALQUER ACÇÃO**
>
> Recebeste o `steps.md`. Confirma primeiro o upload/disponibilidade destes ficheiros:
>
> | Ficheiro | Prioridade |
> |----------|-----------|
> | `locres_csv_importer.py` | Obrigatório |
> | `PROJECT_KNOWLEDGE.md` | Obrigatório — ler na íntegra |
> | `lang_pt.ini` + `lang_en.ini` | Obrigatório |
> | `Changelog.txt` | Obrigatório |
>
> Ordem de leitura obrigatória após confirmação dos ficheiros:
> 1. `steps.md`
> 2. `PROJECT_KNOWLEDGE.md` (na íntegra)
> 3. `Changelog.txt`
>
> Aguarda os ficheiros obrigatórios antes de iniciar trabalho.
> **NÃO inicies trabalho antes de ter os ficheiros.**
>
> **Regra de manutenção:**
> Actualiza este ficheiro após **cada acção**.
>
> **Comando "nova regra:":**
> Quando o utilizador disser **"nova regra: (texto)"**, gravar obrigatoriamente
> em **`PROJECT_KNOWLEDGE.md`**, **`steps.md`** E **`AGENTS.md`** (todos, nunca só um).
> Confirmar ao utilizador que foi gravado nos três ficheiros.
> Limite de escrita: **100 entradas**.
> Ao adicionar a 101ª entrada, remove a mais antiga.
> Mantém sempre a versão actual actualizada no topo.
> Quando houver mudança de versão, demarca no histórico com um cabeçalho dedicado
> antes da primeira entrada da nova versão (ex.: `### 🔖 Mudança de versão — v2.1 (YYYY-MM-DD)`).
>
> **Tipo de cada passo:** `*(NEW)*` nova funcionalidade · `*(UPD)*` actualização · `*(FIX)*` bugfix

---

## Versão actual: v2.0

## Últimas 100 entradas

**1. [UPD] Documentação base — harmonização de regras** *(v2.0)*
- `AGENTS.md`, `PROJECT_KNOWLEDGE.md` e `steps.md` alinhados no mesmo fluxo de arranque obrigatório
- Versão corrente consolidada em `v2.0` nos ficheiros de contexto
- Regras de logs/documentação unificadas para evitar instruções contraditórias

**2. [FIX] Style 2/Transparente — crash `icons_only` + bloco de ícones** *(v2.0)*
- Corrigido o uso de estado de modo para evitar `NameError` no caminho do Modo Transparente
- Corrigida indentação no loop de `_apply_icon_mode` (`if widget.winfo_exists()` / `if _ICONS_ONLY`)
- Validação executada com sucesso: `python -m py_compile Data\\locres_csv_importer.py`

**3. [UPD] Definições — radiobuttons de estilo em coluna** *(v2.0)*
- `Style 1` mantém-se no topo e `Style 2` foi colocado imediatamente abaixo
- Layout mudou de horizontal para vertical no frame `_s_fr` (packs com `anchor="w"`)
- Aplicação de estilos ao trocar opção mantida e validada com `py_compile`

**4. [UPD] Definições — ordem de labels em Actualizações invertida** *(v2.0)*
- No frame de Actualizações, `Versão instalada` passou para cima e `Versão disponível` para baixo
- Inversão aplicada com swap de rows (`row=0`/`row=1`) mantendo os mesmos labels e valores
- Fluxo de update (`avail_lbl`) mantido e validado com `py_compile`

**5. [FIX] Header — botão Info mantém transparência após fechar Definições** *(v2.0)*
- `_set_info_btn_enabled(True)` passou a respeitar `Style 2 + no_btn_bg=true`
- Ao reativar o botão Info, o `bg` volta para `C["bg2"]` no modo transparente (sem flash de fundo colorido)
- Hover mantém comportamento normal; validação concluída com `py_compile`

**6. [UPD] grupoimportar — icon_size em Style 2 ajustado** *(v2.0)*
- Botão `Gerar LOCRES` passou de `icon_size=48` para `icon_size=32`
- Botão `Exportar CSV` passou de `icon_size=32` para `icon_size=24`
- Alteração aplicada nos registos `_reg(...)` do `itool` (grupoimportar)

**7. [UPD] Style 2 — regra de tamanho dos botões igual ao Style 1** *(v2.0)*
- `grupoimportar`, `grupocomparar` e `grupomerge` passam a usar o mesmo packing do Style 1 em ambos os estilos
- Removidas diferenças de `pady`/`fill` específicas do Style 2 nos blocos `itool_inn`, `ctool_inn`, `mtool_inn`
- Ajuste central também aplicado no toggle dinâmico (`_apply_transparent_mode`)

**8. [UPD] grupocomparar/grupomerge — icon_size em Style 2 para 24** *(v2.0)*
- `Comparar` e `Exportar` (grupocomparar) mudados para `icon_size=24`
- `Analisar` e `Guardar LOCRES` (grupomerge) mudados para `icon_size=24`
- `grupoimportar` mantido com configuração atual (`32` / `24`)

**9. [UPD] Editor/Style 2 — esconder Reordenar fixo + divider esquerdo** *(v2.0)*
- Na toolbar 1 do Editor, em `Style 2`, o botão fixo `Reordenar` e o divider à esquerda ficam ocultos
- Mantém-se apenas o botão extra de `Reordenar` no lado direito (sem duplicação visual/funcional)
- Em `Style 1`, o botão fixo e o divider voltam a aparecer automaticamente

**10. [UPD] Grupos — fonte de texto 12 em Style 1 (Style 2 intacto)** *(v2.0)*
- `grupoimportar`, `grupocomparar` e `grupomerge` passam a usar `fsize=12` nos botões de acção
- Registos `_reg(...)` desses botões passaram a `orig_size=12` para restaurar corretamente ao sair do Style 2
- `Style 2` mantém o tamanho por `icon_size` (sem alteração)

**11. [UPD] steps.md — limite aumentado para 100 + demarcação de versão** *(v2.0)*
- Regra de retenção alterada: manter até 100 entradas (em vez de 10)
- Nova política: ao atingir 101 entradas, remover apenas a mais antiga
- Mudanças de versão passam a ser demarcadas com cabeçalho explícito no histórico

**12. [UPD] Settings — texto do botão Sair alinhado com label Estilo** *(v2.0)*
- Cor do texto do botão `settings.exit_btn` alterada para `C["fg2"]`
- Fica visualmente igual à cor do label `settings.icons_only_label` ("Estilo")
- Alteração apenas de cor do texto; comportamento do botão mantém-se

**13. [UPD] Editor — botão `(ícone) Substituir` adicionado em Style 1 e Style 2** *(v2.0)*
- Style 1 (toolbar 2): botão `editor.replace_btn` inserido logo após `editor.search_btn`
- Style 2 (toolbar 1): após `editor.search_btn`, foi adicionado um divider e depois o botão `editor.replace_btn`
- Cor do `Substituir` definida para `C["orange"]` (igual ao botão `editor.reset_row_tbar` / "Desfazer")
- Botão registado com `_reg(...)` e `_reg_transp_btn(...)` para respeitar regras de ícones e Modo Transparente
- Novas keys adicionadas sem sobrescrever traduções: `editor.replace_btn` em `lang_pt.ini` e `lang_en.ini`

**14. [NEW] Editor — diálogo de Substituir + reposição de divider no Style 2** *(v2.0)*
- Style 2 (toolbar 1): divider movido para depois do botão `Substituir` (ordem: `Procurar` → `Substituir` → divider)
- `editor.replace_btn` passa a abrir um diálogo próprio de Substituir (`_ed_open_replace`) em vez de abrir a Pesquisa
- Novo diálogo segue a mesma temática visual do diálogo `Procurar` (layout, cores, topmost, icon, checkboxes de match)
- Ações implementadas: `Procurar seguinte`, `Substituir seguinte`, `Substituir todos`, `Limpar` e `Fechar`
- Substituição aplica-se às colunas editáveis (`source`/`target`) com opções de `match case`, `palavra completa` e `célula completa`

**15. [UPD] Editor — botões Procurar/Substituir ativos só com CSV carregado** *(v2.0)*
- `editor.search_btn` e `editor.replace_btn` passam a ficar `disabled` quando a tabela do Editor não tem CSV carregado
- Ativação/desativação centralizada em `_ed_set_find_replace_enabled(enabled)`
- Estado aplicado automaticamente quando a toolbar é recriada (`_ed_setup_toolbar_extras`) e quando a tabela é repopulada (`_ed_pop_all`)
- Regra válida para ambos os estilos (Style 1 e Style 2)

**16. [UPD] Settings — botão Verificar actualizações centrado no frame** *(v2.0)*
- No painel `Actualizações`, o botão `settings.update_btn` passou a usar `columnspan=2` sem `sticky="w"`
- Resultado: o botão fica centrado horizontalmente dentro do body/frame da secção

**17. [UPD] Settings + Themes — botões Aplicar/Sair com cores vindas do tema** *(v2.0)*
- O texto do botão `Aplicar` passou a usar a mesma cor do `Sair` (agora ambos usam `settings_btn_fg`)
- Footer de Definições passou a usar chaves de tema para `fg`, `background`, `mouseover` e `click` dos botões `Aplicar` e `Sair`
- Novas chaves adicionadas ao carregamento de tema (`load_theme`) com fallback seguro:
  `settings_btn_fg`, `settings_apply_bg`, `settings_apply_hover_bg`, `settings_apply_click_bg`,
  `settings_exit_bg`, `settings_exit_hover_bg`, `settings_exit_click_bg`
- As mesmas chaves foram adicionadas em todos os ficheiros `.ini` da pasta `Themes` (sem apagar configurações existentes)

**18. [FIX] Arranque da app — leitura de temas com BOM UTF-8** *(v2.0)*
- Corrigido crash de abertura causado por `MissingSectionHeaderError` ao ler `.ini` com BOM (`\ufeff`)
- `load_themes()` e `load_theme()` passam a ler temas com `encoding="utf-8-sig"`
- Compatível com ficheiros de tema com ou sem BOM, mantendo parser e comentários atuais

**19. [NEW] Editor — clonarX: botão ✕ no card 1** *(v2.0)*
- `self._btn_x_csv` em `column=4` do fr1, `sticky="ns"`, `_reg_transp_btn`
- `_ed_clear_csv()` = clonarX: sem confirmação, limpa path+rows+original, repopula vazia
- Desactiva Find/Replace via `_ed_set_find_replace_enabled(False)`

**20. [NEW] Merge — clonarX em section_a e section_b** *(v2.0)*
- `✕` adicionado em `file_card_m` → aplicado aos dois cards automaticamente
- Limpa `var` (vm_a/vm_b) + tabela merge (`mtbl`) + `_m_rows`
- `_reg_transp_btn(C["red"])`, padx do browse ajustado para (0,4)

**21. [NEW] Comparar — clonarX em CSV A e CSV B** *(v2.0)*
- `✕` adicionado no loop dos cards (`vc_a`/`vc_b`) via `pack(side="left", padx=(4,0))`
- Limpa `var` (vc_a/vc_b) + `ctree` (hasattr + winfo_exists)
- `_reg_transp_btn(C["red"])` aplicado

**22. [NEW] Importar — clonarX nos 3 frames + confirmação Editor** *(v2.0)*
- `file_card()`: ✕ em `column=4`, `_i_clear(v, lk)` — lógica por `label_key`
- Frame 1: limpa `vi_locres` + `_i_locres_tree`; Frame 2+3: só o entry
- Editor confirmado: Card1→`_ed_clear_csv`, Card2→`_ed_clear_cmp`, Card3→`_clear_ref`

**23. [FIX] Editor — clonarX Card 1 preserva entradas do Card 2** *(v2.0)*
- `_ed_clear_csv`: se `_ed_cmp_added_keys` não vazio → filtra rows, mantém as do Card 2
- Se Card 2 vazio → limpa tudo como antes
- Agora cumpre a regra: cada ✕ só elimina entradas do seu próprio ficheiro

**24. [UPD] Code review + docs** *(v2.0)*
- `import traceback` inline × 5 → `_tb` (já no topo)
- `except:` bare × 2 → `except Exception:`
- `_ed_original` removido (nunca lido)
- clonarX Card 1 revertido para limpar tudo
- Regra de demarcação de versão adicionada ao PROJECT_KNOWLEDGE.md

**25. [UPD] Editor — estado inteligente dos botões** *(v2.0)*
- `_ed_update_btn_states()`: Desfazer←linha mod, Desfazer tudo←tem mods, Guardar como←tem dados
- Refs: `_ed_btn_save_as`, `_ed_btn_undo`, `_ed_btn_undo_all`
- Chamada em `_ed_pop_all`, `_ed_on_select`, `_ed_reset_row`, `_ed_reset_all`, `_ed_write`

**26. [UPD] Editor — estado inteligente expandido** *(v2.0)*
- Guardar como←has_rows; Exp.mod←has_mod; Exp.sel←has_sel; Reordenar←has_ref
- `_ed_btn_exp_mod`, `_ed_btn_exp_sel`, `_ed_btn_reorder` adicionados
- Hook em load_ref e clear_ref para actualizar Reordenar

**27. [UPD] Editor — Reordenar desactivado até CSV de referência carregado** *(v2.0)*
- `_br.config(state="disabled")` na criação
- Activa: `_ref_pop_all()` → `after(100, _ed_update_btn_states)`
- Desactiva: `_clear_ref()` → `after(50, _ed_update_btn_states)`

**28. [FIX] Comparar — radiobuttons de filtro corrigidos** *(v2.0)*
- `_c_filter` agora filtra por `vc_mode` + `vc_search` em simultâneo
- `cmd=self._c_filter` adicionado aos 4 radiobuttons
- Mapeamento: `missing_in_b/a/different/all` → tags de situação em `_cmp_data`

**29. [FIX] Comparar — Exportar respeita filtro activo** *(v2.0)*
- `_c_export` agora filtra por `vc_mode` + `vc_search` antes de exportar
- Exporta só as entradas visíveis (igual ao que está na tabela)

**30. [FIX+UPD] Editor + Comparar — review fixes #1 e #2** *(v2.0)*
- #1: `_ed_open` agora chama `_validate_csv` → mensagem clara em vez de crash
- #2: `_c_get_filtered()` centraliza filtro; `_c_filter` e `_c_export` usam-no

**31. [UPD] Comparar — filtros desactivados até comparação** *(v2.0)*
- `_c_set_filter_enabled(bool)` — activa/desactiva os 4 radiobuttons
- Iniciam disabled; "Tudo" default seleccionado
- Activam após `_c_run` bem sucedido; reset a "all" em cada nova comparação

**32. [NEW] LOCRES saída + tabela Importar — ordem do CSV** *(v2.0)*
- `import_csv_into_locres`: reconstrói `new_lf` na ordem do CSV → entries extra no fim
- `_i_apply_csv_order()`: reordena `_i_locres_tree` via `tree.move()` pela ordem do CSV

**33. [FIX] Importar — botão CSV + reordenação ao mudar CSV** *(v2.0)*
- `_i_btn_csv` disabled até LOCRES carregado; `_on_locres_change` gere o estado
- `_i_apply_csv_order()` chamado em `_i_update_csv_overlay` → reordena ao carregar CSV

**34. [FIX+UPD] ultrareview fixes #1 e #2** *(v2.0)*
- `_validate_csv` adicionada a `_i_run` (CSV c) e `_c_run` (CSV a + b)
- `import re as _re` removido de L1543 → `re.search/match` directo

**35. [NEW] #11 + #12 — Validação LOCRES + Log de sessão** *(v2.0)*
- `_validate_locres(path)`: valida antes de _i_run, _m_run, _m_save
- `_session_log_init()`: cria session_*.log no arranque (máx. 10)
- `_slog(op, path, result)`: regista LOAD/SAVE/COMPARE/MERGE em Info/

**36. [UPD] Importar — reordenação optimizada + highlight laranja** *(v2.0)*
- `detach`/`reattach` em vez de `move()` → muito mais rápido
- `_i_new_key_to_iid` inclui entradas novas na ordenação
- `translated_sel` tag: laranja sólido quando seleccionado
- `_i_on_locres_select`: scan de todos os items com tag translated


**37. [UPD] Editor — toolbar dentro do card "CSV Carregado"** *(v2.0)*
- Grupo de barras (toolbar + status) movido para dentro de `etbl`
- Label de status no lado direito; search bar no mesmo grupo

**38. [NEW] Cores das tabelas via tema — 10 chaves `tbl_*`** *(v2.0)*
- `tbl_bg/fg/hdr_bg/hdr_fg/alt_row/sel_bg/sel_fg/ref_sel_*/cmp_sel_*`
- Carregadas em `load_theme` com fallbacks; novo estilo `CMP.Treeview`
- 33 temas actualizados com `tbl_cmp_sel_*` (blend automático) + mojibake corrigido

**39. [NEW] Janela "Opções de Lista" — por tabela** *(v2.0)*
- Menu de contexto em Editor/Comparar/Importar/Referência/Merge (só se houver dados)
- `ttk.Notebook` 4 tabs: Linhas, Cabeçalhos, Colunas, Outros
- Aplicar/Repor sem fechar; guarda em `[table_*]` no Settings.ini
- `_apply_all_list_options()` ao arranque/rebuild (300ms após `_rebuild`)
- **Bug crítico corrigido**: `save_settings()` apagava secções `table_*` ao gravar `[app]`

**40. [FIX] Comparar — botão ✕ com altura igual** *(v2.0)*
- `fill="y"` adicionado ao pack() do botão ✕

**41. [FIX] Editor — "Localizar" não funcionava** *(v2.0)*
- `_search_matches`: `if/elif` sem `else` → `UnboundLocalError` silencioso quando
  checkboxes desligadas → busca falhava sempre. Corrigido com `else: hit = q_c in t_c`
- `_ed_next_match_iid`: procura agora em `_ed_all_iids` (não só visíveis)
- `_ed_find_next`: reanexa linha oculta pelo filtro antes de seleccionar

**42. [CLEANUP] Removido debug temporário de `import_csv_into_locres`** *(v2.0)*
- Bloco "Primeira divergência LOCRES vs CSV L770-776" removido

**43. [UPD] "Retirar barra" — janela Info** *(v2.0)*
- `overrideredirect(True)` + drag pelo cabeçalho e banner
- Auto-dimensionada ao conteúdo real; centrada na janela principal

**44. [UPD] "Retirar barra" — janela Definições** *(v2.0)*
- `overrideredirect(True)` + drag pelo ícone/título/frame do cabeçalho
- `lift()` + `focus_force()` 20ms após abertura — corrige perda de foco

**45. [FIX] Subtítulo corrigido para "LOCRES Translation Tool for UE4"** *(v2.0)*
- Alterado em `lang_pt.ini` e `lang_en.ini`

**46. [CLEANUP] Removidas menções a "Icarus" da app pública** *(v2.0)*
- Header .py, janela Info, lang files, README.md
