<div align="center">

# TGAImagetoPNG

**Conversor de TGA para PNG — interface desktop para mods do Icarus**

[![release](https://img.shields.io/badge/release-v1.0.0-blue?style=flat-square)](https://github.com/DarkEsteves/MyApps/releases)
[![platform](https://img.shields.io/badge/platform-Windows-lightgrey?style=flat-square)](https://github.com/DarkEsteves/MyApps)
[![python](https://img.shields.io/badge/python-3.14-yellow?style=flat-square)](https://www.python.org/)
[![license](https://img.shields.io/badge/license-MIT-green?style=flat-square)](../LICENSE)

**[Release](#-release) · [Source](#-source) · [Funcionalidades](#-funcionalidades)**

</div>

<div align="center">

![TGAImagetoPNG interface](screenshot.png)

</div>

## 🧠 O que é e para que serve

**Português**

O TGAImagetoPNG converte **ficheiros `.tga` em `.png` em massa**, numa interface desktop. O formato TGA é comum em texturas de jogos (o Icarus, por exemplo) mas não abre em muitos editores e sites; o PNG é universal. A app percorre uma pasta de origem, converte todas as imagens e aplica as opções escolhidas.

Serve para:
- Converter centenas de texturas TGA de um mod de uma só vez;
- Manter a estrutura de subpastas, achatar tudo numa pasta, ou renomear/sobrescrever conflitos;
- Escolher o tamanho final (original, 512, 256, 128, 64, 32 ou 16 px);
- Remover o fundo das imagens (flood fill + convex hull) quando é necessário extrair um objeto;
- Acompanhar progresso e log em tempo real, em PT/EN, com vários estilos Qt.

As definições ficam em `TGAImagetoPNG.ini` e a app é portátil: basta a pasta `dist/TGAImagetoPNG/` com o exe e a pasta `Data`.

**English**

TGAImagetoPNG batch-converts **`.tga` files to `.png`** in a desktop interface. TGA is common for game textures (Icarus, for instance) but won't open in many editors and sites; PNG is universal. The app walks a source folder, converts every image and applies your options.

Use it to:
- Convert hundreds of mod textures in one go;
- Preserve subfolders, flatten everything into one folder, or rename/overwrite conflicts;
- Pick the output size (original, 512, 256, 128, 64, 32 or 16 px);
- Remove image backgrounds (flood fill + convex hull) when extracting an object;
- Follow progress and live log, in PT/EN, with multiple Qt styles.

Settings persist in `TGAImagetoPNG.ini` and the app is portable: just the `dist/TGAImagetoPNG/` folder with the exe and `Data`.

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
