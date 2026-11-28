<div align="center">

# MediaForge

**Download e conversão de mídia —interface desktop, sem navegador**

[![release](https://img.shields.io/badge/release-v1.0.0-blue?style=flat-square)](https://github.com/DarkEsteves/MyApps/releases)
[![platform](https://img.shields.io/badge/platform-Windows-lightgrey?style=flat-square)](https://github.com/DarkEsteves/MyApps)
[![python](https://img.shields.io/badge/python-3.14-yellow?style=flat-square)](https://www.python.org/)
[![license](https://img.shields.io/badge/license-MIT-green?style=flat-square)](../LICENSE)

**[Release](#-release) · [Source](#-source) · [Funcionalidades](#-funcionalidades) · [Build](#-build)**

</div>

<div align="center">

![MediaForge interface](screenshot.png)

</div>

## 🧠 O que é e para que serve

**Português**

O MediaForge é uma aplicação desktop para **descarregar vídeos/áudio de URLs** e **converter ficheiros locais**, tudo numa janela própria — não abre o browser. Por baixo usa `yt-dlp` para obter o conteúdo de sites compatíveis (YouTube, Vimeo, TikTok, etc.) e `FFmpeg` para converter e juntar áudio ao vídeo.

Serve para, por exemplo:
- Guardar um vídeo do YouTube em MP4 com a qualidade escolhida;
- Extrair só o áudio de um vídeo para MP3, M4A, FLAC, WAV ou Opus;
- Converter um ficheiro que já tens no PC para outro formato (MP4, MKV, WebM, MOV);
- Acompanhar progresso, velocidade e tempo estimado, e cancelar a transferência a meio.

A app corre localmente com uma API restrita a `127.0.0.1:47821` (saúde, estado e cancelamento). É portátil: basta a pasta `dist` completa com `tools/ffmpeg.exe`. O utilizador deve respeitar direitos de autor e os termos do serviço de origem.

**English**

MediaForge is a desktop app for **downloading video/audio from URLs** and **converting local files**, in its own window — no browser. It uses `yt-dlp` to fetch content from compatible sites (YouTube, Vimeo, TikTok, etc.) and `FFmpeg` to convert and merge audio into video.

Use it to:
- Save a YouTube video as MP4 at the quality you pick;
- Extract only the audio to MP3, M4A, FLAC, WAV or Opus;
- Convert a file already on your PC to another format (MP4, MKV, WebM, MOV);
- Track progress, speed and ETA, and cancel a transfer mid-way.

It runs locally with an API bound to `127.0.0.1:47821` (health, status, cancel). Portable: just ship the full `dist` folder with `tools/ffmpeg.exe`. Users are responsible for copyright and the source service's terms.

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
