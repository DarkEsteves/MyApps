<div align="center">

# MediaForge

**Download e conversão de mídia —interface desktop, sem navegador**

[![release](https://img.shields.io/badge/release-v1.0.0-blue?style=flat-square)](https://github.com/DarkEsteves/MyApps/releases)
[![platform](https://img.shields.io/badge/platform-Windows-lightgrey?style=flat-square)](https://github.com/DarkEsteves/MyApps)
[![python](https://img.shields.io/badge/python-3.14-yellow?style=flat-square)](https://www.python.org/)
[![license](https://img.shields.io/badge/license-MIT-green?style=flat-square)](../LICENSE)

**[Release](#-release) · [Source](#-source) · [Funcionalidades](#-funcionalidades) · [Build](#-build)**

</div>

---

## 📥 Release

| Ficheiro | Tamanho | Descrição |
|----------|---------|-----------|
| [MediaForge-v1.0.0-portable.zip](https://github.com/DarkEsteves/MyApps/releases/download/MediaForge-v1.0.0/MediaForge-v1.0.0-portable.zip) | ~195 MB | Portátil completo (exe + FFmpeg + ffprobe) |
| [MediaForge-v1.0.0-portable-lite.7z](https://github.com/DarkEsteves/MyApps/releases/download/MediaForge-v1.0.0/MediaForge-v1.0.0-portable-lite.7z) | ~52 MB | Versão lite (exe + FFmpeg) |
| [MediaForge-v1.0.0-portable-lite-under50.7z](https://github.com/DarkEsteves/MyApps/releases/download/MediaForge-v1.0.0/MediaForge-v1.0.0-portable-lite-under50.7z) | ~47 MB | Lite comprimido ao máximo |

> Extrair a pasta completa. O `MediaForge.exe` precisa da subpasta `tools` com `ffmpeg.exe`.

## 📄 Source

O código-fonte está em [Source/](Source/) — `app.py`, `index.html`, specs de build e scripts.

```bash
cd Source
build.bat
```

Requer Python 3.14, PyInstaller, `webview` e `yt-dlp`.

---

## ✨ Funcionalidades

**Português**
- Transferência por URL (YouTube e outros sites suportados por `yt-dlp`).
- Conversão de ficheiros locais com FFmpeg.
- Áudio: MP3, M4A, WAV, FLAC, Opus. Vídeo: MP4, MKV, WebM, MOV.
- Escolha de qualidade e pasta de destino.
- Progresso, velocidade, tempo estimado e cancelamento.
- Interface desktop PyWebView — não abre o navegador.
- API local apenas em `127.0.0.1:47821`.

**English**
- URL downloads (YouTube and other `yt-dlp`-compatible services).
- Local file conversion with FFmpeg.
- Audio: MP3, M4A, WAV, FLAC, Opus. Video: MP4, MKV, WebM, MOV.
- Quality and destination-folder selection.
- Progress, speed, ETA and cancellation.
- Embedded PyWebView desktop interface — no browser.
- Local-only API on `127.0.0.1:47821`.

O utilizador é responsável por respeitar direitos de autor e termos do serviço de origem.

---

## 🛠️ Build

```bash
cd Source
python -m py_compile app.py
python -m PyInstaller MediaForge.spec
```

<div align="center"><sub>DarkEsteves · MIT</sub></div>
