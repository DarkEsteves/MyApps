# Release Notes — TGAImagetoPNG

---

## v1.0.0 — 10 de Junho de 2026

Primeira versão do TGAImagetoPNG, conversor de ficheiros `.tga` para `.png` desenvolvido para o workflow de modding do Icarus.

### O que faz

- Converte todos os ficheiros `.tga` de uma pasta (e subpastas) para `.png`
- Remove automaticamente o fundo preto ou branco
- Preserva ou usa o canal alpha nativo do TGA quando disponível
- Aplica perfil de cor sRGB a todos os ficheiros convertidos
- Suporta redimensionamento para 16, 32, 64, 128, 256, 512 px ou tamanho original

### Interface

- Seletor de estilo Qt (Fusion, Windows, Vista, etc.)
- Tradução Português / Inglês
- Log em tempo real com erros detalhados
- Configurações guardadas automaticamente entre sessões

### Requisitos

- Python 3.11+
- PySide6, Pillow, numpy, scipy

```
pip install PySide6 Pillow numpy scipy
```

### Como usar

1. Executar `tga_to_png.bat`
2. Escolher pasta de origem com os `.tga`
3. Escolher pasta de destino (opcional)
4. Configurar opções de tamanho e estrutura
5. Clicar **Converter**
