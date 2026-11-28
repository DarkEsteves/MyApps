# PROJECT_KNOWLEDGE — TGAImagetoPNG

Decisões técnicas, contexto e conhecimento acumulado do projeto.

---

## Stack

| Componente     | Escolha         | Motivo |
|----------------|-----------------|--------|
| UI Framework   | PySide6         | Suporte nativo a temas Qt, ficheiros .ui, melhor no Windows |
| UI Design      | Qt Designer (.ui) | Separação entre design e lógica |
| Imagem         | Pillow (PIL)    | Suporte TGA, ICC profiles, RGBA |
| Processamento  | numpy + scipy   | Flood fill, morphology, convex hull |
| Threading      | QThread         | Integração nativa com event loop Qt |
| Configuração   | configparser    | INI simples, compatível com a LocresTools |
| Logs           | logging         | Padrão Python, mais recente primeiro |

---

## Decisões técnicas

### Remoção de fundo
- **Flood fill dos cantos** em vez de threshold global — evita remover zonas escuras/claras do próprio asset
- **Convex hull** para preencher buracos interiores (ex: pega de uma mala)
- **Threshold adaptativo**: < 15 para preto, > 240 para branco, detetado automaticamente pelos cantos
- **Alpha nativo**: se o TGA já tem canal alpha válido, usa-o diretamente sem flood fill

### Imagens all-white
- TGAs de UI do Icarus têm RGB=255 com alpha a definir a forma
- O Windows Explorer mostra thumbnail branco sobre fundo branco = invisível
- Solução: se todos os pixels visíveis forem brancos, mudar RGB para preto (alpha intacto)
- O jogo usa o alpha, não o RGB, por isso não afeta o resultado in-game

### Threading
- Conversão corre em `QThread` para não bloquear a UI
- Comunicação via `Signal/Slot` (thread-safe no Qt)
- `Signals` é uma classe separada herdando `QObject` porque `QThread` não suporta múltiplos sinais diretamente

### Ficheiro .ui
- Localizado na **pasta raiz** do projeto (não em `Data/`)
- Carregado em runtime via `QUiLoader` — não é compilado
- Permite edição visual no Qt Designer sem recompilar nada

### Sistema de logs
- Localização: `Data/Logs/tga_to_png.log`
- Mais recente primeiro (prepend ao ficheiro)
- `sys.excepthook` captura crashes não tratados
- `_LOG_DIR.mkdir(exist_ok=True)` cria a pasta automaticamente

### INI
- Localização: pasta raiz do projeto
- Criado automaticamente no primeiro arranque com valores por defeito
- Guarda: última pasta de origem, destino, língua e estilo Qt

---

## Ficheiros TGA do Icarus

| Tipo               | Alpha | Fundo    | Tratamento |
|--------------------|-------|----------|------------|
| Ícones de items    | Sim   | Preto    | Alpha nativo |
| UI masks/frames    | Sim   | Preto    | Alpha nativo + fix all-white |
| Texturas antigas   | Não   | Preto    | Flood fill preto |
| Assets exportados do FModel como TGA | Sim | Transparente | Alpha nativo |

---

## Python

- Versão em uso: Python 3.14 em `G:\Python314\`
- PySide6 instalado via pip
- Lançado com `pythonw.exe` para evitar janela CMD
