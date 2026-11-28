# CHANGELOG — TGAImagetoPNG

Todas as alterações significativas estão documentadas aqui.
Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-PT/1.0.0/).

---

## [Não lançado]

### A fazer
- Pré-visualização antes/depois
- Conversão incremental (só ficheiros modificados)
- Drag & drop de pastas

---

## [1.0.0] — 2026-06-10

### Adicionado
- Interface gráfica em PySide6 com ficheiro `.ui` editável no Qt Designer
- Seletor de estilo Qt (Fusion, Windows, windowsvista, etc.)
- Tradução PT/EN via `Lang/lang_*.ini`
- Persistência de configurações em `tga_to_png.ini`
- Sistema de logs em `Data/Logs/tga_to_png.log` (mais recente primeiro)
- Remoção de fundo automática: preto e branco (flood fill + convex hull)
- Suporte a alpha nativo do TGA (sem flood fill desnecessário)
- Fix para imagens all-white (thumbnail invisível no Windows Explorer)
- Redimensionamento: Original, 512×512, 256×256, 128×128, 64×64, 32×32, 16×16
- Estrutura de destino: preservar subpastas ou flat
- Gestão de conflitos: renomear automaticamente ou substituir
- Erros detalhados no log da app com traceback completo
- Lançador `.bat` sem janela CMD (pythonw)
- Criação automática do `tga_to_png.ini` no primeiro arranque

### Migrado
- Reescrito de tkinter para PySide6
