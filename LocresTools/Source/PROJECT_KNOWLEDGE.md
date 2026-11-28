# LocresTools — Ficheiro de Conhecimento do Projecto

> **⚠ INSTRUÇÃO PARA IA — ARRANQUE OBRIGATÓRIO**
>
> Antes de iniciar qualquer trabalho:
>
> 1. Confirma o upload/disponibilidade destes ficheiros:
>    `locres_csv_importer.py`, `steps.md`, `PROJECT_KNOWLEDGE.md`,
>    `lang_pt.ini`, `lang_en.ini`, `Changelog.txt`
> 2. Lê por ordem: `steps.md` → `PROJECT_KNOWLEDGE.md` (este ficheiro, na íntegra) → `Changelog.txt`
> 3. Confirma ao utilizador que estás pronto e resume o estado actual
>
> Aguarda os ficheiros obrigatórios antes de continuar.

---

> Versão: **v2.0** · Jogo: Icarus · Ferramenta: UE4 .locres CSV translator  
> Última actualização: 2026-05-25 · Entradas changelog: 1–180
>
> | Versão | Data | Entradas |
> |--------|------|----------|
> | v1.2 | anterior ao changelog | base do projecto |
> | v1.3 draft | lançamento anterior | — |
> | v1.4 | 2026-05-16 | 1–51 |
> | v1.5 | 2026-05-18 | 52–97 |
> | v1.6 | 2026-05-21 | 98–131 |
> | v1.7 | 2026-05-22 | 132–150 |
> | v1.8 | 2026-05-22 | 151–157 |
> | v1.9 | 2026-05-24 | 158–180 |
> | **v2.0** | 2026-05-24 | em progresso |

---

## 1. VISÃO GERAL

Aplicação desktop Python/tkinter para traduzir ficheiros `.locres` do Unreal Engine 4 via CSV.  
Desenvolvida para localização do jogo **Icarus** — idioma alvo: **PT-PT** (Português Europeu).

- Script principal: `locres_csv_importer.py`
- Dependências: `pylocres`, `pypresence`, `tkinter` (stdlib)
- Build: PyInstaller via `build.spec`
- Discord Rich Presence suportado (opcional, desactivável)

---

## 2. ESTRUTURA DE FICHEIROS

```
D:\Projectos\LocresTools\
├── locres_csv_importer.py     ← app principal (NÃO SOBRESCREVER lang/theme files)
├── lang_pt.ini                ← traduções PT (utilizador faz edições — só ADICIONAR keys)
├── lang_en.ini                ← traduções EN (idem)
├── settings.ini               ← preferências guardadas automaticamente
├── build.spec                 ← PyInstaller spec
├── Changelog.txt              ← log de alterações (texto)
├── Changelog.md               ← log de alterações (markdown)
├── ToDo.txt                   ← ideias e funcionalidades futuras
├── PROJECT_KNOWLEDGE.md       ← este ficheiro
└── Themes/
    ├── Gruvbox_Dark.ini       ← tema padrão
    ├── Gruvbox_Dark_Vibrant.ini
    ├── Gruvbox_Dark_Blue.ini
    ├── Gruvbox_Dark_Electric.ini
    ├── Gruvbox_Dark_Green.ini
    ├── Nord.ini
    ├── One_Dark.ini
    ├── Synthwave.ini
    ├── Tokyo_Night.ini
    ├── Tropical.ini
    ├── Cyberpunk.ini
    ├── Monokai.ini
    ├── Cappuccin_Mocha.ini
    └── Dracula.ini
```

---

## 3. ARQUITECTURA DO CÓDIGO

### Sequência de arranque
```
load_settings() → load_lang() → load_theme() → RichPresence() → App(s, rpc) → mainloop()
```

### Classe principal
```python
class App(tk.Tk):
    # Tabs: Importar · Comparar · Editor CSV · Merge LOCRES
```

### Funções utilitárias globais
```python
load_themes()                          # lê todos os temas disponíveis
load_theme(tid)                        # aplica tema — preenche dict C[]
load_lang(code)                        # carrega lang_pt.ini ou lang_en.ini
T(key, **kw)                           # T("editor.save") → texto traduzido
load_settings() / save_settings(d)     # settings.ini
mkbtn_c(parent, text, cmd, color, px)  # botão colorido temático (tk.Button)
mkradio_c(parent, text, var, val, color, ...) # radio custom (Frame+Label)
mklbl / mkent / mklog                  # helpers de widgets simples
add_tip(widget, text, delay, font_size, offset) # tooltip temático
import_csv_into_locres(...)            # importa CSV → .locres
locres_to_csv(...)                     # exporta .locres → CSV
compare_csvs(pa, pb, mode)             # compara dois CSVs
```

---

## 4. SISTEMA DE TEMAS

### ConfigParser — CRÍTICO
```python
cfg = ConfigParser(interpolation=None, inline_comment_prefixes=(";",))
# SEMPRE ; como inline comment prefix — NUNCA #
# Aplicado em load_themes() E load_theme()
```

### Dict C[] — cores do tema activo (50 keys)
Keys mais usadas: `bg`, `bg2`, `bg3`, `bg4`, `fg`, `fg3`, `accent`, `blue`, `green`, `red`, `orange`, `cyan`

### Tema padrão
```python
"Gruvbox Dark"
```

### Funções auxiliares
```python
_tint(color)   # versão escurecida de uma cor (para bg de botões)
_apply_theme() # aplica C[] a todos os widgets
```

### Adicionar tema novo
Criar ficheiro `NomeDoTema.ini` na pasta Themes com as 50 keys de cor.  
O tema aparece automaticamente no selector de Settings.

---

## 5. SISTEMA DE LANG FILES

### Estrutura
```ini
[app]
title = LocresTools

[tabs]
tab_import = 📦 Importar

[editor]
save_btn     = 💾 Guardar Como
insert_at_ref = 📌 Inserir nas posições do CSV de referência

[settings]
...
```

### Função T()
```python
T("editor.save_btn")        # → "💾 Guardar Como"
T("app.title")              # → "LocresTools"
T("import.done", added=3)   # → "Adicionadas: 3   Actualizadas: 0"
```

### REGRA CRÍTICA
**NUNCA sobrescrever lang_pt.ini ou lang_en.ini** — o utilizador faz edições manuais.  
Ao adicionar keys novas: apenas APPEND na secção correcta, nunca reescrever o ficheiro.

### Ícones
Todos os ícones estão **nas lang keys**, nunca hardcoded no Python.  
Formato: `key = ícone Texto` (ex: `save_btn = 💾 Guardar Como`)

---

## 6. TABS E FUNCIONALIDADES

### Tab 1 — Importar
- Carrega `.locres` → mostra tabela IL.Treeview (key, source, target)
- Overlay CSV: detecta entradas novas (laranja), existentes (verde se traduzido)
- Botões: Gerar LOCRES · Exportar CSV
- Contadores: "Entradas: X" (fg3) · "Novas: X" (orange bold)
- Funções chave: `_i_refresh_locres()` · `_i_update_csv_overlay()`
- `_i_new_iids`: set de iids de entradas novas (inseridas do CSV)

### Tab 2 — Comparar
- Compara dois CSVs lado a lado
- Filtros: Todas · Só A · Só B · Diferentes
- Hotkeys colapsáveis (▾/▸)
- Exportar resultado

### Tab 3 — Editor CSV
- Editor principal de tradução
- Colunas: key · source · target
- Tags de linha: `modified` (amarelo) · `empty` (vermelho) · `cmp_new` (cyan) · `even` · `normal`
- Toolbar: save_as · reset_row · reset_all · export_mod · export_sel
- Filtros: Todas · Modificadas · Vazias
- Card 2 (CSV de comparação): checkbox "Inserir nas posições" + sync scroll
- Hotkeys colapsáveis

### Tab 4 — Merge LOCRES
- Funde dois ficheiros .locres
- Cards: accent (A) + blue (B) → resultado
- Botão Run (accent) · Botão Guardar (green)

---

## 7. ESTRUTURA DOS CARDS (layout grid padrão)

