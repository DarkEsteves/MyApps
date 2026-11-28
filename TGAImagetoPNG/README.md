<div align="center">

# TGAImagetoPNG

**Conversor de TGA para PNG — interface desktop para mods do Icarus**

[![release](https://img.shields.io/badge/release-v1.0.0-blue?style=flat-square)](https://github.com/DarkEsteves/MyApps/releases)
[![platform](https://img.shields.io/badge/platform-Windows-lightgrey?style=flat-square)](https://github.com/DarkEsteves/MyApps)
[![python](https://img.shields.io/badge/python-3.14-yellow?style=flat-square)](https://www.python.org/)
[![license](https://img.shields.io/badge/license-MIT-green?style=flat-square)](../LICENSE)

**[Release](#-release) · [Source](#-source) · [Funcionalidades](#-funcionalidades)**

</div>

![TGAImagetoPNG interface](screenshot.png)

---

## 📥 Release

| Ficheiro | Descrição |
|----------|-----------|
| [TGAImagetoPNG-v1.0.0-portable.zip](https://github.com/DarkEsteves/MyApps/releases/download/TGAImagetoPNG-v1.0.0/TGAImagetoPNG-v1.0.0-portable.zip) | Portátil completo (exe + Data) |

> Extrair a pasta completa e executar `TGAImagetoPNG.exe`.

## 📄 Source

Código em [Source/](Source/) — `TGAImagetoPNG.py`, UI (`.ui`), ícones, config e script de build.

```bash
cd Source
python -m PyInstaller build.spec
```

Requer Python 3.14, PyInstaller, PySide6, Pillow, NumPy e SciPy.

---

## ✨ Funcionalidades

**Português**
- Converte ficheiros `.tga` para `.png` em massa (pasta de origem → destino).
- Preserva subpastas, achata tudo numa pasta ou renomeia/sobrescreve conflitos.
- Output: original ou redimensionado (512, 256, 128, 64, 32, 16 px).
- Remove fundo (flood fill + convex hull) — opcional.
- Barra de progresso e log em tempo real.
- Interface PT/EN com vários estilos Qt (Fusion, etc.).
- Config persistida em `TGAImagetoPNG.ini`.

**English**
- Batch-converts `.tga` files to `.png` (source folder → destination).
- Preserve subfolders, flatten into one folder, or rename/overwrite conflicts.
- Output: original or resized (512, 256, 128, 64, 32, 16 px).
- Background removal (flood fill + convex hull) — optional.
- Real-time progress bar and log.
- PT/EN interface with multiple Qt styles (Fusion, etc.).
- Settings persisted in `TGAImagetoPNG.ini`.

<div align="center"><sub>DarkEsteves · MIT</sub></div>
