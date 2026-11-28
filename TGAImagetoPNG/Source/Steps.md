# TGAImagetoPNG — Steps de Desenvolvimento

## Estrutura do Projeto

```
TGAImagetoPNG/
  tga_to_png.bat        — Lançador (sem janela CMD, usa pythonw)
  tga_to_png.ui         — Interface gráfica (Qt Designer)
  tga_to_png.ini        — Configurações persistentes (gerado automaticamente)
  requirements.txt      — Dependências Python
  pyproject.toml        — Metadata do projeto
  ToDo.txt              — Tarefas pendentes e concluídas
  Steps.md              — Este ficheiro
  CHANGELOG.md          — Histórico de versões
  PROJECT_KNOWLEDGE.md  — Decisões técnicas e contexto
  release_notes.md      — Notas de lançamento públicas
  Lang/
    lang_pt.ini         — Strings em Português
    lang_en.ini         — Strings em Inglês
  Data/
    tga_to_png.py       — Código principal
    Logs/
      tga_to_png.log    — Log de arranque e erros (mais recente primeiro)
```

## Dependências

```
pip install PySide6 Pillow numpy scipy
```

## Como correr

```
tga_to_png.bat          — Produção (sem janela CMD)
python Data\tga_to_png.py  — Desenvolvimento (com output no terminal)
```

## Editar a Interface

1. Abrir `tga_to_png.ui` no Qt Designer
2. Editar widgets, layouts, propriedades
3. Guardar — as alterações refletem-se na app automaticamente

## Adicionar nova língua

1. Copiar `Lang/lang_pt.ini` para `Lang/lang_XX.ini`
2. Traduzir todos os valores
3. Adicionar o botão correspondente na UI e no código

## Sistema de Logs

- Ficheiro: `Data/Logs/tga_to_png.log`
- Mais recente primeiro
- Captura erros de arranque via `sys.excepthook`
- Level: DEBUG (tudo é registado)

## Pipeline de Conversão

```
TGA aberto
  └─ tem alpha nativo?
       ├─ Sim → usar alpha directamente
       └─ Não → detectar cor de fundo (cantos)
                  ├─ Preto → flood fill threshold < 15
                  └─ Branco → flood fill threshold > 240
                               └─ Convex hull para fechar buracos
  └─ fix_all_white() → se all-white, RGB → preto (thumbnail visível)
  └─ Redimensionar se necessário (LANCZOS)
  └─ Guardar PNG com perfil sRGB
```