```python
fr.columnconfigure(2, weight=1)
# Col 0: barra colorida (width=4, sticky="ns")
# Col 1: ícone (Label font 13)
# Col 2+: título, entry, botões
tk.Frame(fr, bg=color, width=4).grid(row=0, column=0, rowspan=2, sticky="ns")
tk.Label(fr, text=icon, font=("Segoe UI", 13), ...).grid(row=0, column=1, ...)
tk.Label(fr, text=T(lkey), ...).grid(row=0, column=2, columnspan=2, sticky="w")
tk.Entry(fr, ...).grid(row=1, column=1, columnspan=2, sticky="ew", padx=(10,4))
mkbtn_c(fr, ...).grid(row=1, column=3, padx=(0,8))
```

---

## 8. TREEVIEW STYLES

```python
_sel_green = "#1a3a1a"
for n in ("LT", "ED", "IL"):
    s.configure(f"{n}.Treeview", bg=C["bg2"], fg=C["fg"], rowheight=28, font=("Consolas",9))
    s.configure(f"{n}.Treeview.Heading", bg=C["bg3"], fg=C["accent"], font=("Segoe UI",10,"bold"))
    s.map(f"{n}.Treeview",
          background=[("selected", _sel_green)],
          foreground=[("selected", C["green"])])

# REF — selecção vermelha
s.configure("REF.Treeview", ...)
s.map("REF.Treeview",
      background=[("selected","#3a1a1a")],
      foreground=[("selected",C["red"])])
```

---

## 9. FUNÇÕES DE WIDGETS

### mkbtn_c — botão colorido
```python
def mkbtn_c(parent, text, cmd, color, px=8):
    bg = _tint(color)
    b = tk.Button(parent, text=text, command=cmd,
                  font=("Segoe UI", 10), bg=bg, fg=color,
                  relief="flat", padx=px, cursor="hand2", bd=0,
                  activebackground=color, activeforeground=C["bg"])
    b.bind("<Enter>", lambda _: b.config(bg=color, fg=C["bg"]))
    b.bind("<Leave>", lambda _: b.config(bg=bg, fg=color))
    return b
# Suporta image= + compound=
```

### add_tip — tooltip temático
```python
def add_tip(widget, text, delay=600, font_size=9, offset=(0, 4)):
    """Tooltip com cores do tema (C dict global).
    Borda fina accent, fundo bg3, texto fg.
    delay: ms antes de aparecer
    """
    # Uso:
    add_tip(self._ref_pos_cb, T("editor.insert_at_ref"))
    add_tip(btn, T("editor.save_btn"), delay=400, font_size=10)
```

### Checkbox indicatoron=0 (botão toggle)
```python
cb = tk.Checkbutton(parent, text=T("key"), variable=var,
                    indicatoron=0, font=("Segoe UI", 10, "bold"),
                    bg=C["bg2"], fg=C["fg3"],
                    selectcolor=C["accent"],
                    activebackground=C["accent"], activeforeground=C["bg"],
                    disabledforeground=C["fg3"],
                    cursor="hand2", state="disabled",
                    relief="flat", bd=0, padx=12, pady=4)
# Estado disabled → activado por código quando condição satisfeita
# _upd_pos_color: trace que actualiza bg/fg conforme checked/unchecked
```

---

## 10. SISTEMA DE LOGS / CRASH

Modelo actual (v2.0): logs diários por tipo com função central `_log(...)`.

- Pastas: `Data/Logs/Error`, `Data/Logs/Warning`, `Data/Logs/Info`
- Ficheiro diário por tipo: `erro_YYYY-MM-DD.log`, `aviso_YYYY-MM-DD.log`, `info_YYYY-MM-DD.log`
- Limite: 50 ficheiros por pasta (remove o mais antigo)
- Crash handler usa `_log("erro", ...)`

Referência completa: secção **🪵 SISTEMA DE LOGS** neste ficheiro.

---

## 11. SETTINGS

```python
# Ficheiro: settings.ini
# Keys guardadas:
{
    "lang":        "pt",          # ou "en"
    "theme":       "Gruvbox Dark",
    "geometry":    "900x600+100+100",
    "discord_rpc": "true",
    "hk_ed_open":  "true",        # estado colapsado dos hotkeys Editor
    "hk_cmp_open": "true",        # estado colapsado dos hotkeys Compare
}
```

---

## 12. CSV — FORMATO

```
key,source,target
Namespace/KeyName,English text,Texto em português
```
- Encoding: **UTF-8-sig** (BOM)  
- Line endings: **CRLF**  
- Separador: vírgula

### Convenções de tradução PT-PT
- Preservar: `+{0}m`, `+{0}ms`, `+{0}%`, variáveis `{0}`, `{buildings}`, etc.
- Preservar tags: `<Important>`, `<Critical>`, `</>`
- Traduzir todo o resto para Português Europeu

---

## 13. EDITOR CSV — CARD 2 (CSV de Comparação)

### Layout _hdr2
```python
_hdr2 = tk.Frame(fr2, bg=C["bg2"])
_hdr2.grid(row=0, column=2, columnspan=2, sticky="ew", pady=(8,0))
_hdr2.columnconfigure(1, weight=1)  # checkbox aqui — margem direita fixa
# col0: título (Label)
# col1: checkbox _ref_pos_cb (sticky="e", padx=(0,190)) ← margem direita bloqueada
```

### Checkbox "Inserir nas posições"
- Posição: `sticky="e"`, `padx=(0, 190)` — borda direita alinhada com o entry abaixo
- Com `weight=1` na col1: margem direita mantida ao redimensionar
- Tooltip: `add_tip(self._ref_pos_cb, T("editor.insert_at_ref"))`
- State: inicia `"disabled"`, activa quando CSV de referência carregado

### Sync scroll
- Toggle `_ref_sync`: cor blue (`_tint(blue)` / blue)
- Radios direcção `_rad_ed` / `_rad_ref`: cor accent
- Quando sync OFF: todos os eventos ignorados, greyed (bg3/fg3)
- `_upd_radios`: traced em `_ref_sync` e `_sync_master`

---

## 14. REGRAS IMPORTANTES (para IAs)

1. **NUNCA sobrescrever** `lang_pt.ini` ou `lang_en.ini` — só ADICIONAR keys
2. **Theme ConfigParser**: SEMPRE `inline_comment_prefixes=(";",)` — NUNCA `#`
3. **Tema padrão**: `"Gruvbox Dark"`
4. **LOCRES**: sempre em maiúsculas nas strings visíveis
5. **Ícones**: SEMPRE nas lang keys, nunca hardcoded no Python
6. **mkbtn_c**: usa `tk.Button` (não Frame+Label)
7. **Ícones nos cards**: Label separado com `font=("Segoe UI", 13)`
8. **add_tip**: usar `T("secção.key")` para o texto do tooltip
9. **Encoding ficheiros**: UTF-8-sig + CRLF

---

## 15. TODO (resumo — ver ToDo.txt para detalhes)

| # | Título | Estado |
|---|--------|--------|
| 1 | Modo "Só Ícones" — toggle caption em botões/radios/checkboxes | [ ] |
| 2 | Ícones visuais por tema (PNG, Pillow) | [ ] |
| 3 | Controlo tamanho botões/ícones + show/hide labels | [ ] |
| 4 | Tooltips em todos os botões relevantes (add_tip já implementado) | [ ] |

---

## 16. CHANGELOG RESUMIDO (entradas 1–131)

| Entradas | Tema principal |
|----------|---------------|
| 1–20     | Estrutura base, tabs, import/export LOCRES, CSV overlay |
| 21–40    | Compare tab, filtros, export comparação |
| 41–60    | Editor CSV: tabela, edição inline, hotkeys |
| 61–80    | Editor: card comparação, sync scroll, radios direcção |
| 81–100   | Temas: sistema completo, 14 temas, aplicação dinâmica |
| 101–110  | Settings window: lang, tema, discord RPC, geometry |
| 111–120  | Merge LOCRES tab, crash log rotativo (MAX 5) |
| 121–128  | Ícones nos lang files, checkbox cores, sync toggle blue |
| 129–131  | add_tip() tooltip temático, posicionamento checkbox card 2 |

---

## 17. DISCORD RICH PRESENCE

