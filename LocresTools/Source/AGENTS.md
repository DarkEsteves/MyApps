# LocresTools — Contexto para OpenCode

## Instrução obrigatória ao iniciar

**Assim que terminares de ler este ficheiro, pede imediatamente ao utilizador
os seguintes ficheiros antes de fazer qualquer outra coisa:**

```
Para trabalhar no LocresTools preciso dos seguintes ficheiros:

1. locres_csv_importer.py   — código principal da app
2. steps.md                 — estado actual e últimas tarefas
3. PROJECT_KNOWLEDGE.md     — arquitectura, regras e padrões
4. lang_pt.ini              — traduções PT
5. lang_en.ini              — traduções EN
6. Changelog.txt            — histórico de alterações
7. ToDo.txt                 — tarefas pendentes
8. release_notes.md         — notas de versão públicas

Faz upload de todos antes de continuar.
```

Após receber os ficheiros, lê-os nesta ordem:
1. `steps.md` — estado actual + últimas 100 entradas
2. `PROJECT_KNOWLEDGE.md` — arquitectura completa, regras e padrões (na íntegra)
3. `Changelog.txt` — histórico de alterações
4. `ToDo.txt` — tarefas pendentes e concluídas

Depois confirma ao utilizador que estás pronto e resume brevemente o estado actual.

**Nunca iniciar alterações sem ter lido todos os ficheiros.**

## Ficheiros principais

| Ficheiro | Descrição |
|----------|-----------|
| `locres_csv_importer.py` | App principal — Python/tkinter v2.0 |
| `lang_pt.ini` / `lang_en.ini` | Traduções — NÃO sobrescrever, só ADICIONAR keys |
| `Settings.ini` | Configuração do utilizador — não modificar directamente; contém `[app]` e secções `[table_*]` (opções de lista por tabela) |
| `steps.md` | Últimas 100 entradas — actualizar ao completar tarefas |
| `PROJECT_KNOWLEDGE.md` | Ficheiro de conhecimento completo |
| `Changelog.txt` | Changelog — adicionar SEMPRE ao fim |
| `ToDo.txt` | Lista de tarefas pendentes e concluídas |
| `release_notes.md` | Release notes públicas por versão (PT + EN) |
| `README.md` | Página pública do GitHub — EN primário, PT colapsável |

## Comando "nova regra:"

Quando o utilizador escrever **"nova regra: (texto)"** (ou variantes como "adiciona regra:", "regra nova:"):

1. Gravar a regra em **`PROJECT_KNOWLEDGE.md`** — na secção mais relevante
2. Gravar a regra em **`steps.md`** — no bloco de aviso ⚠ no topo
3. Gravar a regra em **`AGENTS.md`** — na secção de regras críticas
4. Confirmar ao utilizador que foi gravado nos **três** ficheiros

**Nunca gravar só num ficheiro.** A regra só está activa quando está nos três.

## Regras críticas

- **Lang files**: nunca sobrescrever entradas existentes — só adicionar keys novas
- **Changelog**: sempre adicionar ao fim, nunca no meio
- **steps.md**: manter até 100 entradas; ao adicionar a 101ª, remover a mais antiga
- **steps.md**: quando houver mudança de versão, demarcar com cabeçalho explícito no histórico da nova versão
- **Compilar sempre** após modificar o `.py`: `python -m py_compile Data\\locres_csv_importer.py`
- Ver `PROJECT_KNOWLEDGE.md` secção "ARMADILHAS CONHECIDAS" antes de modificar código
- **`self._s` é um `dict` simples** — não tem `.has_section()` nem `.get(section, key)`; para ler/escrever `Settings.ini` usar sempre um `ConfigParser` próprio com `SETTINGS` (constante global)
- **`save_settings(d)`** lê o ficheiro existente antes de gravar `[app]` — nunca reescrever do zero ou apaga as secções `[table_*]`
- **`T(key)`** só aceita `**kwargs` — nunca passar argumentos posicionais ou a janela falha silenciosamente
- **`release_notes.md`** e **`README.md`** actualizar sempre que houver nova versão ou features significativas
- **Procedimento "retirar barra"**: ao aplicar a uma janela Toplevel — 3 passos obrigatórios: (1) `overrideredirect(True)`, (2) bind de drag `<Button-1>`/`<B1-Motion>` em todos os widgets do cabeçalho, (3) `win.after(20, _ensure_front)` com `attributes("-topmost",True)` + `lift()` + `focus_force()`. Ver `PROJECT_KNOWLEDGE.md` secção "RETIRAR BARRA". O procedimento pode crescer — aplicar sempre completo.

## Stack

- Python 3.x + tkinter
- Dependências principais: `pylocres`, `pypresence` (opcional), `Pillow` (build/UI)
- Windows — usar caminhos com `os.path.join`

## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

When the user types `/graphify`, use the installed graphify skill or instructions before doing anything else.

Rules:
- For codebase questions, first run `graphify query "<question>"` when graphify-out/graph.json exists. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- Dirty graphify-out/ files are expected after hooks or incremental updates; dirty graph files are not a reason to skip graphify. Only skip graphify if the task is about stale or incorrect graph output, or the user explicitly says not to use it.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
