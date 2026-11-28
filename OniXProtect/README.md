<div align="center">

# OniXProtect

**Security dashboard local — shield, watcher e monitorização de sistema**

[![release](https://img.shields.io/badge/release-v1.0.0-blue?style=flat-square)](https://github.com/DarkEsteves/MyApps/releases)
[![platform](https://img.shields.io/badge/platform-Windows-lightgrey?style=flat-square)](https://github.com/DarkEsteves/MyApps)
[![python](https://img.shields.io/badge/python-3.14-yellow?style=flat-square)](https://www.python.org/)
[![license](https://img.shields.io/badge/license-MIT-green?style=flat-square)](../LICENSE)

**[Release](#-release) · [Source](#-source) · [Funcionalidades](#-funcionalidades)**

</div>

![OniXProtect interface](screenshot.png)

---

## 📥 Release

| Ficheiro | Descrição |
|----------|-----------|
| [OniXProtect-v1.0.0-portable.zip](https://github.com/DarkEsteves/MyApps/releases/download/OniXProtect-v1.0.0/OniXProtect-v1.0.0-portable.zip) | Portátil completo (exe + plugins + temas) |

> Extrair a pasta completa. `OniXProtect.exe` corre sem instalação.
> As chaves privadas de assinatura de plugins **não** são incluídas — são geradas localmente no primeiro arranque.

## 📄 Source

Código em [Source/](Source/) — GUI PyWebView (`onixprotect_gui.py`), loader, plugins e sistema de build.

```bash
cd Source
python -m PyInstaller build.spec
```

Requer Python 3.14, PyInstaller, `webview` e `psutil`.

---

## ✨ Funcionalidades

**Português**
- **Shield** — watchdog de processos com regras configuráveis.
- **Watcher** — monitorização de ficheiros e alertas.
- **System** — CPU, RAM, GPU, VRAM, rede e temperatura em tempo real.
- Plugins modulares em `Data/Plugins/<nome>/` com `plugin.json`, UI e backend.
- Assinatura Ed25519 + SHA-256 de plugins; o loader verifica integridade antes de carregar.
- Logs locais em `Data/Logs/`, relatórios em `Data/Reports/`.
- Interface PT/EN, temas claro/escuro/OmniRoute.

**English**
- **Shield** — process watchdog with configurable rules.
- **Watcher** — file monitoring and alerts.
- **System** — real-time CPU, RAM, GPU, VRAM, network and temperature.
- Modular plugins under `Data/Plugins/<name>/` with `plugin.json`, UI and backend.
- Ed25519 + SHA-256 plugin signing; the loader verifies integrity before loading.
- Local logs in `Data/Logs/`, reports in `Data/Reports/`.
- PT/EN interface, light/dark/OmniRoute themes.

<div align="center"><sub>DarkEsteves · MIT</sub></div>