```python
class RichPresence:
    def enable() / disable() / close()
    # Usa pypresence
    # Estado guardado em settings.ini (discord_rpc = true/false)
    # Toggle na janela de Settings
```

---

*Este ficheiro deve ser dado a qualquer IA no início de uma sessão de desenvolvimento para contexto completo do projecto.*

---

## 18. BUILD — COMPILAR PARA EXE

### Estrutura de pastas do projecto (raiz)
```
D:\Projectos\LocresTools\
├── build.spec                  ← PyInstaller spec (onefile)
├── Source\
│   └── Data\
│       ├── locres_csv_importer.py
│       ├── banner.png
│       └── LocresToolsIcon.ico
├── Lang\
│   ├── lang_pt.ini
│   └── lang_en.ini
└── Themes\
    ├── Gruvbox_Dark.ini
    └── ... (outros temas)
```

### Compilar
```bash
# Na pasta raiz do projecto:
pyinstaller build.spec

# Alternativa (se existir build.bat):
build.bat
```

### build.spec — resumo
```python
# Entry point
['Data\locres_csv_importer.py']

# Hidden imports (não detectados automaticamente)
hiddenimports=['pylocres', 'pypresence', 'PIL', 'PIL.Image', 'PIL.ImageTk']

# Ficheiros incluídos no exe (datas)
datas=[
    ('Data\\banner.png',          'Data'),
    ('Data\\LocresToolsIcon.ico', 'Data'),
    ('Lang',                       'Lang'),
    ('Themes',                     'Themes'),
]

# Saída
name='LocresTools'
icon='Data\\LocresToolsIcon.ico'
console=False   # sem janela de terminal
upx=True        # compressão UPX
```

### Caminhos BASE — frozen vs script
```python
if getattr(sys, "frozen", False):
    BASE   = os.path.dirname(sys.executable)  # pasta do .exe
    ASSETS = sys._MEIPASS                      # ficheiros embutidos
else:
    BASE   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ASSETS = BASE
```
- Em **desenvolvimento** (`.py`): `BASE` = dois níveis acima do script → `D:\Projectos\LocresTools\`
- Em **exe**: `BASE` = pasta do `.exe`; `ASSETS` = pasta temporária do PyInstaller

### Dependências Python
```
pip install pyinstaller pylocres pypresence Pillow
```

### Notas importantes
- O `.ico` é procurado em `ASSETS/Data/` e `BASE/Data/` (fallback após update)
- `Lang/` e `Themes/` **devem** estar em `datas` no spec — sem eles o exe não carrega idioma nem temas
- Após compilar, o exe vai para `dist/LocresTools.exe`
- Versão actual no spec: actualizar manualmente quando mudar versão

---

## 🤖 REGRAS GLOBAIS PARA TODAS AS IAs

> Qualquer IA que receba este ficheiro **deve seguir estas regras sem excepção**.

---

### 📝 Changelog.txt
- **Actualizar periodicamente** durante a sessão, à medida que as tarefas são concluídas
- **Sempre adicionar ao FIM do ficheiro** — nunca inserir no meio
- Cada entrada numerada, com título e descrição clara do que foi feito e porquê
- Respeitar a formatação existente: número, título, linha separadora, bullets com `•`
- Adicionar sempre o cabeçalho de versão/data quando for uma sessão nova (ver formato existente)
- **NÃO** actualizar o Changelog.md sem autorização explícita do utilizador

### 📋 Changelog.md
- **SÓ actualizar quando o utilizador pedir explicitamente**
- **Sempre adicionar ao FIM do ficheiro** — nunca inserir no meio
- Respeitar rigorosamente a formatação existente (`## número · Título`, bullets com `-`)
- Qualquer alteração de formatação do .md é decidida **em conjunto com o utilizador (Bruno)**
- Nunca reorganizar, reformatar ou alterar estrutura sem autorização

### ✅ ToDo.txt
- **Só adicionar entradas quando:**
  1. O utilizador der explicitamente uma ideia ou funcionalidade nova
  2. A IA identificar algo relevante — nesse caso **avisar o utilizador primeiro** e aguardar confirmação antes de escrever
- Nunca marcar itens como concluídos sem confirmação do utilizador
- Respeitar o formato existente (secções, indentação, notas de implementação)

### ⚡ Secção "Trabalho em Progresso" (este ficheiro)
- **Actualizar no final de cada sessão** (ou quando houver mudança de contexto importante)
- Manter sempre: 1 próximo passo pendente + últimas 5 tarefas concluídas
- O próximo passo deve ser **específico e accionável** — outra IA deve conseguir continuar sem perguntar nada
- As tarefas devem incluir: o que foi feito, como foi feito, e porquê (contexto de decisão)
- Actualizar também a lista de ficheiros alterados na sessão

### 🔘 Style 2 — sistema em evolução
O Style 2 (`icons_only`) é um sistema **em desenvolvimento contínuo**. O utilizador vai adicionando itens e regras ao longo do tempo. Regras para IAs:
- Nunca assumir que o Style 2 está "completo" — pode sempre ter novos widgets ou comportamentos a registar
- Quando o utilizador disser "adiciona X ao Style 2", registar o widget com `_reg`, `_reg_lbl`, `_reg_cb` ou `_reg_radio` conforme o tipo
- Manter sempre os tooltips associados (`add_tip` é chamado automaticamente por todos os métodos `_reg*`)
- Tooltips só aparecem quando `_ICONS_ONLY = True` (flag global actualizada por `_apply_icon_mode`)
- Se houver dúvida sobre que método usar:
  - `tk.Button` (mkbtn_c) → `_reg(widget, text)`
  - `tk.Label` dentro de Frame → `_reg_lbl(label, text)`
  - Frame+Label (mkradio_c) → `_reg_radio(frame, text)`
  - `tk.Checkbutton` indicatoron=0 → `_reg_cb(widget, text)`
  - Widget disabled ou Frame pai → usar `triggers=[frame_pai]` no `add_tip`
  - Binds de hover existentes → usar sempre `add=True` para não sobrescrever

### 🔒 Regras gerais de ficheiros
- **NUNCA sobrescrever** `lang_pt.ini` ou `lang_en.ini` — só ADICIONAR keys novas
- **EXCEPÇÃO permitida**: actualizar a key `version` quando muda de versão — mas **avisar o utilizador** antes de o fazer
- O `.py` principal é `locres_csv_importer.py` — versão actual: **v2.0**
- Nova versão do programa **só quando o utilizador ordenar**
- Encoding de todos os ficheiros: **UTF-8** (lang files: UTF-8-sig + CRLF)

---

## ⚡ TRABALHO EM PROGRESSO
> Esta secção é actualizada a cada sessão. Serve para que uma IA possa continuar exactamente de onde ficou, sem contexto adicional.

### 🔲 PRÓXIMO PASSO (pendente)
Nenhum passo pendente. Aguardar instruções do utilizador.

**v2.0 iniciada em 2026-05-24**

**Nota importante sobre `_icon_widgets`:**
- `_rebuild()` limpa `self._icon_widgets = []` no início — obrigatório
- `orig_font` é hardcoded nos `_reg*` methods — nunca usar `cget("font")` do tkinter
- Botões em frames `grid` → nunca usar `pack`/`pack_forget` neles em `_apply_icon_mode`

---

### 📋 ÚLTIMAS 5 TAREFAS CONCLUÍDAS

**1. Botão de saída na sidebar** *(2026-05-23 · v1.8.5)*
- ⏏ "Segoe UI Symbol" size 20, cor C["red"], fundo da sidebar em Style 2 apenas
- Segue Modo Botão Transparente; hover clareia texto, sem fundo
- Sem `_reg_lbl` — ícone fixo; tooltip via `T("app.exit_tip")` na secção [app]

**2. Sidebar — botões de aba com cores e transparente** *(2026-05-23 · v1.8.5)*
- `self._sb_colors = [accent, red, blue, green]` — cor específica por aba
- Transparente ON: hover clareia texto; seleccionado mantém `_tint(color)` sempre
- `_update_sb_active` e `_apply_transparent_mode` verificam `_transp`

**3. Modo Botão Transparente — sistema completo** *(2026-05-23 · v1.8.5)*
- `_reg_transp`, `_reg_transp_btn`, `_reg_transp_radio` — três métodos de registo
- `_apply_transparent_mode(enabled)` — só actua se `_ICONS_ONLY=True`
- `_lighten(color, factor=0.6)` — hover subtil: texto mais claro, fundo mantém-se
- `no_btn_bg` em `load_settings()` e Settings.ini

**4. Toolbar Editor — reorganização** *(2026-05-23 · v1.8.5)*
- Export Mod e Export Sel removidos da barra `bb`; barra `bb` simplificada (só linha accent)
- Reordenar por Referência movido para toolbar 1 com divider próprio
- Reordenar saiu dos botoesEspecificos → agora em `_reg` + `_reg_transp_btn`

**5. Style 2 — arranque e subopções** *(2026-05-23 · v1.8.5)*
- `_rebuild()` chama `after(10, _apply_icon_mode)` — aplica tudo no arranque
- Checkbutton "Inserir nas posições": `padx=(0,90)` Style 2, `(0,190)` Style 1
- Subopções do Style 2 só actuam se `_ICONS_ONLY=True`

---

### 🗂 FICHEIROS ALTERADOS NESTA SESSÃO
- `locres_csv_importer.py` — versão **v2.0**
- `lang_pt.ini` / `lang_en.ini` — exit_tip em [app], cores sidebar, Style 2 settings
- `Changelog.txt` — entradas até 180, cabeçalho v2.0
- `ToDo.txt` — itens #7 (sidebar), #8 (outline buttons) adicionados

---

## 🔴 BOTÕES ESPECÍFICOS (`botoesEspecificos`)

> Grupo especial de botões que **nunca são afectados** pelas settings do Style 2.  
> Ao referires "botoesEspecificos", qualquer IA sabe exactamente de quais se trata.

| Aba | Botão | Lang key |
|-----|-------|----------|
| Editor | Exportar Seleccionados | `editor.export_sel_btn` |
| Editor | Exportar Modificadas | `editor.export_mod_btn` |
| Sidebar | 📥 Importar | `tabs.import` |
| Sidebar | 🔍 Comparar | `tabs.compare` |
| Sidebar | 📝 Editor CSV | `tabs.editor` |
| Sidebar | 📦 Merge LOCRES | `tabs.merge` |

### Regras
- Registados com `_reg_fixed(widget, text)` em vez de `_reg(widget, text)`
- Botões da sidebar usam `font_size=16` fixo (independente do tamanho global)
- `_reg_fixed` adiciona tooltip (`add_tip`) mas **não adiciona a `_icon_widgets`**
- Resultado: nunca são afectados por `_apply_icon_mode()` — mantêm sempre o texto completo
- Qualquer nova setting adicionada ao Style 2 **não se aplica** a este grupo

---

## 🗺 MAPA VISUAL DAS ABAS

### Layout geral
```
┌─────────────────────────────────────────────────────────────┐
│ header: [Logo] LocresTools v1.8  [ℹ Info] [🛠 Definições]  │
├─────────────────────────────────────────────────────────────┤
│ MODO NORMAL: [📥 Importar] [🔍 Comparar] [📝 Editor] [📦]  │ ← tabs ttk no topo
│ MODO BOTÃO:  sidebar esquerda com ícones (NoTabs.TNotebook) │
├──────┬──────────────────────────────────────────────────────┤
│ 📥   │  Aba activa (conteúdo)                               │
│ 🔍   │                                                      │
│ 📝   │                                                      │
│ 📦   │                                                      │
└──────┴──────────────────────────────────────────────────────┘
```

### Aba Importar
```
[loc_hdr]: 📦 LOCRES  |  Entradas: X  Novas: X
[file_card A]: barra accent | 📦 Localization File  | entry | Abrir
[file_card B]: barra blue   | 📄 CSV de Tradução    | entry | Abrir
[file_card C]: barra green  | 💾 Destino            | entry | Abrir
[itool]: [▶ Gerar LOCRES] [📤 Exportar CSV]        ← botoesEspecificos
[PanedWindow vertical]:
  └─ IL.Treeview (LOCRES table: #, Key, Source, Target)
  └─ log frame
```

### Aba Comparar
```
[cards A+B]: entry + Abrir para cada ficheiro
[btn_bar]: [💾 Exportar] [▶ Comparar]              ← botoesEspecificos
[filter_bar]: Mostrar: [≡ Todas] [A→] [←B] [≠]
[REF.Treeview]: comparação lado a lado
```

### Aba Editor
```
[top cards]:
  Card 1 (accent): 📂 CSV carregado | entry | Abrir
  Card 2 (blue):   🔍 CSV comparação | entry | Importar | ✕
  Card 3 (green):  📋 CSV referência | entry | Abrir | ✕
[PanedWindow horizontal]:
  Painel esquerdo:
    [ed_tools]:
      tbr (toolbar 1): [💾] [↩] [✖] | [💛] [🟢] | (MODO BOTÃO: [🔍] [≡✏○])
      sb  (toolbar 2): (MODO NORMAL: [🔍] [≡] [✏] [○]) | status
    [ep]: [↕ Reordenar] [📤 Mod] [📤 Sel]           ← botoesEspecificos
    [hotkeys colapsáveis]
    [ED.Treeview]: key | source | target
  Painel direito (ref):
    [sb_inn]: [🔍] [🔗] [Editor →] [← Ref]
    [REF.Treeview]
```

### Aba Merge
```
[card A (accent)]: entry + 📦 Abrir
[card B (blue)]:   entry + 📦 Abrir
[btn_row]: [▶ Analisar] [💾 Guardar LOCRES]         ← botoesEspecificos
[log]
```

---

## 📖 GLOSSÁRIO DE VARIÁVEIS-CHAVE

| Variável | Tipo | Descrição |
|----------|------|-----------|
| `C` | dict | Cores do tema activo (50 keys: bg, fg, accent, blue...) |
| `_ICONS_ONLY` | bool global | True = Style 2 activo |
| `_TR` | dict | Traduções carregadas do lang file (`secção.key → texto`) |
| `self._s` | dict | Settings actuais (lang, theme, geometry, icons_only...) |
| `self._icon_widgets` | list | Tuplos `(widget, full_text, icon, orig_padx, is_btn, orig_font)` |
| `self._sb_btns` | list | Tuplos `(fr, lbl)` dos botões da sidebar |
| `self._ed_fmode` | StringVar | Filtro do Editor: "all" / "modified" / "empty" |
| `self._ref_sync` | BooleanVar | Sincronização scroll Editor ↔ Ref |
| `self._sync_master` | StringVar | Direcção sync: "editor" / "ref" |
| `self._ed_insert_at_ref` | BooleanVar | Inserir nas posições do CSV ref |
| `self._i_new_iids` | set | iids de linhas novas inseridas no overlay do LOCRES |
| `self._ref_rows` | list | Linhas do CSV de referência carregado |
| `self._cmp_data` | list | Resultado da comparação actual |
| `self.nb` | ttk.Notebook | Notebook principal (todas as abas) |
| `self._ed_tbr` | tk.Frame | Toolbar 1 do Editor (referência para toggle) |
| `self._ed_sb` | tk.Frame | Toolbar 2 do Editor (referência para toggle) |
| `self._nb_container` | tk.Frame | Container do Notebook + sidebar |
| `self._side_bar` | tk.Frame | Sidebar de ícones (Style 2) |

---

## ⚡ FLUXO DE EVENTOS PRINCIPAIS

### Arranque
```
load_settings() → load_lang() → load_theme() → RichPresence()
→ App.__init__() → _icon_widgets=[] → _ICONS_ONLY=... → _rebuild()
  → _apply_ttk_style() → _build_header() → _build_sidebar()
  → Notebook + 4 abas → _build_import/compare/editor/merge()
  → after(10, _update_tab_layout(_ICONS_ONLY))
→ mainloop()
```

### Guardar Definições
```
_save() → _apply_icon_mode(icons_only) → _ICONS_ONLY=...
→ percorre _icon_widgets → muda text/font
→ _update_tab_layout() → sidebar show/hide + NoTabs style
→ _ed_setup_toolbar_extras() → reconstrói search+filtros na toolbar certa
→ save_settings() → load_lang() → load_theme()
→ _rebuild() → _icon_widgets=[] → reconstrói tudo
→ after(10, _update_tab_layout(_ICONS_ONLY))
```

### Carregar CSV (Editor)
```
_ed_open() → diálogo ficheiro → _ed_pop_all()
→ preenche ED.Treeview → marca linhas modified/empty/cmp_new
→ if not _ICONS_ONLY: _hdr_var.set("LocresTools — /caminho")
```

### Mudar de aba (Style 2)
```
click na sidebar → nb.select(idx)
→ <<NotebookTabChanged>> → _on_tab_change() + _update_sb_active()
→ _update_sb_active() → destaca botão activo + _hdr_var.set("... — AbaActiva")
```

---

## ⚠ ARMADILHAS CONHECIDAS

| # | Armadilha | Causa | Solução |
|---|-----------|-------|---------|
| 1 | `_icon_widgets` acumula widgets destruídos | `_rebuild()` não limpava a lista | `self._icon_widgets = []` no início de `_rebuild()` |
| 2 | `cget("font")` devolve identificador inválido | tkinter usa identificadores internos | Hardcode `("Segoe UI", 10)` nos `_reg*` methods |
| 3 | `pack` em frame com `grid` → TclError | Mistura de geometry managers | Sempre verificar qual manager usa o frame pai |
| 4 | `add_tip` sobrescreve bindings de hover | `bind()` sem `add=True` substitui | Usar sempre `add=True` em todos os `bind()` |
| 5 | `<Enter>`/`<Leave>` não disparam em widget disabled | tkinter não envia eventos a widgets disabled | Usar `trigger=frame_pai` no `add_tip` |
| 6 | Theme ConfigParser — `#` como inline comment | `#` não é suportado como inline comment | Sempre `inline_comment_prefixes=(";",)` |
| 7 | `_ed_setup_toolbar_extras` antes de `_ed_sb` | Ordem de inicialização | Chamar sempre após `self._ed_sb = sb` |
| 8 | Lang files com variation selector U+FE0F | Emoji `🛠️` com selector descentra | Remover U+FE0F dos emoji nos lang files |

---

## 📑 ÍNDICE DE FUNÇÕES PRINCIPAIS

### Globais
| Função | Linha | Descrição |
|--------|-------|-----------|
| `load_themes()` | 40 | Carrega lista de temas disponíveis |
| `load_theme(tid)` | 59 | Aplica tema — preenche `C[]` |
| `load_lang(code)` | 94 | Carrega lang_pt.ini ou lang_en.ini → `_TR` |
| `T(key, **kw)` | 106 | Tradução: `T("editor.save_btn")` |
| `load_settings()` | 112 | Lê Settings.ini → dict |
| `save_settings(d)` | 125 | Escreve dict → Settings.ini |
| `mkbtn_c(...)` | 207 | Cria tk.Button colorido com hover |
| `mkradio_c(...)` | 218 | Cria Frame+Label estilo radio |
| `add_tip(...)` | 265 | Tooltip temático com triggers múltiplos |
| `import_csv_into_locres(...)` | 310 | Importa CSV → .locres |
| `locres_to_csv(...)` | 361 | Exporta .locres → CSV |
| `compare_csvs(pa, pb, mode)` | 401 | Compara dois CSVs |

### App — Ciclo de vida
| Método | Linha | Descrição |
|--------|-------|-----------|
| `__init__` | 425 | Inicialização da app |
| `_rebuild()` | 479 | Reconstrói toda a UI (tema/idioma) |
| `_apply_ttk_style()` | 590 | Aplica estilos ttk + NoTabs.TNotebook |
| `_on_tab_change()` | 663 | Handler de mudança de aba |
| `_open_settings()` | 925 | Abre janela de Definições |

### App — Style 2
| Método | Linha | Descrição |
|--------|-------|-----------|
| `_reg(widget, text)` | 764 | Regista Button em `_icon_widgets` |
| `_reg_lbl(widget, text)` | 777 | Regista Label (interior radio) |
| `_reg_fixed(widget, text)` | 788 | Regista botoesEspecificos (só tooltip) |
| `_reg_radio(frame, text)` | 795 | Regista Label interior de mkradio_c |
| `_reg_cb(widget, text)` | 801 | Regista Checkbutton indicatoron=0 |
| `_apply_icon_mode(bool)` | 903 | Toggle Style 2 — aplica a todos |
| `_update_tab_layout(bool)` | 832 | Alterna sidebar/tabs ttk |
| `_update_sb_active()` | 818 | Sincroniza botão activo na sidebar |
| `_ed_setup_toolbar_extras(bool)` | 855 | Reconstrói search+filtros na toolbar certa |

### App — Editor
| Método | Linha | Descrição |
|--------|-------|-----------|
| `_build_editor(parent)` | 2085 | Constrói aba Editor |
| `_ed_open()` | 2818 | Abre CSV no Editor |
| `_ed_pop_all()` | 2840 | Preenche ED.Treeview |
| `_ed_save() / _ed_save_as()` | 2876 | Guarda CSV |
| `_ed_filter()` | 3028 | Filtra linhas (all/modified/empty) |
| `_ed_reset_row()` | 3171 | Repõe linha para original |
| `_ed_reset_all()` | 3183 | Repõe todas as modificações |
| `_ref_build_pane()` | 2421 | Constrói painel de referência |
| `_ref_load(path)` | 2388 | Carrega CSV de referência |
| `_sync_select(...)` | 2628 | Sincroniza selecção Editor ↔ Ref |

---

## 🚦 ESTADO DAS FEATURES

| Feature | Estado | Notas |
|---------|--------|-------|
| Import LOCRES / Export CSV | ✅ Completo | |
| Compare CSVs | ✅ Completo | |
| Editor CSV (edição inline) | ✅ Completo | |
| Merge LOCRES | ✅ Completo | |
| Sistema de temas (14 temas) | ✅ Completo | |
| Sistema de lang (PT/EN) | ✅ Completo | |
| Discord Rich Presence | ✅ Completo | |
| Sistema de logs diário por tipo | ✅ Completo | `_log()` + limite 50 por pasta |
| Style 2 (icons_only) | ✅ Completo | Em evolução — novas rules podem ser adicionadas |
| Sidebar de navegação | ✅ Completo | Parte do Style 2 |
| Tooltips (add_tip) | ✅ Completo | Só activos em Style 2 |
| botoesEspecificos | ✅ Completo | Imunes ao Style 2 |
| Campo numérico de linha (#5) | 📋 ToDo | |
| Procurar e Substituir (#6) | 📋 ToDo | |
| Sidebar nav (#7) | ✅ Completo | |
| Outline buttons (#8) | 📋 ToDo | Bloqueado: tk.Button não transparente; cor no tema |
| Ícones Unicode maiores (#3A) | 📋 ToDo | Variante A — só font size |
| Ícones PNG por tema (#2/#3B) | 📋 ToDo | Requer Pillow |

---

## 🔘 MODO BOTÃO — GUIA COMPLETO PARA IAs

> Lê esta secção **antes de qualquer tarefa relacionada com o Style 2**.
> O sistema tem regras precisas — seguir à letra evita bugs.

---

### O que é o Style 2

O Style 2 (`icons_only`) é um modo visual alternativo onde:
- Todos os botões, radiobuttons e checkboxes mostram **só o ícone** (sem texto)
- Os ícones ficam com **font size 16** (vs 10 em Style 1)
- A **sidebar** de navegação aparece à esquerda (tabs ttk ficam ocultas)
- Os **tooltips** ficam activos ao fazer hover (mostram o texto completo)
- O **header** mostra o nome da aba activa em vez do caminho do ficheiro

---

### Flag global `_ICONS_ONLY`

```python
_ICONS_ONLY = False  # definida no topo do ficheiro, fora da classe

# Actualizada em dois momentos:
# 1. No __init__ da App (arranque)
_ICONS_ONLY = self._s.get("icons_only", "false") == "true"

# 2. Em _apply_icon_mode()
global _ICONS_ONLY
_ICONS_ONLY = icons_only
```

**Regra**: verificar `_ICONS_ONLY` onde se precisar de saber o modo actual.

---

### Lista `self._icon_widgets`

Lista de tuplos com todos os widgets afectados pelo Style 2:

```python
# Formato de cada tuplo:
(widget, full_text, icon, orig_padx, is_btn, orig_font)
# widget    — referência ao widget tkinter
# full_text — texto completo (ex: "💾 Guardar Como…")
# icon      — ícone extraído (ex: "💾")
# orig_padx — padding original do botão
# is_btn    — True=tk.Button, False=tk.Label/Checkbutton
# orig_font — font original ex: ("Segoe UI", 10)
```

**REGRAS CRÍTICAS:**
- `_icon_widgets = []` é limpa no início de cada `_rebuild()` — obrigatório
- Nunca guardar referências externas à lista entre rebuilds
- Widgets destruídos continuam na lista até ao próximo `_rebuild()`
- Tuplo: `(widget, full_text, icon, orig_padx, is_btn, orig_font, icon_size)` — `icon_size` default=16

---

### Métodos de registo — qual usar

| Tipo de widget | Método | `add_tip` automático? |
|----------------|--------|-----------------------|
| `tk.Button` (mkbtn_c) | `self._reg(widget, text, icon_size=16)` | ✅ Sim |
| `tk.Label` interior de mkradio_c | `self._reg_lbl(label, text)` | ✅ Sim |
| Frame+Label de mkradio_c | `self._reg_radio(frame, text)` | ✅ Sim (via `_reg_lbl`) |
| `tk.Checkbutton` indicatoron=0 | `self._reg_cb(widget, text)` | ❌ **Não** — adicionar manualmente |
| botoesEspecificos | `self._reg_fixed(widget, text)` | ✅ Sim (mas nunca muda de modo) |
| `tk.Button` — Modo Transparente | `self._reg_transp_btn(widget, color)` | — |
| Frame+Label — Modo Transparente | `self._reg_transp(widgets, orig_bg)` | — |
| mkradio_c — Modo Transparente | `self._reg_transp_radio(fr, color, var, val)` | — |

**Para `_reg_cb`** — sempre adicionar o tooltip manualmente logo a seguir:
```python
self._reg_cb(self._ref_pos_cb, T("editor.insert_at_ref"))
add_tip(self._ref_pos_cb, T("editor.insert_at_ref"), triggers=[_hdr2])
# triggers=[_hdr2] porque o cb pode estar disabled — o frame pai captura os eventos
```

---

### Como adicionar um novo widget ao Style 2

**Passo 1** — identificar o tipo:
- É um `mkbtn_c`? → `_reg`
- É um `mkradio_c`? → `_reg_radio`
- É um Label interno de mkradio_c? → `_reg_lbl`
- É um `tk.Checkbutton` com `indicatoron=0`? → `_reg_cb` + `add_tip` manual
- É um botoesEspecificos? → `_reg_fixed` (não entra no modo)

**Passo 2** — registar logo após a criação e pack/grid:
```python
_b = mkbtn_c(parent, T("secção.key"), cmd, C["accent"])
_b.pack(side="left")
self._reg(_b, T("secção.key"))  # ← sempre depois do pack/grid
```

**Passo 3** — verificar se o widget está num frame com `grid` ou `pack`:
- Se `grid` → nunca usar `pack`/`pack_forget` nesse widget no `_apply_icon_mode`
- Se `pack` → pode usar `pack_forget` + `pack` se necessário

**Passo 4** — se o widget é criado dinamicamente (não no arranque):
```python
# Verificar se já está em Style 2 e aplicar imediatamente
if self._s.get("icons_only", "false") == "true":
    widget.config(text=icon, font=("Segoe UI", 16))
```
O `_reg`/`_reg_lbl`/`_reg_cb` já fazem isto automaticamente.

---

### Como adicionar uma nova acção/comportamento ao Style 2

Para que algo aconteça ao activar/desactivar o Style 2, há dois pontos de entrada:

**1. Em `_apply_icon_mode(icons_only)`** — para comportamento imediato:
```python
def _apply_icon_mode(self, icons_only):
    global _ICONS_ONLY
    _ICONS_ONLY = icons_only
    ...
    # Adicionar aqui comportamento novo
    if icons_only:
        # fazer X ao activar
    else:
        # fazer Y ao desactivar
    ...
    self._update_tab_layout(icons_only)
    if hasattr(self, "_ed_tbr"): self._ed_setup_toolbar_extras(icons_only)
```

**2. Em `_rebuild()` via `after(10, _update_tab_layout)`** — para comportamento pós-rebuild:
O `_update_tab_layout` é sempre chamado 10ms após cada rebuild. Se o comportamento novo depende de widgets recriados, é aqui que deve ser aplicado.

---

### botoesEspecificos — NUNCA tocar

Os widgets registados com `_reg_fixed` **nunca** são afectados pelo Style 2, presente ou futuro. Ver secção 🔴 BOTÕES ESPECÍFICOS para a lista completa.

---

### Tooltips — regras

- `add_tip` é chamado automaticamente em `_reg`, `_reg_lbl`, `_reg_radio`
- `_reg_cb` **não** chama `add_tip` — adicionar manualmente com `triggers`
- Tooltips **só aparecem** quando `_ICONS_ONLY = True`
- Usar `add=True` em **todos** os `bind()` para não sobrescrever handlers existentes
- Widget disabled → usar `triggers=[frame_pai]` no `add_tip`
- Frame+Label → usar `triggers=[fr, lbl]` para cobrir ambos

---

### Checklist ao adicionar elemento ao Style 2

```
[ ] Identificar tipo do widget → escolher _reg* correcto
[ ] Chamar _reg* logo após pack/grid
[ ] Se _reg_cb → adicionar add_tip manualmente com triggers
[ ] Verificar geometry manager do frame pai (grid vs pack)
[ ] Se widget criado dinamicamente → verificar se _reg* aplica modo imediatamente
[ ] Se comportamento novo → adicionar em _apply_icon_mode()
[ ] NÃO tocar em botoesEspecificos
[ ] Testar activar E desactivar o Style 2
[ ] Testar arranque com Style 2 já activo (settings.ini)
```
---

## 🟡 MOVER BOTÕES (`moverbotoes`)

> Grupo de botões movidos para posição especial na UI + todas as definições de layout, tamanho e distâncias.
> Ao referires "moverbotoes", qualquer IA sabe exactamente de quais se trata e como estão configurados.

| Aba | Botão | Lang key | icon_size (Style 2) |
|-----|-------|----------|---------------------|
| Importar | ⌬ Gerar LOCRES | `import.run_btn` | 48 |
| Importar | 💾 Exportar CSV | `import.export_csv_btn` | 32 |
| Comparar | ▶ Comparar | `compare.run_btn` | 32 |
| Comparar | 💾 Exportar | `compare.export_btn` | 32 |
| Merge | ▶ Analisar | `merge.run_btn` | 32 |
| Merge | 💾 Guardar LOCRES | `merge.save_btn` | 32 | C["blue"] (igual ao frame section_b) |

### Layout do frame (itool)
- **Posição**: `column=1, row=0, rowspan=3, sticky="nsew", padx=(6,0)` — ao lado dos 3 cards, permanente em ambos os estilos
- **Frame wrap**: `columnconfigure(1, minsize=140)`
- **PanedWindow** (tabela): `row=3, columnspan=2` — ocupa a largura total

### Posicionamento dos botões dentro do itool
```
itool
└── tk.Frame(itool, bg=accent, height=2)  ← linha decorativa accent
└── itool_inn (fill="both", expand=True, padx=6, pady=20)
    └── _b1 Gerar LOCRES  pack(fill="x", pady=(0,20), ipady=14)
    └── spacer tk.Frame   pack(fill="both", expand=True)
    └── _b2 Exportar CSV  pack(fill="x", pady=(20,0), ipady=14)
```

### Registo
- `_reg(_b1, T("import.run_btn"), icon_size=48)` + `_reg_transp_btn(_b1, C["accent"])`
- `_reg(_b2, T("import.export_csv_btn"), icon_size=32)` + `_reg_transp_btn(_b2, C["cyan"])`
- **NÃO** são botoesEspecificos — afectados pelo Style 2 e Modo Transparente

### Regras
- Tudo o que diz respeito a este frame e botões (posição, tamanho, distâncias, ícones) pertence aos moverbotoes
- Só alterar se o utilizador disser explicitamente "altera X nos moverbotoes"
- Qualquer nova setting do Style 2 aplica-se normalmente a este grupo

---

## 🪵 SISTEMA DE LOGS

### Estado actual (v2.0)
Função central: `_log(tipo, titulo, corpo="")` — appenda ao ficheiro do dia.

```python
_log("erro",  "CRASH | KeyError: ...", traceback)
_log("erro",  "CSV_ERROR | file.csv | 3 erros", detalhes)
_log("aviso", "LOCRES corrompido | file.locres", msg)
_log("info",  "SAVE OK | file.csv | 1234 linhas")
```

### Estrutura de pastas
```
Data/Logs/
├── Error/   erro_YYYY-MM-DD.log    ← crashes + erros CSV/LOCRES  (máx. 50)
├── Warning/ aviso_YYYY-MM-DD.log   ← avisos não críticos         (máx. 50)
└── Info/    info_YYYY-MM-DD.log    ← load/save OK, eventos gerais (máx. 50)
```

### Formato do log diário (bilingue)
```
============================================================
LocresTools v2.0 — Error Log / Log de Erro
Date / Data: 2026-05-24
============================================================

[14:32:01] [EN] CRASH | KeyError: 'key'
  Traceback (most recent call last):
    File "...", line 123

[14:32:01] [PT] CRASH | KeyError: 'key'
  Traceback (most recent call last):
    File "...", line 123
────────────────────────────────────────

[14:35:22] [EN] CSV_ERROR | editor.csv | 3 error(s)
  File: D:\...\editor.csv
  Line    18: Key with spaces — separator possibly wrong

[14:35:22] [PT] CSV_ERROR | editor.csv | 3 erro(s)
  Ficheiro: D:\...\editor.csv
  Linha   18: Key com espaços — separador possivelmente errado
────────────────────────────────────────
```

### API da função _log
```python
_log(tipo, titulo_en, corpo_en="", titulo_pt="", corpo_pt="")
# tipo: "erro" | "aviso" | "info"
# Se titulo_pt omitido, usa titulo_en; se corpo_pt omitido, usa corpo_en
```

### Pendente (ToDo #11–#12)
| # | Tarefa | Estado |
|---|--------|--------|
| #9  | MAX_LOGS=20 + ficheiros individuais | [x] → substituído por sistema diário |
| #10 | Validação de CSV | [x] |
| #11 | Validação de LOCRES com try/except robusto + messagebox | [ ] |
| #12 | Log de sessão / operações via `_log("info", ...)` | [ ] |

- `csv_error_*.log` — log de erros de CSV gerado ao tentar guardar com erros (Editor)


**Update checker** — regex aceita `1.8`, `v1.8`, `LocresTools-v1.8` (progressivo)

---

## 🟦 GRUPOMERGE

> Designação para o `mtool` e os seus dois botões na aba Merge.

| Elemento | Tipo | Cor | Lang key |
|----------|------|-----|----------|
| `mtool` | tk.Frame container | C["bg2"] + linha accent | — |
| ▶ Analisar | mkbtn_c | C["accent"] (igual ao frame section_a) | `merge.run_btn` |
| 💾 Guardar LOCRES | mkbtn_c | C["blue"] (igual ao frame section_b) | `merge.save_btn` |

### Layout
```
mtool (column=1, rowspan=2, sticky="nsew", padx=(6,0))
└── tk.Frame accent height=2
└── mtool_inn (fill="both", expand=True, padx=6, pady=20)
    ├── _bm1 Analisar      pack(fill="x", pady=(0,12), ipady=6)
    ├── spacer              pack(fill="both", expand=True)
    └── _bm2 Guardar LOCRES pack(fill="x", pady=(12,0), ipady=6)
```

### Regras
- Cores seguem os frames dos cards: accent=section_a, blue=section_b
- Registados com `_reg(icon_size=32)` + `_reg_transp_btn`
- Qualquer mudança de cor/layout referir como "grupomerge"

---

## 🟥 GRUPOCOMPARAR

> Designação para o `ctool` e os seus dois botões na aba Comparar.

| Elemento | Tipo | Cor | Lang key |
|----------|------|-----|----------|
| `ctool` | tk.Frame container | C["bg2"] + linha accent | — |
| ▶ Comparar | mkbtn_c | C["red"] (igual ao frame CSV-A) | `compare.run_btn` |
| 💾 Exportar | mkbtn_c | C["blue"] (igual ao frame CSV-B) | `compare.export_btn` |

### Layout
```
ctool (column=1, rowspan=2, sticky="nsew", padx=(6,0))
└── tk.Frame accent height=2
└── ctool_inn (fill="both", expand=True, padx=6, pady=20)
    ├── _bc1 Comparar  pack(fill="x", pady=(0,12), ipady=6)
    ├── spacer          pack(fill="both", expand=True)
    └── _bc2 Exportar  pack(fill="x", pady=(12,0), ipady=6)
```

### Regras
- Cores seguem os frames dos cards: red=CSV-A, blue=CSV-B
- Registados com `_reg(icon_size=32)` + `_reg_transp_btn`
- Qualquer mudança de cor/layout referir como "grupocomparar"

---

## 🟨 GRUPOIMPORTAR

> Designação para o `itool` e os seus dois botões na aba Importar.

| Elemento | Tipo | Cor | Lang key |
|----------|------|-----|----------|
| `itool` | tk.Frame container | C["bg2"] + linha accent | — |
| ⌬ Gerar LOCRES | mkbtn_c | C["accent"] (igual ao card 1 — LOCRES) | `import.run_btn` |
| 💾 Exportar CSV | mkbtn_c | C["blue"] (igual ao card 2 — CSV Tradução) | `import.export_csv_btn` |

### Layout
```
itool (column=1, row=0, rowspan=3, sticky="nsew", padx=(6,0))
└── tk.Frame accent height=2
└── itool_inn (fill="both", expand=True, padx=6, pady=20)
    ├── _b1 Gerar LOCRES  pack(fill="x", pady=(0,12), ipady=6) icon_size=48
    ├── spacer             pack(fill="both", expand=True)
    └── _b2 Exportar CSV  pack(fill="x", pady=(12,0), ipady=6) icon_size=32
```

### Cards de referência
| Card | Cor | Conteúdo |
|------|-----|----------|
| Card 1 | C["accent"] | LOCRES de origem |
| Card 2 | C["blue"]   | CSV de tradução |
| Card 3 | C["green"]  | LOCRES de destino |

### Regras
- Cores seguem os cards: accent=card1 (LOCRES), blue=card2 (CSV)
- _b1 usa `icon_size=48` (maior); _b2 usa `icon_size=32`
- Permanente em ambos os estilos (Style 1 e Style 2)
- Qualquer mudança de cor/layout referir como "grupoimportar"

---

## ✕ CLONARX

> Padrão de botão ✕ para limpar cards de ficheiro na aba Editor.

**Comportamento definido pelo utilizador:**
> "Limpar a tabela das entradas desse ficheiro e limpar o edit correspondente."

| Card | Função | Variável limpa |
|------|--------|----------------|
| **Editor — Card 1** CSV carregado | `_ed_clear_csv()` | `_ed_path_var`, `_ed_path`, `_ed_rows`, `_ed_original` |
| **Editor — Card 2** CSV comparação | `_ed_clear_cmp()` | `_ed_cmp_path`, `_ed_cmp_added_keys` |
| **Editor — Card 3** CSV referência | `_clear_ref()` | `_ref_path_var` |
| **Merge — Card A** LOCRES base | `_c_clear(vc_a)` | `vc_a`, `mtree` |
| **Merge — Card B** LOCRES novas keys | `_c_clear(vc_b)` | `vc_b`, `mtree` |
| **Comparar — Card A** CSV A | `_c_clear(vc_a)` | `vc_a`, `ctree` |
| **Comparar — Card B** CSV B | `_c_clear(vc_b)` | `vc_b`, `ctree` |

### Regras de implementação
- Sem confirmação — acção imediata
- Sempre registado com `_reg_transp_btn(self._btn_x_*, C["red"])`
- Nunca registado com `_reg()` (botoesEspecificos — tooltip only)
- Repopular tabela após limpar via `_ed_pop_all()`
- Desactivar Find/Replace após limpar card 1 via `_ed_set_find_replace_enabled(False)`
- Grid: `sticky="ns"` na mesma linha do Entry e botão de abrir

- `_slog(operation, path, result, detail)` — regista operações no log de sessão

## 🎨 CORES DAS TABELAS — chaves `tbl_*` (controladas pelo tema)

10 chaves carregadas em `load_theme` (com fallback automático se o tema não as definir):

| Chave             | Uso                              | Fallback              |
|-------------------|-----------------------------------|-----------------------|
| `tbl_bg`          | Fundo das células                 | `bg2`                 |
| `tbl_fg`          | Texto das linhas                  | `fg`                  |
| `tbl_hdr_bg`      | Fundo dos cabeçalhos               | `bg3`                 |
| `tbl_hdr_fg`      | Texto dos cabeçalhos               | `accent`              |
| `tbl_alt_row`     | Linhas alternadas (zebra)          | `bg2`                 |
| `tbl_sel_bg/fg`   | Selecção Editor/Importar           | verde / `#1a3a1a`     |
| `tbl_ref_sel_bg/fg` | Selecção Referência               | vermelho / `#2a0a0a`  |
| `tbl_cmp_sel_bg/fg` | Selecção Comparar (CMP.Treeview) | blue / blend 25%·bg2  |

Estilos ttk afectados: `LT.Treeview`, `ED.Treeview`, `IL.Treeview`, `REF.Treeview`,
`CMP.Treeview` (novo, dedicado à aba Comparar).

---

## 🪟 JANELA "OPÇÕES DE LISTA" — `_show_list_options(table_id)`

Acessível por clique direito em qualquer tabela (Editor/Comparar/Importar/
Referência/Merge) — **só aparece se a tabela tiver dados** (`tree.get_children()`
não vazio); caso contrário o menu de contexto nem é mostrado.

### Estrutura
- `tk.Toplevel`, `topmost=True`, `resizable(False, False)`
- `grab_set()` — modal, bloqueia janela principal
- Ícone igual à app via `win.iconbitmap(self._app_icon)`
- Centrada na janela principal; tamanho = `winfo_reqwidth/reqheight()` (ajustado
  ao conteúdo, calculado DEPOIS de criar todos os widgets e botões)
- `ttk.Notebook` com 4 tabs: **Linhas**, **Cabeçalhos**, **Colunas**, **Outros**

### Conteúdo das tabs
| Tab | Opções |
|-----|--------|
| Linhas | família de fonte, tamanho, negrito/itálico/sublinhado, altura das linhas |
| Cabeçalhos | família de fonte, tamanho, negrito/itálico |
| Colunas | largura (px), alinhamento (⇐⇔⇒ via Radiobutton), visível (Checkbutton) — uma linha por coluna da tabela |
| Outros | cursor ao passar o rato (Combobox) |

### Persistência — `Settings.ini`
Secções `[table_editor]`, `[table_compare]`, `[table_import]`, `[table_ref]`,
`[table_merge]`. Chaves: `font_family`, `font_size`, `font_bold`, `font_italic`,
`font_underline`, `row_height`, `hdr_font_family`, `hdr_font_size`,
`hdr_font_bold`, `hdr_font_italic`, `cursor`, `col{i}_width`, `col{i}_align`,
`col{i}_visible`.

### Botões
- **Aplicar** — guarda no ini (`_cfg.write` para `SETTINGS`) E aplica imediatamente
  ao estilo ttk + widget tree (inline, sem reler ficheiro). **Não fecha a janela.**
- **Repor** — remove a secção do ini, chama `_apply_ttk_style()`, repõe todos os
  campos da janela para os defaults. **Não fecha a janela.**
- **Fechar** — `win.destroy()` + `grab_release()`.

### Aplicação no arranque
`_apply_all_list_options()` chamado via `self.after(300, ...)` no fim do
`_rebuild()` (depois de `_apply_ttk_style()` e da construção de todos os widgets).
Lê `SETTINGS` directamente (constante global), itera as 5 secções `table_*` e
aplica fonte/altura/cursor/colunas a cada tree correspondente.

### `_apply_list_options(table_id, opts=None)`
- `opts=None` → lê do `Settings.ini` (usado no arranque)
- `opts={...}` → aplica directo os valores passados (usado pelo botão Aplicar,
  evita reler o ficheiro logo após escrever)
- Mapas internos: `_sm` (table_id → estilo ttk), `_ta` (table_id → atributo
  da tree: `etree`, `ctree`, `_i_locres_tree`, `_ref_tree`, `mtree`)

---

## 🪤 ARMADILHAS DESTA SESSÃO

- **`self._s` é um `dict` simples**, NÃO um `ConfigParser` — não tem
  `.has_section()`/`.get(section,key)`. Para configs de tabelas usar sempre um
  `ConfigParser` próprio lido/escrito em `SETTINGS` (constante global).
- **`save_settings(d)` reescrevia o ini do zero** com só `[app]=d`, apagando
  `[table_*]`. Corrigido: lê o ini existente antes de só sobrescrever `[app]`.
- **`T(key, arg_posicional)` falha silenciosamente** — `T()` só aceita
  `**kwargs`. Argumento posicional → `TypeError` não tratado → toda a janela
  Toplevel falha a construir-se e fica como uma mini-janela branca vazia.
- **Canvas + Scrollbar em Toplevel no Windows**: widgets dentro de
  `canvas.create_window(...)` não recebiam cliques de forma fiável.
  Solução: `ttk.Notebook` com tabs em vez de Canvas/scroll para janelas de
  configuração com muitos widgets.
- **`io.open` vs `open`**: dentro de métodos que já têm `import io` no topo do
  ficheiro, `io` pode não estar no escopo local — usar `open()` simples para
  escrever ficheiros de configuração dentro de funções aninhadas.
- **`font=(fam, sz, "")`** (string vazia de estilo) é rejeitado/ignorado pelo
  tkinter — construir o tuplo condicionalmente: `(fam,sz)` sem estilo,
  `(fam,sz,"bold")`, `(fam,sz,"bold italic")`, etc.
- **`_search_matches` (Localizar do Editor)**: `if/elif` sem `else` deixava
  `hit` indefinida quando nenhuma checkbox estava activa → `UnboundLocalError`
  silenciosa engolida algures → "Localizar" parecia simplesmente não fazer nada.

---

## 🚫 RETIRAR BARRA — procedimento para janelas Toplevel sem barra de título

Aplicado a: **Janela Info**, **Janela Definições**

### Passos obrigatórios

**1. Remover barra de título nativa**
```python
win.overrideredirect(True)
```

**2. Permitir arrastar a janela pelo cabeçalho**
```python
def _start_drag(e):
    win._drag_x = e.x_root - win.winfo_x()
    win._drag_y = e.y_root - win.winfo_y()
def _do_drag(e):
    win.geometry(f"+{e.x_root - win._drag_x}+{e.y_root - win._drag_y}")
_widget_arrastavel.bind("<Button-1>", _start_drag)
_widget_arrastavel.bind("<B1-Motion>", _do_drag)
```
Aplicar a todos os widgets do cabeçalho (frame, label ícone, label título,
banner se existir).

**3. Garantir foco e primeiro plano após abertura**
```python
def _ensure_front():
    win.attributes("-topmost", True)
    win.lift()
    win.focus_force()
win.after(20, _ensure_front)
```
Necessário porque `overrideredirect` pode perder o estado topmost/foco
após successivas aberturas e fechos.

### Notas
- O procedimento pode ter mais passos adicionados futuramente — sempre
  aplicar o procedimento completo (todos os passos) a qualquer janela nova
- Sem `overrideredirect`, as janelas Toplevel mostram a barra de título
  nativa do Windows com ícone, título e botões min/max/close
- Sem o drag, o utilizador fica sem forma de mover a janela
- Sem `_ensure_front`, a janela perde o foco ao ser reaberta
