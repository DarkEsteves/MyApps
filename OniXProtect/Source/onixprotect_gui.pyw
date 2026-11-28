#!/usr/bin/env python3
"""
OniXProtect — GUI (PyWebView + HTML/CSS)
v3.1 — tray icon fix, settings modal, startup options
"""

import os, sys, json, time, queue, socket, ctypes, signal, threading, subprocess, configparser
from pathlib import Path
from datetime import datetime
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from PIL import Image
import onixprotect_updater as updater
import onixprotect_plugins as plugins

os.environ["PYWEBVIEW_GUI"] = "edgechromium"

if sys.stdout is None or sys.stderr is None:
    # Sem consola (pythonw em dev / exe windowed congelado) o stdout e None
    # e qualquer print() rebenta — manda tudo para o devnull.
    _devnull = open(os.devnull, "w", encoding="utf-8")
    if sys.stdout is None: sys.stdout = _devnull
    if sys.stderr is None: sys.stderr = _devnull

# ============================================================
# Pasta do app: congelado (PyInstaller) = pasta do proprio .exe
# (build portatil — o Data vai ao lado do exe); em dev = a pasta
# deste ficheiro. Congelado, o ShielD/WatCher sao os .exe embutidos
# nos respetivos plugins (Data\Plugins\<nome>\*.exe); em dev, SYSTEM_PYTHON + .py.
FROZEN = getattr(sys, "frozen", False)
ONIXPROTECT_DIR = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent
PLUGINS_DIR = ONIXPROTECT_DIR / "Data" / "Plugins"
ONIXPROTECT_SCRIPT = PLUGINS_DIR / "shield" / ("shield.exe" if FROZEN else "shield.py")
WATCHER_SCRIPT = PLUGINS_DIR / "watcher" / ("watcher.exe" if FROZEN else "watcher.py")
LOG_DIR = ONIXPROTECT_DIR / "Data" / "Logs"
CONFIG_FILE = ONIXPROTECT_DIR / "OniXProtect.ini"
CHANGELOG_FILE = ONIXPROTECT_DIR / "Data" / "Docs" / "Changelog.md"
ICONS_DIR = ONIXPROTECT_DIR / "Data" / "Content"
THEMES_DIR = ONIXPROTECT_DIR / "Data" / "Themes"
LANG_DIR = ONIXPROTECT_DIR / "Data" / "Lang"
STARTUP_LINK = Path(os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\OniXProtect.lnk"))

LOG_DIR.mkdir(parents=True, exist_ok=True)
THEMES_DIR.mkdir(parents=True, exist_ok=True)
LANG_DIR.mkdir(parents=True, exist_ok=True)
SYSTEM_PYTHON = r"G:\Python\python.exe"
SYSTEM_PYTHONW = str(Path(SYSTEM_PYTHON).with_name("pythonw.exe"))

def spawn_cmd(script) -> list:
    """Linha de comando para lancar um modulo do app (ShielD/WatCher):
    o proprio .exe quando congelado; python + .py em desenvolvimento."""
    return [str(script)] if FROZEN else [SYSTEM_PYTHON, str(script)]

def child_env() -> dict:
    """Ambiente limpo para lancar os .exe dos modulos. Congelado (onefile),
    o bootloader do pai deixa _MEIPASS2/_PYI* no ambiente — se o filho
    (tambem onefile) herdar, salta a propria extracao e nasce morto."""
    env = dict(os.environ)
    for k in [k for k in env if k == "_MEIPASS2" or k.startswith("_PYI")]:
        env.pop(k, None)
    return env

HOST, PORT = "127.0.0.1", 8778
GUI_URL = f"http://{HOST}:{PORT}"

# ============================================================
# CONFIG (.ini) — Options / Window / State
# ============================================================
def _bool(v, default=False):
    if v is None: return default
    if isinstance(v, bool): return v
    return str(v).strip().lower() in ("1", "true", "yes", "on")

def load_config():
    """Le o OniXProtect.ini. Devolve (options, window, state), todos dict.
    As opcoes ficam divididas por secao consoante o modulo a que pertencem
    ([App], [ShielD], [WatCher], [System]) -- mas por retrocompatibilidade,
    se uma chave nao existir na secao nova, tenta a antiga [Options] antes
    de cair no valor por omissao (assim configs antigas nao se perdem)."""
    cp = configparser.ConfigParser()
    if CONFIG_FILE.exists():
        try: cp.read(CONFIG_FILE, encoding="utf-8")
        except Exception: pass

    def _b(section, key, default, legacy_key=None):
        return cp.getboolean(section, key, fallback=cp.getboolean("Options", legacy_key or key, fallback=default))

    def _s(section, key, default):
        return cp.get(section, key, fallback=cp.get("Options", key, fallback=default))

    options = {
        "startup":         _b("App", "startup", True),
        "start_minimized": _b("App", "start_minimized", False),
        "minimized":       _b("App", "minimized", False),
        "confirm_exit":    _b("App", "confirm_exit", True),
        "update_check_on_startup": _b("App", "update_check_on_startup", False),
        "theme":           _s("App", "theme", "Dark"),
        "language":        _s("App", "language", "pt"),
        "auto_shield":     _b("ShielD", "auto_shield", True),
        "auto_watcher":    _b("WatCher", "auto_watcher", False),
        "watcher_autokill": cp.getboolean("WatCher", "watcher_autokill", fallback=cp.getboolean("Options", "watcher_autokill", fallback=cp.getboolean("Options", "detector_autokill", fallback=False))),
        "watcher_continuous": _b("WatCher", "watcher_continuous", False),
        "watcher_save_report": _b("WatCher", "watcher_save_report", True),
        "report_include_summary": _b("WatCher", "report_include_summary", True),
        "report_include_top": _b("WatCher", "report_include_top", True),
        "report_only_if_alerts": _b("WatCher", "report_only_if_alerts", False),
        "report_include_details": _b("WatCher", "report_include_details", False),
        "report_all_reasons": _b("WatCher", "report_all_reasons", False),
        "report_save_everything": _b("WatCher", "report_save_everything", False),
        "tray_ignore_watcher": _b("WatCher", "tray_ignore_watcher", False),
        "chart_transparent_bg": _b("System", "chart_transparent_bg", False),
    }
    window = {
        "x":      cp.getint("Window", "x", fallback=None) if cp.has_option("Window", "x") else None,
        "y":      cp.getint("Window", "y", fallback=None) if cp.has_option("Window", "y") else None,
        "width":  cp.getint("Window", "width", fallback=900),
        "height": cp.getint("Window", "height", fallback=600),
    }
    state = {
        "shield_running":    cp.getboolean("State", "shield_running", fallback=False),
        "watcher_running":  cp.getboolean("State", "watcher_running", fallback=cp.getboolean("State", "detector_running", fallback=False)),
        "watcher_interval": cp.getint("State", "watcher_interval", fallback=cp.getint("State", "detector_interval", fallback=60)),
        "lockdown_active":   cp.getboolean("State", "lockdown_active", fallback=False),
    }
    return options, window, state

# Mapa chave -> seccao do .ini, para o save_config saber onde gravar cada
# opcao (dividido por modulo: App/ShielD/WatCher/System).
_OPTION_SECTION = {
    "startup": "App", "start_minimized": "App", "minimized": "App",
    "confirm_exit": "App", "update_check_on_startup": "App",
    "theme": "App", "language": "App",
    "auto_shield": "ShielD",
    "auto_watcher": "WatCher", "watcher_autokill": "WatCher",
    "watcher_continuous": "WatCher", "watcher_save_report": "WatCher",
    "report_include_summary": "WatCher", "report_include_top": "WatCher",
    "report_only_if_alerts": "WatCher", "report_include_details": "WatCher",
    "report_all_reasons": "WatCher", "report_save_everything": "WatCher",
    "tray_ignore_watcher": "WatCher",
    "chart_transparent_bg": "System",
}

def save_config(options=None, window=None, state=None):
    """Grava (parcial ou total) preservando as seccoes que nao forem passadas.
    Cada opcao vai para a sua secao por modulo (ver _OPTION_SECTION); chaves
    desconhecidas caem em [Options], por seguranca."""
    cp = configparser.ConfigParser()
    if CONFIG_FILE.exists():
        try: cp.read(CONFIG_FILE, encoding="utf-8")
        except Exception: pass

    for sect in ("App", "ShielD", "WatCher", "System", "Window", "State"):
        if not cp.has_section(sect): cp.add_section(sect)

    if options:
        for k, v in options.items():
            sect = _OPTION_SECTION.get(k, "Options")
            if sect == "Options" and not cp.has_section("Options"):
                cp.add_section("Options")
            cp.set(sect, k, str(v))
            # Limpa o valor antigo em [Options], se existir, para nao ficarem
            # duas copias divergentes da mesma chave.
            if sect != "Options" and cp.has_option("Options", k):
                cp.remove_option("Options", k)
    if window:
        for k, v in window.items():
            if v is not None:
                cp.set("Window", k, str(v))
    if state:
        for k, v in state.items():
            cp.set("State", k, str(v))

    try:
        CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        if cp.has_section("Options") and not cp.options("Options"):
            cp.remove_section("Options")
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            cp.write(f)
    except Exception as e:
        print(f"[CONFIG] Erro a gravar {CONFIG_FILE}: {e}", flush=True)

settings, window_cfg, state_cfg = load_config()
# Migra tudo para as seccoes por modulo de uma vez, no arranque -- sem isto,
# uma opcao antiga em [Options] so mudava de seccao quando fosse alterada,
# o que deixava o .ini com uma mistura de formatos por tempo indefinido.
save_config(options=settings, window=window_cfg, state=state_cfg)

def save_settings(settings):
    """Mantido por compatibilidade — grava so a seccao Options."""
    save_config(options=settings)

def set_startup(enabled):
    import pythoncom
    pythoncom.CoInitialize()
    try:
        from win32com.client import Dispatch
        shell = Dispatch("WScript.Shell")
        startup_dir = shell.SpecialFolders("Startup")
        lnk_path = Path(startup_dir) / "OniXProtect.lnk"
        if enabled:
            shortcut = shell.CreateShortcut(str(lnk_path))
            if FROZEN:
                # Build portatil: o atalho aponta ao proprio .exe
                shortcut.TargetPath = sys.executable
                shortcut.Arguments = ""
            else:
                shortcut.TargetPath = SYSTEM_PYTHONW
                shortcut.Arguments = f'"{ONIXPROTECT_DIR / "onixprotect_gui.pyw"}"'
            shortcut.WorkingDirectory = str(ONIXPROTECT_DIR)
            shortcut.Description = "OniXProtect"
            shortcut.IconLocation = str(ICONS_DIR / "icon_Green.ico")
            shortcut.Save()
        else:
            if lnk_path.exists():
                lnk_path.unlink()
        settings["startup"] = enabled
        save_settings(settings)
    finally:
        pythoncom.CoUninitialize()

def set_setting(key, value):
    settings[key] = value
    save_settings(settings)
    if key == "startup":
        set_startup(value)
    if key == "tray_ignore_watcher":
        _apply_tray_icon()

def save_state():
    """Grava o estado atual (on/off) do OniXProtect e WatCher no .ini."""
    state_cfg["shield_running"] = pm.is_shield_running()
    state_cfg["watcher_running"] = pm.is_watcher_running()
    save_config(state=state_cfg)

# ============================================================
# TEMAS (.css em Data\Themes)
# ============================================================
DEFAULT_THEME_CSS = """:root{
--bg:#0d1117;
--bg2:#161b22;
--bg3:#21262d;
--fg:#c9d1d9;
--fg2:#8b949e;
--accent:#3fb950;
--accent-hover:#2ea043;
--danger:#da3633;
--danger-hover:#b62324;
--warn:#d2991d;
--blue:#58a6ff;
--border:#30363d;
--term-bg:#0a0e13;
--term-time:#484f58;
--term-shield:#79c0ff;
--term-detect:#d2a8ff;
--overlay:rgba(0,0,0,.7);
--shadow-color:rgba(0,0,0,.5);
--toggle-knob:#fff;
}
"""

def ensure_default_theme():
    """Cria Dark.css em Data\\Themes se a pasta ainda nao tiver nenhum tema."""
    try:
        if not any(THEMES_DIR.glob("*.css")):
            (THEMES_DIR / "Dark.css").write_text(DEFAULT_THEME_CSS, encoding="utf-8")
    except Exception as e:
        print(f"[THEME] Erro a criar tema por omissao: {e}", flush=True)

def list_themes():
    try:
        return sorted(p.stem for p in THEMES_DIR.glob("*.css"))
    except Exception:
        return []

# ============================================================
# IDIOMAS (.ini em Data\Lang)
# ============================================================
LANGS = [
    {"code": "pt", "file": "LangPt", "name": "Português", "flag": "\U0001F1F5\U0001F1F9"},
    {"code": "en", "file": "LangEn", "name": "English", "flag": "\U0001F1EC\U0001F1E7"},
]

DEFAULT_LANG_STRINGS = {
    "pt": {
        "app_title": "OniXProtect",
        "settings_title_attr": "Definicoes",
        "win_close_title_attr": "Fechar",
        "card_shield": "ShielD",
        "card_watcher": "WatCher",
        "card_interval": "Duração da Sessão",
        "opt_interval_desc": "Quanto tempo o WatCher fica ligado antes de parar sozinho (como o botao Parar).",
        "int_30s": "30 segundos",
        "int_1m": "1 minuto",
        "int_2m": "2 minutos",
        "int_5m": "5 minutos",
        "int_10m": "10 minutos",
        "int_30m": "30 minutos",
        "int_1h": "1 hora",
        "int_2h": "2 horas",
        "btn_ligar": "LIGAR",
        "btn_iniciar": "INICIAR",
        "btn_parar": "PARAR",
        "status_on": "LIGADO",
        "status_off": "DESLIGADO",
        "btn_open_logs": "Abrir pasta de logs",
        "btn_open_reports": "Abrir pasta de relatórios",
        "card_lockdown": "Bloqueio Hard (ACL)",
        "lockdown_warning": "Bloqueia o acesso aos ficheiros de tokens a TODOS, incluindo o próprio Discord. Usa só como emergência.",
        "terminal_title": "Terminal",
        "watcher_terminal_title": "Terminal do WatCher",
        "btn_limpar": "Limpar",
        "settings_heading": "Definicoes",
        "sistema_settings_heading": "Definicoes — SISTEMA",
        "shield_settings_heading": "Definicoes — ShielD",
        "watcher_settings_heading": "Definicoes — WatCher",
        "about_title": "Sobre",
        "about_desc": "OniXProtect — monitorizacao de tokens contra grabbers e malware.",
        "about_version": "Versao :",
        "about_author": "Autor :",
        "about_github": "GitHub :",
        "about_email": "Email :",
        "changelog_title_attr": "Changelog",
        "changelog_heading": "Changelog",
        "changelog_loading": "A carregar…",
        "changelog_error": "Não foi possível ler o Changelog.md.",
        "options_title": "Opcoes",
        "opt_startup_label": "Arrancar com Windows",
        "opt_startup_desc": "Abre a app quando ligas o PC",
        "opt_start_min_label": "Arrancar Minimizado",
        "opt_start_min_desc": "Abre direto na barra, sem mostrar a janela",
        "opt_auto_shield_label": "Iniciar OniXProtect no arranque",
        "opt_auto_shield_desc": "Liga o ShielD automaticamente",
        "opt_auto_watcher_label": "Iniciar WatCher no arranque",
        "opt_auto_watcher_desc": "Liga o WatCher automaticamente quando a app arranca.",
        "opt_confirm_exit_label": "Confirmar ao sair",
        "opt_confirm_exit_desc": "Pede confirmacao antes de encerrar a app pelo \"Sair\" do tray",
        "opt_autokill_label": "Terminar processos automaticamente",
        "opt_autokill_desc": "⚠ Mata o processo se o WatCher confirmar ligacao a webhook Discord (sinal mais fiavel). Risco de falso positivo.",
        "opt_continuous_label": "Modo continuo",
        "opt_continuous_desc": "Desligado (por omissao): o WatCher vigia a sessao toda, mas so avalia e regista no fim -- alertas e resposta automatica so disparam quando a sessao terminar. Ligado: avalia e regista a cada 30s durante a sessao, reagindo em tempo real.",
        "opt_save_report_label": "Guardar relatorio da sessao",
        "opt_save_report_desc": "Ao parar o WatCher (pelo tempo definido ou pelo botao Parar), grava um relatorio da sessao em Data\\Docs (.md) + tabela .png dos processos mais suspeitos em Data\\Reports.",
        "opt_report_summary_label": "Relatório: incluir resumo",
        "opt_report_summary_desc": "Contagens da sessao (processos observados, alertas, terminados automaticamente, janelas avaliadas).",
        "opt_report_top_label": "Relatório: incluir tabela top",
        "opt_report_top_desc": "Tabela dos processos mais suspeitos (.md e .png). Sem isto, o relatorio fica so com o resumo.",
        "opt_report_only_alerts_label": "Relatório: só se houver alertas",
        "opt_report_only_alerts_desc": "Nao grava relatorio de sessoes sem nenhum alerta (evita ficheiros vazios/pouco uteis).",
        "opt_report_details_label": "Relatório: incluir PID e caminho",
        "opt_report_details_desc": "Acrescenta o PID e o caminho do executavel a tabela top (util para identificar exatamente o processo).",
        "opt_report_all_reasons_label": "Relatório: todos os motivos",
        "opt_report_all_reasons_desc": "Mostra todos os motivos distintos observados na sessao, em vez de so o ultimo.",
        "opt_tray_ignore_watcher_label": "Ignorar no ícone da bandeja",
        "opt_tray_ignore_watcher_desc": "O estado do WatCher deixa de contar para a cor do icone -- fica so a refletir o ShielD (verde ligado, vermelho desligado).",
        "opt_save_everything_label": "Relatório: gravar tudo",
        "opt_save_everything_desc": "Ignora as opcoes abaixo -- grava sempre o relatorio completo (resumo, tabela top, PID/caminho, todos os motivos), mesmo sem alertas.",
        "opt_theme_label": "Tema",
        "opt_theme_desc": "Escolhe as cores da aplicacao",
        "opt_lang_label": "Idioma",
        "opt_lang_desc": "Escolhe o idioma da aplicacao",
        "sys_auto_iniciando": "Auto-iniciando ShielD...",
        "sys_terminal_limpo": "Terminal limpo.",
        "sys_gui_iniciada": "OniXProtect v1.0 — GUI iniciada.",
        "sys_reiniciar_intervalo": "A aplicar nova duração de sessão — a reiniciar o WatCher...",
        "sys_reiniciar_definicao": "A aplicar nova definição — a reiniciar o WatCher...",
        "sys_reiniciar_modo": "A aplicar novo modo — a reiniciar o WatCher...",
        "sys_shield_iniciado": "ShielD iniciado.",
        "sys_shield_parado": "ShielD parado.",
        "sys_shield_crash": "ShielD crash: {err}",
        "sys_watcher_iniciado": "WatCher iniciado ({s}s).",
        "sys_watcher_parado": "WatCher parado.",
        "sys_watcher_crash": "WatCher crash: {err}",
        "sys_erro": "Erro: {err}",
        "sys_bloqueio_ativado": "Bloqueio hard ativado.",
        "sys_bloqueio_removido": "Bloqueio hard removido.",
        "sys_bloqueio_falha_ativar": "Falha ao ativar bloqueio hard: {err}",
        "sys_bloqueio_falha_remover": "Falha ao remover bloqueio hard: {err}",
        "sys_bloqueio_erro": "Erro no bloqueio hard: {err}",
        "mock_shield_subtitle": "ShielD (Projecto OniXProtect)",
        "mock_shield_active": "ShielD ativo — 3 paths",
        "mock_watcher_subtitle": "Process WatCher (Projecto OniXProtect)",
        "mock_watcher_window": "Duração da sessão: 60.0s",
        "lvl_alert": "ALERTA",
        "lvl_warn": "AVISO",
        "txt_suspect_label": "Suspeito",
        "card_hardware": "Especificações do PC",
        "hw_user": "Utilizador",
        "hw_windows": "Sistema Operativo",
        "hw_cpu": "CPU",
        "hw_cores": "Núcleos",
        "hw_ram": "RAM",
        "hw_gpu": "GPU",
        "hw_vram_total": "VRAM",
        "card_stats": "SISTEMA",
        "stats_cpu": "CPU",
        "stats_ram": "RAM",
        "stats_gpu": "GPU",
        "stats_vram": "VRAM",
        "stats_down": "Download",
        "stats_up": "Upload",
        "stats_unavailable": "Indisponível",
        "chart_max": "Máx.",
        "chart_min": "Mín.",
        "chart_avg": "Média",
        "chart_transparent_label": "Fundo transparente",
        "upd_title": "Atualizações",
        "upd_installed": "Versão instalada",
        "upd_available_lbl": "Versão disponível",
        "upd_check_btn": "Verificar atualizações",
        "upd_checking": "A verificar...",
        "upd_error": "Erro ao verificar: {err}",
        "upd_latest": "Já tens a versão mais recente.",
        "upd_available": "Versão {ver} disponível.",
        "upd_download_btn": "Descarregar e atualizar",
        "upd_open_page_btn": "Abrir página do release",
        "upd_confirm": "Vou descarregar a atualização e reiniciar a app automaticamente. Continuar?",
        "upd_downloading": "A descarregar e a aplicar a atualização...",
        "upd_restarting": "Atualizado — a reiniciar a app...",
        "upd_autocheck_label": "Verificar ao iniciar",
        "upd_autocheck_desc": "Verifica automaticamente se ha uma versao nova sempre que a app arranca.",
        "upd_manager_btn": "Gerenciador de Atualizações",
        "upd_manager_heading": "Gerenciador de Atualizações",
        "upd_col_name": "Nome",
        "upd_col_type": "Tipo",
        "upd_col_installed": "Instalada",
        "upd_col_available": "Disponível",
        "upd_col_size": "Tamanho",
        "upd_type_app": "Aplicação",
        "upd_selected_count": "1 atualização selecionada",
        "upd_selected_count_suffix_one": " atualização selecionada",
        "upd_selected_count_suffix_many": " atualizações selecionadas",
        "upd_total_size": "Tamanho total:",
        "upd_downloading_lbl": "A transferir:",
        "upd_actions_heading": "Ações",
        "upd_options_heading": "Opções",
        "upd_info_heading": "Informações",
        "upd_last_check": "Última procura:",
        "upd_details_heading": "Detalhes",
        "upd_details_placeholder": "Seleciona uma atualização para ver a descrição.",
        "cli_onixprotect_title": "OniXProtect",
        "cli_onixprotect_subtitle": "(modo watchdog — sem Admin)",
        "cli_onixprotect_active": "OniXProtect ativo — {n} paths",
        "cli_onixprotect_stopping": "OniXProtect a parar...",
        "cli_watcher_title": "Process WatCher (OniXProtect Project)",
        "cli_watcher_started": "WatCher iniciado — modo watchdog",
        "cli_watcher_window": "Janela de observacao: {s}s (avalia comportamento no fim de cada janela)",
        "cli_watcher_resolution": "Resolucao de observacao: {s}s (fixo)",
        "cli_watcher_monitoring": "A monitorizar: processos + servicos Windows + webhooks Discord",
        "cli_watcher_autokill_active": "Resposta ativa (terminar processo em sinal de webhook): ATIVA",
        "cli_watcher_autokill_off": "Resposta ativa (terminar processo em sinal de webhook): desligada",
        "cli_logs_label": "Logs",
    },
    "en": {
        "app_title": "OniXProtect",
        "settings_title_attr": "Settings",
        "win_close_title_attr": "Close",
        "card_shield": "ShielD",
        "card_watcher": "WatCher",
        "card_interval": "Session Duration",
        "opt_interval_desc": "How long the WatCher stays on before stopping by itself (same as the Stop button).",
        "int_30s": "30 seconds",
        "int_1m": "1 minute",
        "int_2m": "2 minutes",
        "int_5m": "5 minutes",
        "int_10m": "10 minutes",
        "int_30m": "30 minutes",
        "int_1h": "1 hour",
        "int_2h": "2 hours",
        "btn_ligar": "START",
        "btn_iniciar": "START",
        "btn_parar": "STOP",
        "status_on": "ON",
        "status_off": "OFF",
        "btn_open_logs": "Open logs folder",
        "btn_open_reports": "Open reports folder",
        "card_lockdown": "Hard Lockdown (ACL)",
        "lockdown_warning": "Blocks access to the token files for EVERYONE, including Discord itself. Use only as an emergency measure.",
        "terminal_title": "Terminal",
        "watcher_terminal_title": "WatCher Terminal",
        "btn_limpar": "Clear",
        "settings_heading": "Settings",
        "sistema_settings_heading": "Settings — SYSTEM",
        "shield_settings_heading": "Settings — ShielD",
        "watcher_settings_heading": "Settings — WatCher",
        "about_title": "About",
        "about_desc": "OniXProtect — token monitoring against grabbers and malware.",
        "about_version": "Version:",
        "about_author": "Author:",
        "about_github": "GitHub:",
        "about_email": "Email:",
        "changelog_title_attr": "Changelog",
        "changelog_heading": "Changelog",
        "changelog_loading": "Loading…",
        "changelog_error": "Could not read Changelog.md.",
        "options_title": "Options",
        "opt_startup_label": "Start with Windows",
        "opt_startup_desc": "Opens the app when you turn on the PC",
        "opt_start_min_label": "Start Minimized",
        "opt_start_min_desc": "Opens straight to the tray, without showing the window",
        "opt_auto_shield_label": "Start OniXProtect on launch",
        "opt_auto_shield_desc": "Turns ShielD on automatically",
        "opt_auto_watcher_label": "Start WatCher on launch",
        "opt_auto_watcher_desc": "Turns WatCher on automatically when the app starts.",
        "opt_confirm_exit_label": "Confirm on exit",
        "opt_confirm_exit_desc": "Asks for confirmation before closing the app via tray \"Exit\"",
        "opt_autokill_label": "Auto-terminate processes",
        "opt_autokill_desc": "⚠ Kills the process if the WatCher confirms a Discord webhook connection (most reliable signal). False positive risk.",
        "opt_continuous_label": "Continuous mode",
        "opt_continuous_desc": "Off (default): the WatCher watches the whole session, but only evaluates and logs at the end -- alerts and auto-response only fire once the session ends. On: evaluates and logs every 30s during the session, reacting in real time.",
        "opt_save_report_label": "Save session report",
        "opt_save_report_desc": "When the WatCher stops (by the configured duration or the Stop button), saves a session report to Data\\Docs (.md) + a .png table of the most suspicious processes to Data\\Reports.",
        "opt_report_summary_label": "Report: include summary",
        "opt_report_summary_desc": "Session counts (processes observed, alerts, auto-terminated, windows evaluated).",
        "opt_report_top_label": "Report: include top table",
        "opt_report_top_desc": "Table of the most suspicious processes (.md and .png). Without this, the report only has the summary.",
        "opt_report_only_alerts_label": "Report: only if there were alerts",
        "opt_report_only_alerts_desc": "Doesn't save a report for sessions with no alerts at all (avoids empty/low-value files).",
        "opt_report_details_label": "Report: include PID and path",
        "opt_report_details_desc": "Adds the PID and executable path to the top table (useful to pin down exactly which process).",
        "opt_report_all_reasons_label": "Report: all reasons",
        "opt_report_all_reasons_desc": "Shows every distinct reason observed during the session, instead of just the last one.",
        "opt_tray_ignore_watcher_label": "Ignore in tray icon",
        "opt_tray_ignore_watcher_desc": "The WatCher's state no longer affects the icon color -- it only reflects ShielD (green when on, red when off).",
        "opt_save_everything_label": "Report: save everything",
        "opt_save_everything_desc": "Ignores the options below -- always saves the full report (summary, top table, PID/path, all reasons), even with no alerts.",
        "opt_theme_label": "Theme",
        "opt_theme_desc": "Choose the app's colors",
        "opt_lang_label": "Language",
        "opt_lang_desc": "Choose the app's language",
        "sys_auto_iniciando": "Auto-starting ShielD...",
        "sys_terminal_limpo": "Terminal cleared.",
        "sys_gui_iniciada": "OniXProtect v1.0 — GUI started.",
        "sys_reiniciar_intervalo": "Applying new session duration — restarting the WatCher...",
        "sys_reiniciar_definicao": "Applying new setting — restarting the WatCher...",
        "sys_reiniciar_modo": "Applying new mode — restarting the WatCher...",
        "sys_shield_iniciado": "ShielD started.",
        "sys_shield_parado": "ShielD stopped.",
        "sys_shield_crash": "ShielD crash: {err}",
        "sys_watcher_iniciado": "WatCher started ({s}s).",
        "sys_watcher_parado": "WatCher stopped.",
        "sys_watcher_crash": "WatCher crash: {err}",
        "sys_erro": "Error: {err}",
        "sys_bloqueio_ativado": "Hard lockdown enabled.",
        "sys_bloqueio_removido": "Hard lockdown removed.",
        "sys_bloqueio_falha_ativar": "Failed to enable hard lockdown: {err}",
        "sys_bloqueio_falha_remover": "Failed to remove hard lockdown: {err}",
        "sys_bloqueio_erro": "Hard lockdown error: {err}",
        "mock_shield_subtitle": "ShielD (OniXProtect Project)",
        "mock_shield_active": "ShielD active — 3 paths",
        "mock_watcher_subtitle": "Process WatCher (OniXProtect Project)",
        "mock_watcher_window": "Session duration: 60.0s",
        "lvl_alert": "ALERT",
        "lvl_warn": "WARNING",
        "txt_suspect_label": "Suspect",
        "card_hardware": "PC Specs",
        "hw_user": "User",
        "hw_windows": "Operating System",
        "hw_cpu": "CPU",
        "hw_cores": "Cores",
        "hw_ram": "RAM",
        "hw_gpu": "GPU",
        "hw_vram_total": "VRAM",
        "card_stats": "SYSTEM",
        "stats_cpu": "CPU",
        "stats_ram": "RAM",
        "stats_gpu": "GPU",
        "stats_vram": "VRAM",
        "stats_down": "Download",
        "stats_up": "Upload",
        "stats_unavailable": "Unavailable",
        "chart_max": "Max.",
        "chart_min": "Min.",
        "chart_avg": "Avg.",
        "chart_transparent_label": "Transparent background",
        "upd_title": "Updates",
        "upd_installed": "Installed version",
        "upd_available_lbl": "Available version",
        "upd_check_btn": "Check for updates",
        "upd_checking": "Checking...",
        "upd_error": "Error checking: {err}",
        "upd_latest": "You already have the latest version.",
        "upd_available": "Version {ver} available.",
        "upd_download_btn": "Download and update",
        "upd_open_page_btn": "Open release page",
        "upd_confirm": "This will download the update and restart the app automatically. Continue?",
        "upd_downloading": "Downloading and applying the update...",
        "upd_restarting": "Updated — restarting the app...",
        "upd_autocheck_label": "Check on startup",
        "upd_autocheck_desc": "Automatically checks for a newer version every time the app starts.",
        "upd_manager_btn": "Update Manager",
        "upd_manager_heading": "Update Manager",
        "upd_col_name": "Name",
        "upd_col_type": "Type",
        "upd_col_installed": "Installed",
        "upd_col_available": "Available",
        "upd_col_size": "Size",
        "upd_type_app": "Application",
        "upd_selected_count": "1 update selected",
        "upd_selected_count_suffix_one": " update selected",
        "upd_selected_count_suffix_many": " updates selected",
        "upd_total_size": "Total size:",
        "upd_downloading_lbl": "Downloading:",
        "upd_actions_heading": "Actions",
        "upd_options_heading": "Options",
        "upd_info_heading": "Information",
        "upd_last_check": "Last check:",
        "upd_details_heading": "Details",
        "upd_details_placeholder": "Select an update to see its description.",
        "cli_onixprotect_title": "OniXProtect",
        "cli_onixprotect_subtitle": "(watchdog mode — no Admin)",
        "cli_onixprotect_active": "OniXProtect active — {n} paths",
        "cli_onixprotect_stopping": "OniXProtect stopping...",
        "cli_watcher_title": "Process WatCher (OniXProtect Project)",
        "cli_watcher_started": "WatCher started — watchdog mode",
        "cli_watcher_window": "Observation window: {s}s (evaluates behavior at the end of each window)",
        "cli_watcher_resolution": "Observation resolution: {s}s (fixed)",
        "cli_watcher_monitoring": "Monitoring: processes + Windows services + Discord webhooks",
        "cli_watcher_autokill_active": "Active response (terminate process on webhook signal): ON",
        "cli_watcher_autokill_off": "Active response (terminate process on webhook signal): off",
        "cli_logs_label": "Logs",
    },
}

def ensure_default_langs():
    """Cria LangPt.ini / LangEn.ini em Data\\Lang se ainda nao existirem.
    Se ja existirem (ex.: de uma versao anterior do rebrand OniXProtect/WatCher),
    faz MERGE: acrescenta chaves novas que ainda nao existam no ficheiro
    (ex.: card_watcher, watcher_terminal_title), sem tocar em nenhuma chave
    que ja la esteja -- para nao apagar personalizacoes feitas a mao."""
    for lang in LANGS:
        f = LANG_DIR / f"{lang['file']}.ini"
        defaults = DEFAULT_LANG_STRINGS[lang["code"]]
        try:
            cp = configparser.ConfigParser()
            if f.exists():
                cp.read(f, encoding="utf-8")
            if not cp.has_section("Strings"):
                cp["Strings"] = {}
            added = 0
            for key, value in defaults.items():
                if key not in cp["Strings"]:
                    cp["Strings"][key] = value
                    added += 1
            if added or not f.exists():
                with open(f, "w", encoding="utf-8") as fh:
                    cp.write(fh)
                if added:
                    print(f"[LANG] {f.name}: {added} chave(s) nova(s) adicionada(s)", flush=True)
        except Exception as e:
            print(f"[LANG] Erro a criar/atualizar {f}: {e}", flush=True)

def load_lang(code: str) -> dict:
    lang = next((l for l in LANGS if l["code"] == code), LANGS[0])
    f = LANG_DIR / f"{lang['file']}.ini"
    cp = configparser.ConfigParser()
    try:
        if f.exists():
            cp.read(f, encoding="utf-8")
    except Exception: pass
    if cp.has_section("Strings"):
        return dict(cp["Strings"])
    return DEFAULT_LANG_STRINGS.get(code, DEFAULT_LANG_STRINGS["pt"])

def _gt(key: str, **kwargs) -> str:
    """Traduz uma mensagem de sistema (output_queue) conforme o idioma atual
    das definicoes. Nunca rebenta por falta de chave -- cai na propria key."""
    try:
        dic = load_lang(settings.get("language", "pt"))
        s = dic.get(key, key)
        return s.format(**kwargs) if kwargs else s
    except Exception:
        return key

ensure_default_theme()
ensure_default_langs()

TRAY_I18N = {
    "pt": {
        "menu_show_hide": "Mostrar/Ocultar",
        "menu_shield_on": "OniXProtect: Ligado",
        "menu_shield_off": "OniXProtect: Parado",
        "menu_watcher_on": "WatCher: Ligado",
        "menu_watcher_off": "WatCher: Parado",
        "menu_exit": "Sair",
        "confirm_exit_title": "OniXProtect — Sair",
        "confirm_exit_text": "Tens a certeza que queres sair do OniXProtect?\nO OniXProtect e o WatCher vao parar de proteger o sistema.",
        "confirm_exit_lockdown_title": "OniXProtect — ATENCAO: Bloqueio Hard ativo",
        "confirm_exit_lockdown_text": "O Bloqueio Hard (ACL) esta ATIVO.\n\nSe saires agora, o bloqueio continua ativo mesmo com a app fechada — o Discord vai continuar sem conseguir ler os proprios tokens ate voltares a abrir a app e desligares o Bloqueio Hard.\n\nQueres mesmo sair na mesma?",
        "already_running_title": "OniXProtect",
        "already_running_text": "OniXProtect já está a correr.\nVerifica o icon na barra de tarefas.",
    },
    "en": {
        "menu_show_hide": "Show/Hide",
        "menu_shield_on": "OniXProtect: On",
        "menu_shield_off": "OniXProtect: Off",
        "menu_watcher_on": "WatCher: On",
        "menu_watcher_off": "WatCher: Off",
        "menu_exit": "Exit",
        "confirm_exit_title": "OniXProtect — Exit",
        "confirm_exit_text": "Are you sure you want to exit OniXProtect?\nThe OniXProtect and WatCher will stop protecting the system.",
        "confirm_exit_lockdown_title": "OniXProtect — WARNING: Hard Lockdown active",
        "confirm_exit_lockdown_text": "Hard Lockdown (ACL) is ACTIVE.\n\nIf you exit now, the lockdown stays active even with the app closed — Discord will keep being unable to read its own tokens until you reopen the app and turn Hard Lockdown off.\n\nDo you still want to exit?",
        "already_running_title": "OniXProtect",
        "already_running_text": "OniXProtect is already running.\nCheck the icon in the taskbar.",
    },
}

def _t(key: str) -> str:
    lang = settings.get("language", "pt")
    d = TRAY_I18N.get(lang, TRAY_I18N["pt"])
    return d.get(key, TRAY_I18N["pt"].get(key, key))



# ============================================================
# HARDWARE DETECTION (estilo BenchMind)
# ============================================================
def get_recent_alerts(limit: int = 50) -> list:
    """Le os alertas mais recentes de ambos os logs JSON (OniXProtect + WatCher) do dia
    de hoje, combinados e ordenados por timestamp (mais recente primeiro)."""
    today = datetime.now().strftime("%Y-%m-%d")
    files = [
        ("shield", LOG_DIR / f"blocked_{today}.log"),
        ("watcher", LOG_DIR / f"watcher_alerts_{today}.log"),
    ]
    alerts = []
    for source, f in files:
        if not f.exists():
            continue
        try:
            with open(f, "r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        entry = json.loads(line)
                        entry["source"] = source
                        alerts.append(entry)
                    except Exception:
                        pass
        except Exception:
            pass
    alerts.sort(key=lambda e: e.get("timestamp", ""), reverse=True)
    return alerts[:limit]


# ============================================================
# PROCESS MANAGER
# ============================================================
class ProcessManager:
    def __init__(self):
        self.shield_proc = None
        self.watcher_proc = None
        self.output_queue = queue.Queue()
        self._stop = {"shield": threading.Event(), "watcher": threading.Event()}

    def _read(self, proc, name, stop):
        try:
            for line in iter(proc.stdout.readline, ""):
                if stop.is_set(): break
                line = line.rstrip()
                if line:
                    self.output_queue.put({"source": name, "text": line, "time": datetime.now().strftime("%H:%M:%S")})
        except: pass
        finally:
            if name == "WATCH" and not stop.is_set():
                # O processo acabou sozinho (auto-stop no fim da sessao), sem
                # passar por stop_watcher() -- atualizar tray/estado na mesma.
                self.watcher_proc = None
                _refresh_tray()
                _apply_tray_icon()
                save_state()

    def _kill_orphans(self, script_name):
        """Mata processos orphans do mesmo script."""
        import subprocess as sp
        # Congelado: os modulos sao .exe proprios (onefile = bootloader +
        # filho; matar o pai deixa o filho orfao) — taskkill por imagem com
        # /T mata a arvore toda e dispensa wmic. Em dev, correm sob
        # python/pythonw: mantem a procura por command line.
        if FROZEN:
            try:
                sp.run(["taskkill", "/IM", f"{script_name}.exe", "/T", "/F"],
                       capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
            except Exception: pass
            return
        try:
            out = sp.check_output(f'wmic process where "name=\'python.exe\' or name=\'pythonw.exe\'" get ProcessId,CommandLine', shell=True, text=True, timeout=5)
            for line in out.strip().split('\n'):
                if script_name in line:
                    try:
                        pid = int(line.strip().split()[-1])
                        if pid != os.getpid():
                            os.kill(pid, 9)
                    except: pass
        except: pass

    def _plugin_exe(self, plugin_name: str, exe_file: str) -> Path:
        """Caminho do executavel embutido num plugin.

        Congelado: Data\\Plugins\\<nome>\\<exe> ao lado do OniXProtect.exe
        (passa a fazer parte do plugin — distribuivel como pasta unica).
        Dev: o .py do modulo dentro da pasta do plugin.
        """
        if FROZEN:
            return PLUGINS_DIR / plugin_name / exe_file
        return PLUGINS_DIR / plugin_name / Path(exe_file).with_suffix(".py").name

    def start_shield(self):
        if self.shield_proc and self.shield_proc.poll() is None: return False
        self._kill_orphans("shield")  # mata orphans primeiro
        self._stop["shield"].clear()
        try:
            self.shield_proc = subprocess.Popen(
                [*spawn_cmd(self._plugin_exe("shield", "shield.exe")), "--lang", settings.get("language", "pt"),
                 "--app-dir", str(ONIXPROTECT_DIR)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, bufsize=1, cwd=str(ONIXPROTECT_DIR), env=child_env(),
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            time.sleep(0.1)
            if self.shield_proc.poll() is not None:
                _, err = self.shield_proc.communicate()
                self.output_queue.put({"source": "ERROR", "text": _gt("sys_shield_crash", err=err[:200]), "time": datetime.now().strftime("%H:%M:%S")})
                self.shield_proc = None; return False
            threading.Thread(target=self._read, args=(self.shield_proc, "ONIXPROTECT", self._stop["shield"]), daemon=True).start()
            self.output_queue.put({"source": "SYSTEM", "text": _gt("sys_shield_iniciado"), "time": datetime.now().strftime("%H:%M:%S")})
            _refresh_tray()
            _apply_tray_icon()
            save_state()
            return True
        except Exception as e:
            self.output_queue.put({"source": "ERROR", "text": _gt("sys_erro", err=e), "time": datetime.now().strftime("%H:%M:%S")})
            return False

    def stop_shield(self):
        if not self.shield_proc or self.shield_proc.poll() is not None: return
        self._stop["shield"].set()
        try: self.shield_proc.terminate(); self.shield_proc.wait(timeout=5)
        except: self.shield_proc.kill()
        self.shield_proc = None
        if FROZEN: self._kill_orphans("shield")  # onefile: apanha o filho que ficar orfao
        self.output_queue.put({"source": "SYSTEM", "text": _gt("sys_shield_parado"), "time": datetime.now().strftime("%H:%M:%S")})
        # Se o Bloqueio Hard (ACL) estiver ativo, o ShielD deixou de vigiar os
        # ficheiros -- nao faz sentido manter o Discord bloqueado sem ninguem
        # a monitorizar. Remove o bloqueio automaticamente.
        if state_cfg.get("lockdown_active", False):
            self.set_lockdown(False)
        _refresh_tray()
        _apply_tray_icon()
        save_state()

    def start_watcher(self, interval_sec=None):
        if self.watcher_proc and self.watcher_proc.poll() is None: return False
        self._kill_orphans("watcher")
        self._stop["watcher"].clear()
        try:
            if interval_sec is None:
                interval_sec = state_cfg.get("watcher_interval", 60)
            autokill = "1" if settings.get("watcher_autokill", False) else "0"
            save_everything = settings.get("report_save_everything", False)
            if save_everything:
                # "Gravar tudo" forca tudo -- resumo, tabela top, detalhes,
                # todos os motivos, e tambem desliga o "so se houver alertas"
                # (grava sempre, mesmo sem alertas). Coerente com o estado
                # visual: todos estes toggles ficam desativados na UI quando
                # "gravar tudo" esta ligado.
                save_report = report_summary = report_top = report_details = report_all_reasons = "1"
                report_only_alerts = "0"
            else:
                save_report = "1" if settings.get("watcher_save_report", True) else "0"
                report_summary = "1" if settings.get("report_include_summary", True) else "0"
                report_top = "1" if settings.get("report_include_top", True) else "0"
                report_only_alerts = "1" if settings.get("report_only_if_alerts", False) else "0"
                report_details = "1" if settings.get("report_include_details", False) else "0"
                report_all_reasons = "1" if settings.get("report_all_reasons", False) else "0"
            cmd = [*spawn_cmd(WATCHER_SCRIPT), "--interval", str(interval_sec), "--autokill", autokill,
                   "--save-report", save_report, "--report-summary", report_summary,
                   "--report-top", report_top, "--report-only-alerts", report_only_alerts,
                   "--report-details", report_details, "--report-all-reasons", report_all_reasons,
                   "--lang", settings.get("language", "pt"),
                   "--app-dir", str(ONIXPROTECT_DIR)]
            if settings.get("watcher_continuous", False):
                cmd.append("--continuous")
            # Grupo de processo proprio + consola propria (escondida) -- e
            # preciso MESMO ter consola para o CTRL_BREAK (paragem graciosa)
            # conseguir ser entregue. CREATE_NO_WINDOW nao da consola nenhuma
            # ao processo, por isso o CTRL_BREAK nunca chegava a ser recebido
            # e o WatCher acabava sempre morto a direito (sem gravar relatorio).
            creationflags = 0
            startupinfo = None
            if os.name == "nt":
                creationflags = subprocess.CREATE_NEW_CONSOLE | subprocess.CREATE_NEW_PROCESS_GROUP
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                startupinfo.wShowWindow = 0  # SW_HIDE
            self.watcher_proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1, cwd=str(ONIXPROTECT_DIR),
                creationflags=creationflags, startupinfo=startupinfo, env=child_env())
            time.sleep(0.1)
            if self.watcher_proc.poll() is not None:
                _, err = self.watcher_proc.communicate()
                self.output_queue.put({"source": "ERROR", "text": _gt("sys_watcher_crash", err=err[:200]), "time": datetime.now().strftime("%H:%M:%S")})
                self.watcher_proc = None; return False
            threading.Thread(target=self._read, args=(self.watcher_proc, "WATCH", self._stop["watcher"]), daemon=True).start()
            self.output_queue.put({"source": "SYSTEM", "text": _gt("sys_watcher_iniciado", s=interval_sec), "time": datetime.now().strftime("%H:%M:%S")})
            _refresh_tray()
            _apply_tray_icon()
            save_state()
            return True
        except Exception as e:
            self.output_queue.put({"source": "ERROR", "text": _gt("sys_erro", err=e), "time": datetime.now().strftime("%H:%M:%S")})
            return False

    def stop_watcher(self):
        if not self.watcher_proc or self.watcher_proc.poll() is not None: return
        self._stop["watcher"].set()
        # Paragem graciosa: dois mecanismos em paralelo -- o sinal CTRL_BREAK
        # (rapido, mas pode falhar por particularidades do Windows/antivirus)
        # e um ficheiro-sinalizador que o WatCher verifica a cada ciclo (mais
        # lento, no maximo FAST_POLL de atraso, mas nao depende do SO entregar
        # sinal nenhum). Da tempo ao WatCher escrever o relatorio da sessao
        # antes de sair -- so forcamos o fim se nao responder a tempo.
        stop_flag = ONIXPROTECT_DIR / "Data" / ".watcher_stop_request"
        try:
            stop_flag.parent.mkdir(parents=True, exist_ok=True)
            stop_flag.write_text("stop", encoding="utf-8")
        except Exception:
            pass
        try:
            if os.name == "nt" and hasattr(signal, "CTRL_BREAK_EVENT"):
                self.watcher_proc.send_signal(signal.CTRL_BREAK_EVENT)
            self.watcher_proc.wait(timeout=10)
        except Exception:
            try: self.watcher_proc.terminate(); self.watcher_proc.wait(timeout=5)
            except Exception:
                try: self.watcher_proc.kill()
                except Exception: pass
        finally:
            try: stop_flag.unlink(missing_ok=True)
            except Exception: pass
        self.watcher_proc = None
        if FROZEN: self._kill_orphans("watcher")  # onefile: apanha o filho que ficar orfao
        self.output_queue.put({"source": "SYSTEM", "text": _gt("sys_watcher_parado"), "time": datetime.now().strftime("%H:%M:%S")})
        _refresh_tray()
        _apply_tray_icon()
        save_state()

    def is_shield_running(self): return self.shield_proc is not None and self.shield_proc.poll() is None
    def is_watcher_running(self): return self.watcher_proc is not None and self.watcher_proc.poll() is None

    def shutdown(self): self.stop_shield(); self.stop_watcher()

    def set_lockdown(self, enable: bool) -> tuple[bool, str]:
        """Corre 'shield.py --deny' ou '--remove-deny' (bloqueio hard via ACLs).
        E uma acao pontual (nao um processo continuo) -- corre e termina."""
        arg = "--deny" if enable else "--remove-deny"
        try:
            result = subprocess.run(
                [*spawn_cmd(ONIXPROTECT_SCRIPT), arg, "--app-dir", str(ONIXPROTECT_DIR)],
                capture_output=True, text=True, timeout=30, cwd=str(ONIXPROTECT_DIR), env=child_env(),
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            ok = result.returncode == 0
            output = (result.stdout or "") + (result.stderr or "")
            if ok:
                text = _gt("sys_bloqueio_ativado") if enable else _gt("sys_bloqueio_removido")
            else:
                key = "sys_bloqueio_falha_ativar" if enable else "sys_bloqueio_falha_remover"
                text = _gt(key, err=output[:200])
            self.output_queue.put({
                "source": "SYSTEM" if ok else "ERROR",
                "text": text,
                "time": datetime.now().strftime("%H:%M:%S")
            })
            if ok:
                state_cfg["lockdown_active"] = enable
                save_config(state=state_cfg)
            return ok, output
        except Exception as e:
            self.output_queue.put({"source": "ERROR", "text": _gt("sys_bloqueio_erro", err=e), "time": datetime.now().strftime("%H:%M:%S")})
            return False, str(e)

pm = ProcessManager()
plugins.set_context({"pm": pm, "state_cfg": state_cfg, "settings": settings})

# ============================================================
# HTML + CSS + JS
# ============================================================
HTML = r"""<!DOCTYPE html><html lang="pt"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>OniXProtect</title>
<style>
html{--bg:#0d1117;--bg2:#161b22;--bg3:#21262d;--fg:#c9d1d9;--fg2:#8b949e;--accent:#3fb950;--accent-hover:#2ea043;--danger:#da3633;--danger-hover:#b62324;--warn:#d2991d;--blue:#58a6ff;--border:#30363d;--radius:8px;--font:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif;--mono:'Cascadia Code','Consolas','Fira Code',monospace}
*{margin:0;padding:0;box-sizing:border-box}
body{background:var(--bg);color:var(--fg);font-family:var(--font);height:100vh;display:flex;flex-direction:column;overflow:hidden;user-select:none}
.header{background:var(--bg2);border-bottom:1px solid var(--border);padding:8px 16px;display:flex;align-items:center;gap:10px;flex-shrink:0}
.header .icon{font-size:22px}
.header h1{font-size:16px;font-weight:600;color:var(--fg);flex:1}
.header .ver{font-size:11px;color:var(--fg2)}
.header .settings-btn{background:transparent;border:none;color:var(--fg2);font-size:20px;cursor:pointer;padding:4px 8px;border-radius:6px;transition:all .15s;line-height:1}
.header .settings-btn:hover{background:var(--border);color:var(--fg)}
.header .win-close-btn{background:transparent;border:none;color:var(--fg2);font-size:22px;cursor:pointer;padding:2px 10px;border-radius:6px;transition:all .15s;line-height:1}
.header .win-close-btn:hover{background:var(--danger);color:#fff}
.resize-edge{position:fixed;z-index:9999}
.resize-edge.resize-n{top:0;left:6px;right:6px;height:4px;cursor:ns-resize}
.resize-edge.resize-s{bottom:0;left:6px;right:6px;height:4px;cursor:ns-resize}
.resize-edge.resize-e{top:6px;right:0;bottom:6px;width:4px;cursor:ew-resize}
.resize-edge.resize-w{top:6px;left:0;bottom:6px;width:4px;cursor:ew-resize}
.resize-edge.resize-ne{top:0;right:0;width:10px;height:10px;cursor:nesw-resize}
.resize-edge.resize-nw{top:0;left:0;width:10px;height:10px;cursor:nwse-resize}
.resize-edge.resize-se{bottom:0;right:0;width:10px;height:10px;cursor:nwse-resize}
.resize-edge.resize-sw{bottom:0;left:0;width:10px;height:10px;cursor:nesw-resize}
.main{display:flex;flex:1;overflow:hidden}
.sidebar{width:260px;background:var(--bg2);border-right:1px solid var(--border);padding:12px;display:flex;flex-direction:column;gap:10px;flex-shrink:0;overflow-y:auto}
.card{background:var(--bg3);border:1px solid var(--border);border-radius:var(--radius);padding:12px}
.card-title{display:flex;align-items:center;font-size:12px;font-weight:600;color:var(--fg2);text-transform:uppercase;letter-spacing:.5px;margin-bottom:8px}
.card-row{display:flex;align-items:center;justify-content:space-between;margin-bottom:6px}
.hw-row{display:flex;flex-direction:column;gap:1px;margin-bottom:7px;font-size:11px}
.hw-key{color:var(--fg2)}
.hw-val{color:var(--fg);font-weight:bold;word-break:break-word;white-space:normal}
.hw-row-icon{display:flex;flex-direction:row;align-items:center;gap:10px;margin-bottom:9px}
.hw-icon{flex-shrink:0;width:26px;height:26px}
.hw-row-text{display:flex;flex-direction:column;gap:1px;min-width:0;font-size:11px}
.hw-val-live{color:var(--accent);font-weight:bold;font-size:10px}
.hw-val-live:not(:empty)::before{content:"· "}
.chart-wrap{margin-top:8px}
.chart-legend{display:flex;flex-wrap:wrap;gap:8px;font-size:9px;color:var(--fg2);margin-bottom:4px}
.chart-legend i{display:inline-block;width:8px;height:8px;border-radius:2px;margin-right:3px;vertical-align:middle}
.usage-chart{width:100%;height:50px;background:var(--bg);border:1px solid var(--border);border-radius:4px;display:block}
.usage-chart.transparent-bg{background:transparent}
.chart-stats{font-size:9px;color:var(--fg2);margin-top:3px;display:flex;justify-content:space-between}
.status{display:flex;align-items:center;gap:6px;font-size:13px;font-weight:600}
.status .dot{width:9px;height:9px;border-radius:50%}
.status.on .dot{background:var(--accent);box-shadow:0 0 7px var(--accent)}
.status.on{color:var(--accent)}
.status.off .dot{background:var(--danger)}
.status.off{color:var(--danger)}
.btn{border:none;border-radius:6px;padding:7px 14px;font-size:12px;font-weight:600;cursor:pointer;transition:all .15s;font-family:var(--font);flex:1}
.btn:active{transform:scale(.97)}
.btn-on{background:var(--accent);color:#000}
.btn-on:hover:not(:disabled){background:var(--accent-hover)}
.btn-off{background:var(--danger);color:#fff}
.btn-off:hover:not(:disabled){background:var(--danger-hover)}
.btn-secondary{background:var(--border);color:var(--fg);width:100%;text-align:center}
.btn-secondary:hover{filter:brightness(0.9)}
.btn:disabled{opacity:.35;cursor:not-allowed}
.btn-group{display:flex;gap:6px}
.select-wrap{position:relative}
.select-wrap select{width:100%;background:var(--bg);color:var(--fg);border:1px solid var(--border);border-radius:6px;padding:7px 10px;font-size:12px;font-family:var(--font);cursor:pointer;appearance:none}
.select-wrap::after{content:'▾';position:absolute;right:8px;top:50%;transform:translateY(-50%);color:var(--fg2);pointer-events:none;font-size:11px}
.flag-dropdown{position:relative;width:140px}
.flag-dropdown-btn{width:100%;display:flex;align-items:center;gap:6px;background:var(--bg);color:var(--fg);border:1px solid var(--border);border-radius:6px;padding:6px 10px;font-size:12px;font-family:var(--font);cursor:pointer}
.flag-dropdown-btn:hover{border-color:var(--fg2)}
.flag-dropdown-btn span:nth-child(2){flex:1;text-align:left}
.flag-dropdown-arrow{color:var(--fg2);font-size:10px}
.flag-dropdown-list{display:none;position:absolute;top:calc(100% + 4px);left:0;right:0;background:var(--bg2);border:1px solid var(--border);border-radius:6px;box-shadow:0 8px 24px var(--shadow-color,rgba(0,0,0,.4));z-index:10;overflow:hidden}
.flag-dropdown-list.show{display:block}
.flag-dropdown-item{display:flex;align-items:center;gap:6px;padding:7px 10px;font-size:12px;cursor:pointer}
.flag-dropdown-item:hover{background:var(--border)}
.flag-dropdown-item svg,.flag-dropdown-btn svg{border-radius:2px;flex-shrink:0}
.terminals-col{flex:1;display:flex;flex-direction:column;overflow:hidden;min-height:0}
.terminal-wrap{flex:1 1 auto;min-height:60px;display:flex;flex-direction:column;background:var(--term-bg,var(--bg));overflow:hidden;position:relative}
.resize-handle{height:6px;flex-shrink:0;cursor:row-resize;background:var(--border);position:relative;transition:background .15s}
.resize-handle:hover,.resize-handle.dragging{background:var(--accent)}
.resize-handle::after{content:'';position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:36px;height:3px;border-radius:2px;background:var(--fg2);opacity:.6;pointer-events:none}
.term-clear-btn{position:absolute;top:6px;right:10px;z-index:2;background:transparent;border:none;color:var(--fg2);font-size:13px;cursor:pointer;padding:4px 6px;border-radius:6px;opacity:.5;transition:opacity .15s,background .15s}
.term-clear-btn:hover{opacity:1;background:var(--border);color:var(--fg)}
.terminal{flex:1;overflow-y:auto;overflow-x:auto;padding:8px 14px;font-family:var(--mono);font-size:11px;line-height:1.6;white-space:pre;word-break:normal;user-select:text;cursor:text}
.mini-terminal{flex:0 0 70px;min-height:70px}
.mini-terminal .terminal{padding:6px 14px}
.terminal .line{display:block}
.terminal .time{color:var(--term-time,#484f58)}
.terminal .info{color:var(--blue)}
.terminal .ok{color:var(--accent)}
.terminal .alert{color:var(--danger)}
.terminal .warn{color:var(--warn)}
.terminal .shield{color:var(--term-shield,#79c0ff)}
.terminal .detect{color:var(--term-detect,#d2a8ff)}
.terminal::-webkit-scrollbar{width:5px;height:5px}
.terminal::-webkit-scrollbar-track{background:transparent}
.terminal::-webkit-scrollbar-thumb{background:var(--border);border-radius:3px}
.terminal::-webkit-scrollbar-corner{background:transparent}
/* Cursor de mao sobre as scrollbars (toda a app): o polegar agarra-se, a mao
   fecha durante o arrasto. Regra global — as regras por elemento acima mantem
   o tamanho e a cor que ja tinham. */
::-webkit-scrollbar{cursor:grab}
::-webkit-scrollbar-thumb:active{cursor:grabbing}
.logo{font-family:var(--mono);font-size:11px;color:var(--accent);padding:10px 14px 6px;margin:0 auto;flex-shrink:0;line-height:1.2;user-select:text;white-space:pre;text-align:center;width:100%}
.logo .dim{color:var(--fg2)}

/* ===== SETTINGS MODAL ===== */
.modal-overlay{display:none;position:fixed;top:0;left:0;width:100%;height:100%;background:var(--overlay,rgba(0,0,0,.7));z-index:999;justify-content:center;align-items:center}
.modal-overlay.show{display:flex}
.changelog-memo{width:100%;height:360px;resize:none;background:var(--bg);color:var(--fg);border:1px solid var(--border);border-radius:6px;padding:10px;font-family:var(--mono);font-size:11px;line-height:1.5;white-space:pre-wrap}
.changelog-memo:focus{outline:none;border-color:var(--blue)}
.modal{background:var(--bg2);border:1px solid var(--border);border-radius:12px;padding:24px;width:440px;max-height:80vh;display:flex;flex-direction:column;box-shadow:0 20px 60px var(--shadow-color,rgba(0,0,0,.5));position:relative}
.modal.small-modal{width:280px;padding:18px}
.modal.update-mgr-modal{width:min(820px,92vw);max-height:85vh}
.btn-primary{background:var(--blue);color:#fff}
.btn-primary:hover{opacity:.9}
.upd-mgr-body{display:flex;gap:18px;flex:1;min-height:0;overflow:hidden}
.upd-mgr-main{flex:1;min-width:0;display:flex;flex-direction:column;overflow-y:auto}
.upd-mgr-table{width:100%;border-collapse:collapse;font-size:12px}
.upd-mgr-table th{text-align:left;color:var(--fg2);font-weight:600;padding:8px 6px;border-bottom:1px solid var(--border);position:sticky;top:0;background:var(--bg2)}
.upd-mgr-table td{padding:9px 6px;border-bottom:1px solid var(--border);color:var(--fg)}
.upd-mgr-icon{font-size:15px}
.upd-mgr-footer-row{display:flex;justify-content:space-between;align-items:center;font-size:11px;color:var(--fg2);padding:10px 6px 0}
.upd-mgr-side{width:230px;flex-shrink:0;border-left:1px solid var(--border);padding-left:16px;overflow-y:auto}
.upd-mgr-side-title{font-size:11px;font-weight:600;color:var(--fg2);text-transform:uppercase;letter-spacing:.5px;margin-bottom:8px}
.upd-mgr-info-row{display:flex;justify-content:space-between;font-size:11px;color:var(--fg2);margin-bottom:4px}
.upd-mgr-info-row span:last-child{color:var(--fg);font-weight:600}
.upd-mgr-details{font-size:11px;color:var(--fg2);background:var(--bg3);border-radius:6px;padding:10px;min-height:60px}
.upd-progress-label{font-size:11px;color:var(--fg2);margin-bottom:6px}
.upd-progress-bar-wrap{width:100%;height:8px;background:var(--bg3);border-radius:4px;overflow:hidden}
.upd-progress-bar{height:100%;width:0%;background:var(--blue);transition:width .2s}
.upd-progress-status{font-size:10px;color:var(--fg2);margin-top:6px}
.module-settings-btn{background:none;border:none;color:var(--fg2);cursor:pointer;font-size:13px;margin-left:auto;padding:3px 5px;border-radius:5px;transition:background .15s,color .15s,transform .1s}
.module-settings-btn:hover{color:var(--fg);background:var(--bg3)}
.module-settings-btn:active{transform:scale(0.88);background:var(--border)}
.modal h2{font-size:18px;margin-bottom:16px;color:var(--fg);flex-shrink:0}
.modal .setting-row{display:flex;align-items:center;justify-content:space-between;padding:10px 0;border-bottom:1px solid var(--border)}
.modal .setting-row.row-disabled{opacity:.4;pointer-events:none}
.modal .setting-row:last-child{border-bottom:none}
.modal .setting-label{font-size:13px;color:var(--fg)}
.modal .setting-desc{font-size:11px;color:var(--fg2);margin-top:2px}
.modal .info-desc{font-size:11px;color:var(--fg2);margin-bottom:8px;line-height:1.5}
.info-grid{display:grid;grid-template-columns:1fr 1fr;gap:2px 12px;margin-top:4px}
.info-pair{display:flex;gap:8px;font-size:11px;padding:2px 0}
.info-pair .key{color:var(--fg2);white-space:nowrap}
.info-pair .val{color:var(--fg);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.modal-close{position:absolute;top:10px;right:10px;background:transparent;border:none;color:var(--fg2);font-size:22px;cursor:pointer;width:28px;height:28px;display:flex;align-items:center;justify-content:center;line-height:1;border-radius:6px;z-index:2}
.modal-close:hover{color:var(--fg);background:var(--border)}
.modal-info{flex-shrink:0;margin-bottom:12px}
.modal-scroll{overflow-y:auto;flex:1;min-height:0}
.modal-scroll::-webkit-scrollbar{width:5px}
.modal-scroll::-webkit-scrollbar-track{background:var(--bg)}
.modal-scroll::-webkit-scrollbar-thumb{background:var(--border);border-radius:3px}
.modal-scroll::-webkit-scrollbar-thumb:hover{background:var(--fg2)}
.sidebar::-webkit-scrollbar{width:5px}
.sidebar::-webkit-scrollbar-track{background:transparent}
.sidebar::-webkit-scrollbar-thumb{background:var(--border);border-radius:3px}
.sidebar::-webkit-scrollbar-thumb:hover{background:var(--fg2)}

/* Toggle Switch */
.toggle{position:relative;display:inline-block;width:44px;height:24px;flex-shrink:0}
.toggle input{opacity:0;width:0;height:0}
.toggle .slider{position:absolute;cursor:pointer;top:0;left:0;right:0;bottom:0;background:var(--border);border-radius:24px;transition:.2s}
.toggle .slider::before{content:"";position:absolute;height:18px;width:18px;left:3px;bottom:3px;background:var(--toggle-knob,#fff);border-radius:50%;transition:.2s;box-shadow:0 1px 3px var(--shadow-color,rgba(0,0,0,.4))}
.toggle input:checked+.slider{background:var(--accent)}
.toggle input:checked+.slider::before{transform:translateX(20px)}
.toggle-sm{width:30px;height:16px}
.toggle-sm .slider::before{height:12px;width:12px;left:2px;bottom:2px}
.toggle-sm input:checked+.slider::before{transform:translateX(14px)}
.chart-toggle-row{display:flex;align-items:center;justify-content:space-between;margin-top:8px;font-size:10px;color:var(--fg2)}
</style><style id="theme-override"></style></head><body>
<div class="header pywebview-drag-region">
<span class="icon pywebview-drag-region">&#x1f6e1;&#xfe0f;</span><h1 class="pywebview-drag-region" data-i18n="app_title">OniXProtect</h1><span class="ver pywebview-drag-region">v1.0</span>
<button class="settings-btn" id="settings-btn" onclick="openSettings()" title="Definicoes" data-i18n-title="settings_title_attr">&#x2699;&#xfe0f;</button>
<button class="win-close-btn" id="win-close-btn" onclick="closeAppWindow()" title="Fechar" data-i18n-title="win_close_title_attr">&times;</button>
</div>

<div class="main">
<div class="sidebar">
<!--ONIX_PLUGINS_CARDS-->
</div>

<div class="terminals-col" id="terminals-col">

<!--ONIX_PLUGINS_TERMINALS-->

<div class="resize-handle" id="system-resize-handle"></div>

<div class="terminal-wrap mini-terminal" id="system-terminal-wrap">
<div class="terminal" id="system-terminal"></div>
</div>

</div>
</div>

<!-- SETTINGS MODAL -->
<div class="modal-overlay" id="settings-modal">
<div class="modal">
<button class="modal-close" onclick="closeSettings()">&times;</button>
<h2>&#x2699;&#xfe0f; <span data-i18n="settings_heading">Definicoes</span></h2>

<!-- Sobre (fixo, compacto, 2 colunas) -->
<div class="modal-info">
<div class="card">
<div class="card-title">&#x1f4cb; <span data-i18n="about_title">Sobre</span><button class="module-settings-btn" onclick="openChangelog()" title="Changelog" data-i18n-title="changelog_title_attr">&#x1f4dc;</button></div>
<div class="info-desc" data-i18n="about_desc">OniXProtect — monitorizacao de tokens contra grabbers e malware.</div>
<div class="info-grid">
<div class="info-pair"><span class="key" data-i18n="about_version"> Versao :</span><span class="val">v1.0</span></div>
<div class="info-pair"><span class="key" data-i18n="about_author"> Autor :</span><span class="val">Bruno Esteves</span></div>
<div class="info-pair"><span class="key" data-i18n="about_github"> GitHub :</span><span class="val"><a href="https://github.com/DarkEsteves" target="_blank" style="color:var(--blue)">DarkEsteves</a></span></div>
<div class="info-pair"><span class="key" data-i18n="about_email"> Email :</span><span class="val" style="font-size:10px">JetDrugas@hotmail.com</span></div>
</div>
</div>
</div>

<!-- Opcoes (scroll) -->
<div class="modal-scroll">
<div class="card">
<div class="card-title">&#x1f4cb; <span data-i18n="options_title">Opcoes</span></div>
<div class="setting-row">
<div><div class="setting-label" data-i18n="opt_theme_label">Tema</div><div class="setting-desc" data-i18n="opt_theme_desc">Escolhe as cores da aplicacao</div></div>
<div class="select-wrap" style="width:140px"><select id="opt-theme" onchange="onThemeChange(this.value)"></select></div>
</div>
<div class="setting-row">
<div><div class="setting-label" data-i18n="opt_lang_label">Idioma</div><div class="setting-desc" data-i18n="opt_lang_desc">Escolhe o idioma da aplicacao</div></div>
<div class="flag-dropdown" id="lang-dropdown">
<button type="button" class="flag-dropdown-btn" id="lang-dropdown-btn" onclick="toggleLangDropdown(event)">
<span id="lang-current-flag"></span><span id="lang-current-name"></span><span class="flag-dropdown-arrow">&#9662;</span>
</button>
<div class="flag-dropdown-list" id="lang-dropdown-list"></div>
</div>
</div>
<div class="setting-row">
<div><div class="setting-label" data-i18n="opt_startup_label">Arrancar com Windows</div><div class="setting-desc" data-i18n="opt_startup_desc">Abre a app quando ligas o PC</div></div>
<label class="toggle"><input type="checkbox" id="opt-startup" onchange="toggleSetting('startup',this.checked)"><span class="slider"></span></label>
</div>
<div class="setting-row">
<div><div class="setting-label" data-i18n="opt_start_min_label">Arrancar Minimizado</div><div class="setting-desc" data-i18n="opt_start_min_desc">Abre direto na barra, sem mostrar a janela</div></div>
<label class="toggle"><input type="checkbox" id="opt-start-minimized" onchange="toggleSetting('start_minimized',this.checked)"><span class="slider"></span></label>
</div>
<div class="setting-row">
<div><div class="setting-label" data-i18n="opt_confirm_exit_label">Confirmar ao sair</div><div class="setting-desc" data-i18n="opt_confirm_exit_desc">Pede confirmação antes de encerrar a app pelo "Sair" do tray</div></div>
<label class="toggle"><input type="checkbox" id="opt-confirm-exit" onchange="toggleSetting('confirm_exit',this.checked)"><span class="slider"></span></label>
</div>
</div>
<div class="card"><button class="btn btn-secondary" style="display:block;width:100%" onclick="openLogs()">&#x1f4c1; <span data-i18n="btn_open_logs">Abrir pasta de logs</span></button><button class="btn btn-secondary" style="display:block;width:100%;margin-top:6px" onclick="openReports()">&#x1f4c4; <span data-i18n="btn_open_reports">Abrir pasta de relatórios</span></button></div>
<div class="card">
<button class="btn btn-secondary" style="display:block;width:100%" onclick="openUpdateManager()">&#x2b06;️ <span data-i18n="upd_manager_btn">Gerenciador de Atualizações</span></button>
</div>
</div>
</div>
</div>

<!--ONIX_PLUGINS_MODALS-->


<div class="modal-overlay" id="update-manager-modal">
<div class="modal update-mgr-modal">
<button class="modal-close" onclick="closeUpdateManager()">&times;</button>
<h2 style="font-size:15px;margin-bottom:14px">&#x2b06;&#xfe0f; <span data-i18n="upd_manager_heading">Gerenciador de Atualizações</span></h2>
<div class="upd-mgr-body">
<div class="upd-mgr-main">
<table class="upd-mgr-table">
<thead><tr>
<th style="width:30px"><input type="checkbox" id="upd-row-check" checked onchange="_updSyncSelected()"></th>
<th></th>
<th data-i18n="upd_col_name">Nome</th>
<th data-i18n="upd_col_type">Tipo</th>
<th data-i18n="upd_col_installed">Instalada</th>
<th data-i18n="upd_col_available">Disponível</th>
<th data-i18n="upd_col_size">Tamanho</th>
</tr></thead>
<tbody>
<tr>
<td><input type="checkbox" id="upd-row-check-1" checked onchange="_updSyncSelected()"></td>
<td><span class="upd-mgr-icon">&#x1f6e1;&#xfe0f;</span></td>
<td data-i18n="app_title">OniXProtect</td>
<td data-i18n="upd_type_app">Aplicação</td>
<td id="mgr-installed">—</td>
<td id="mgr-available">—</td>
<td id="mgr-size">—</td>
</tr>
</tbody>
</table>
<div class="upd-mgr-footer-row">
<span id="mgr-selected-count" data-i18n="upd_selected_count">1 atualização selecionada</span>
<span><span data-i18n="upd_total_size">Tamanho total:</span> <b id="mgr-total-size" style="color:var(--accent)">—</b></span>
</div>
<div id="upd-progress-area" style="display:none;margin-top:12px">
<div class="upd-progress-label"><span data-i18n="upd_downloading_lbl">A transferir:</span> <span id="mgr-progress-name" data-i18n="app_title">OniXProtect</span></div>
<div class="upd-progress-bar-wrap"><div class="upd-progress-bar" id="upd-progress-bar"></div></div>
<div class="upd-progress-status" id="upd-progress-status"></div>
</div>
</div>
<div class="upd-mgr-side">
<div class="upd-mgr-side-title" data-i18n="upd_actions_heading">Ações</div>
<button class="btn btn-primary" id="mgr-check-btn" onclick="checkForUpdate()" style="display:block;width:100%">&#x1f50d; <span data-i18n="upd_check_btn">Verificar atualizações</span></button>
<button class="btn btn-secondary" id="mgr-install-btn" onclick="downloadUpdate()" style="display:none;width:100%;margin-top:8px;background:var(--accent);color:#0a0e13">&#x2b07;&#xfe0f; <span data-i18n="upd_download_btn">Descarregar e atualizar</span></button>
<div class="upd-mgr-side-title" style="margin-top:16px" data-i18n="upd_options_heading">Opções</div>
<div class="setting-row" style="padding:6px 0">
<div><div class="setting-label" style="font-size:11px" data-i18n="upd_autocheck_label">Verificar ao iniciar</div></div>
<label class="toggle toggle-sm"><input type="checkbox" id="opt-upd-autocheck" onchange="toggleSetting('update_check_on_startup',this.checked)"><span class="slider"></span></label>
</div>
<div class="upd-mgr-side-title" style="margin-top:16px" data-i18n="upd_info_heading">Informações</div>
<div class="upd-mgr-info-row"><span data-i18n="upd_last_check">Última procura:</span><span id="mgr-last-check">—</span></div>
<div id="upd-status" style="font-size:10px;color:var(--fg2);margin-top:8px"></div>
<div class="upd-mgr-side-title" style="margin-top:16px" data-i18n="upd_details_heading">Detalhes</div>
<div class="upd-mgr-details" id="mgr-details" data-i18n="upd_details_placeholder">Seleciona uma atualização para ver a descrição.</div>
</div>
</div>
</div>
</div>

<div class="modal-overlay" id="changelog-modal">
<div class="modal small-modal">
<button class="modal-close" onclick="closeChangelog()">&times;</button>
<h2 style="font-size:15px;margin-bottom:14px">&#x1f4dc; <span data-i18n="changelog_heading">Changelog</span></h2>
<textarea id="changelog-memo" class="changelog-memo" readonly spellcheck="false"></textarea>
</div>
</div>

<script>
// Terminais: T (ShielD), TD (WatCher) e TS (SISTEMA) vivem nos plugins (ui.html,
// marcador <!--PLUGIN_TERMINAL-->) excepto o TS, que e da app. Sem o plugin, o
// elemento nao existe -- T/TD ficam null e addLine salta em vez de rebentar.
const T=document.getElementById('terminal');
const TD=document.getElementById('watcher-terminal');
const TS=document.getElementById('system-terminal');
let shieldRunning=false,watcherRunning=false;
let watcherTerminalShown=false;

async function api(p,m='GET',b=null){const o={method:m};if(b){o.headers={'Content-Type':'application/json'};o.body=JSON.stringify(b)}const r=await fetch(p,o);return r.json()}

function updateStatus(on,w){
 const s=document.getElementById(w+'-status'),l=document.getElementById(w+'-label');
 const bon=document.getElementById('btn-'+w+'-on'),boff=document.getElementById('btn-'+w+'-off');
 if(!s||!l)return;   // card do plugin removido -- nada para actualizar
 if(on){s.className='status on';l.textContent=_t('status_on');bon.disabled=true;boff.disabled=false}
 else{s.className='status off';l.textContent=_t('status_off');bon.disabled=false;boff.disabled=true}
 if(w==='shield')shieldRunning=on;
 else{watcherRunning=on;if(on)showWatcherTerminal()}
}
async function pollStatus(){try{const r=await api('/api/status');updateStatus(r.shield,'shield');updateStatus(r.watcher,'watcher')}catch(e){}}


// Gestor de Atualizações
let _updAssetUrl=null;
let _updSha256=null;
let _updProgressTimer=null;

function _fmtBytes(n){
 if(n==null)return '—';
 if(n>=1024*1024)return (n/(1024*1024)).toFixed(1)+' MB';
 if(n>=1024)return (n/1024).toFixed(1)+' KB';
 return n+' B';
}

async function openUpdateManager(){
 document.getElementById('update-manager-modal').classList.add('show');
 const s=await api('/api/settings');
 document.getElementById('mgr-installed').textContent='v'+(s.app_version||'?');
 document.getElementById('opt-upd-autocheck').checked=s.update_check_on_startup;
}
function closeUpdateManager(){document.getElementById('update-manager-modal').classList.remove('show')}
function _updSyncSelected(){
 const n=document.getElementById('upd-row-check').checked?1:0;
 document.getElementById('mgr-selected-count').textContent=n+(n===1?_t('upd_selected_count_suffix_one'):_t('upd_selected_count_suffix_many'));
}

async function checkForUpdate(){
 const btn=document.getElementById('mgr-check-btn'),installBtn=document.getElementById('mgr-install-btn'),status=document.getElementById('upd-status'),avail=document.getElementById('mgr-available');
 btn.disabled=true;
 status.textContent=_t('upd_checking');status.style.color='var(--fg2)';
 avail.textContent='...';
 document.getElementById('mgr-last-check').textContent=_now();
 const r=await api('/api/update/check');
 document.getElementById('mgr-installed').textContent='v'+(r.installed||'?');
 if(!r.ok){
  avail.textContent='—';
  status.textContent=_t('upd_error',{err:r.error||''});status.style.color='var(--danger)';
  btn.disabled=false;
  return;
 }
 avail.textContent=r.latest?('v'+r.latest):'—';
 document.getElementById('mgr-size').textContent=_fmtBytes(r.size);
 document.getElementById('mgr-total-size').textContent=_fmtBytes(r.size);
 if(!r.update_available){
  status.textContent=_t('upd_latest');status.style.color='var(--accent)';
  btn.disabled=false;
  installBtn.style.display='none';
  return;
 }
 status.textContent=_t('upd_available',{ver:r.version});status.style.color='var(--warn)';
 _updAssetUrl=r.asset_url;
 _updSha256=r.sha256||null;
 btn.disabled=false;
 if(_updAssetUrl){
  installBtn.style.display='block';
  installBtn.onclick=downloadUpdate;
 }else{
  installBtn.style.display='block';
  installBtn.innerHTML='&#x1f310; <span data-i18n="upd_open_page_btn">'+_t('upd_open_page_btn')+'</span>';
  installBtn.onclick=()=>window.open(r.release_url||('https://github.com/'+'DarkEsteves/OniXProtect'+'/releases/latest'),'_blank');
 }
}

async function downloadUpdate(){
 if(!_updAssetUrl)return;
 if(!confirm(_t('upd_confirm')))return;
 const installBtn=document.getElementById('mgr-install-btn'),checkBtn=document.getElementById('mgr-check-btn'),status=document.getElementById('upd-status');
 installBtn.disabled=true;checkBtn.disabled=true;
 status.textContent=_t('upd_downloading');status.style.color='var(--blue)';
 document.getElementById('upd-progress-area').style.display='block';
 document.getElementById('upd-progress-bar').style.width='0%';
 let lastDownloaded=0,lastT=Date.now();
 _updProgressTimer=setInterval(async()=>{
  const p=await api('/api/update/progress');
  if(!p.active&&!p.done)return;
  const pct=p.total?Math.min(100,Math.round(p.downloaded/p.total*100)):0;
  document.getElementById('upd-progress-bar').style.width=pct+'%';
  const now=Date.now();
  const dt=(now-lastT)/1000;
  const speed=dt>0?(p.downloaded-lastDownloaded)/dt:0;
  lastDownloaded=p.downloaded;lastT=now;
  document.getElementById('upd-progress-status').textContent=
   pct+'% — '+_fmtBytes(p.downloaded)+' / '+_fmtBytes(p.total)+' — '+_fmtBytes(speed)+'/s';
  if(p.done){
   clearInterval(_updProgressTimer);
  }
 },400);
 const r=await api('/api/update/apply','POST',{asset_url:_updAssetUrl,sha256:_updSha256});
 clearInterval(_updProgressTimer);
 if(!r.ok){
  status.textContent=_t('upd_error',{err:r.error||''});status.style.color='var(--danger)';
  installBtn.disabled=false;checkBtn.disabled=false;
  document.getElementById('upd-progress-area').style.display='none';
  return;
 }
 document.getElementById('upd-progress-bar').style.width='100%';
 status.textContent=_t('upd_restarting');status.style.color='var(--accent)';
}

// Terminal
function addLine(src,txt,ts){
 const target=(src==='WATCH')?TD:(src==='SYSTEM')?TS:T;
 if(!target)return;   // terminal do plugin removido -- nada a fazer
 const d=document.createElement('span');d.className='line';
 const tsEl=document.createElement('span');tsEl.className='time';tsEl.textContent='['+ts+'] ';
 const tag=document.createElement('span');
 let cls='info';
 if(src==='ONIXPROTECT')cls='shield';else if(src==='WATCH')cls='watch';else if(src==='ERROR')cls='alert';else if(src==='SYSTEM')cls='ok';
 const alertWord=_t('lvl_alert'),warnWord=_t('lvl_warn'),suspectWord=_t('txt_suspect_label');
 if(txt.includes(alertWord)||txt.includes('ALERTA')||txt.includes('ALERT')||txt.includes('BLOCKED'))cls='alert';
 else if(txt.includes(warnWord)||txt.includes('AVISO')||txt.includes('WARNING'))cls='warn';
 else if(txt.includes(suspectWord)||txt.includes('Suspeito')||txt.includes('suspeit')||txt.toLowerCase().includes('suspicious'))cls='warn';
 else if(txt.includes('iniciado')||txt.includes('started')||txt.includes('LIGADO')||txt.includes(' ON'))cls='ok';
 // As linhas do ShielD/WatCher ja trazem o timestamp do log incorporado no
 // texto ("[2026-09-20 23:55:01.447] INFO | ..."). Extrai-se para o prefixo da
 // linha -- o [HH:MM:SS] externo ficava duplicado. Para SYSTEM/ERROR usa-se o
 // ts do addLine (so HH:MM:SS, sem data).
 const label=(src==='ONIXPROTECT')?'ShielD':(src==='WATCH')?'WatCher':src;
 let stamp='';
 if(src==='ONIXPROTECT'||src==='WATCH'){
  const m=txt.match(/^\[?(\d{4}-\d\d-\d\d[ T])?(\d\d:\d\d:\d\d(?:\.\d+)?)\]?\s*/);
  if(m){stamp='['+(m[1]||'')+m[2]+'] ';txt=txt.slice(m[0].length)}
 }else{
  stamp='['+ts+'] ';
 }
 tsEl.textContent='';
 tag.className=cls;tag.textContent='['+label+'] '+stamp+txt;
 d.appendChild(tsEl);d.appendChild(tag);target.appendChild(d);target.scrollTop=target.scrollHeight;
 while(target.children.length>100)target.removeChild(target.firstChild)
}
function clearWatcherTerminal(){if(TD)TD.innerHTML=''}

// Painel do watcher: aparece quando liga pela primeira vez, e fica (nao esconde ao parar)
function showWatcherTerminal(){
 if(watcherTerminalShown)return;
 const col=document.getElementById('terminals-col');
 const shieldWrap=document.getElementById('shield-terminal-wrap');
 const handle=document.getElementById('terminal-resize-handle');
 const detWrap=document.getElementById('watcher-terminal-wrap');
 const sysWrap=document.getElementById('system-terminal-wrap');
 const sysHandle=document.getElementById('system-resize-handle');
 if(!detWrap)return;   // plugin do WatCher removido -- sem terminal para mostrar
 watcherTerminalShown=true;
 const total=col.clientHeight-handle.offsetHeight-(sysHandle?sysHandle.offsetHeight:0)-sysWrap.offsetHeight;
 shieldWrap.style.flex='0 0 '+Math.round(total/2)+'px';
 handle.style.display='block';
 detWrap.style.display='flex';
 detWrap.style.flex='1 1 auto';
}

// Arrastar o divisor entre os dois terminais
(function(){
 const handle=document.getElementById('terminal-resize-handle');
 const shieldWrap=document.getElementById('shield-terminal-wrap');
 const col=document.getElementById('terminals-col');
 const sysWrap=document.getElementById('system-terminal-wrap');
 if(!handle||!shieldWrap)return;   // plugins sem terminal: sem divisor
 let dragging=false,startY=0,startH=0;
 handle.addEventListener('mousedown',function(e){
  dragging=true;startY=e.clientY;startH=shieldWrap.getBoundingClientRect().height;
  handle.classList.add('dragging');document.body.style.cursor='row-resize';document.body.style.userSelect='none';
  e.preventDefault();
 });
 document.addEventListener('mousemove',function(e){
  if(!dragging)return;
  const delta=e.clientY-startY;
  const min=60,max=col.clientHeight-handle.offsetHeight-sysWrap.offsetHeight-min;
  let h=Math.min(max,Math.max(min,startH+delta));
  shieldWrap.style.flex='0 0 '+Math.round(h)+'px';
 });
 document.addEventListener('mouseup',function(){
  if(!dragging)return;
  dragging=false;handle.classList.remove('dragging');document.body.style.cursor='';document.body.style.userSelect='';
 });
})();

// Arrastar o divisor do terminal do fundo (card SISTEMA).
// O tamanho de origem (70px) e o MINIMO; arrastar para cima faz crescer.
(function(){
 const col=document.getElementById('terminals-col');
 const sysHandle=document.getElementById('system-resize-handle');
 const sysWrap=document.getElementById('system-terminal-wrap');
 const mainHandle=document.getElementById('terminal-resize-handle');
 if(!col||!sysHandle||!sysWrap)return;
 const SYS_MIN=70;   // altura inicial do mini-terminal = minimo
 const TOP_MIN=60;   // sobra minima para o(s) terminal(is) de cima
 let dragging=false,startY=0,startH=0;
 sysHandle.addEventListener('mousedown',function(e){
  dragging=true;startY=e.clientY;startH=sysWrap.getBoundingClientRect().height;
  sysHandle.classList.add('dragging');document.body.style.cursor='row-resize';document.body.style.userSelect='none';
  e.preventDefault();
 });
 document.addEventListener('mousemove',function(e){
  if(!dragging)return;
  const delta=startY-e.clientY;            // arrastar para CIMA = terminal do fundo cresce
  const max=col.clientHeight-sysHandle.offsetHeight-(mainHandle?mainHandle.offsetHeight:0)-TOP_MIN;
  const h=Math.min(max,Math.max(SYS_MIN,startH+delta));
  sysWrap.style.flex='0 0 '+Math.round(h)+'px';
 });
 document.addEventListener('mouseup',function(){
  if(!dragging)return;
  dragging=false;sysHandle.classList.remove('dragging');document.body.style.cursor='';document.body.style.userSelect='';
 });
})();
function clearTerminal(){if(T){T.innerHTML='';addLine('SYSTEM',_t('sys_terminal_limpo'),_now())}}

// SSE
function connectSSE(){
 const evt=new EventSource('/api/stream');
 evt.onmessage=function(e){try{const d=JSON.parse(e.data);if(d.source!=='HEARTBEAT')addLine(d.source,d.text,d.time)}catch(ex){}}
 evt.onerror=function(){setTimeout(connectSSE,3000)}
}

// Temas
async function loadThemeOptions(current){
 const r=await api('/api/themes');
 const sel=document.getElementById('opt-theme');
 sel.innerHTML='';
 (r.themes||[]).forEach(t=>{const o=document.createElement('option');o.value=t;o.textContent=t;if(t===current)o.selected=true;sel.appendChild(o)});
}
async function applyTheme(name){
 if(!name)return;
 const r=await fetch('/api/theme?name='+encodeURIComponent(name));
 const css=await r.text();
 document.getElementById('theme-override').textContent=css;
}
function onThemeChange(name){toggleSetting('theme',name);applyTheme(name)}

// Idiomas
const FLAG_SVG={
 pt:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 14" width="18" height="13"><rect width="20" height="14" fill="#da291c"/><rect width="8" height="14" fill="#046a38"/><circle cx="8" cy="7" r="2.6" fill="#ffcc00" stroke="#fff" stroke-width="0.5"/></svg>',
 en:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 14" width="18" height="13"><rect width="20" height="14" fill="#00247d"/><path d="M0,0 L20,14 M20,0 L0,14" stroke="#fff" stroke-width="2.8"/><path d="M0,0 L20,14 M20,0 L0,14" stroke="#cf142b" stroke-width="1.1"/><path d="M10,0 V14 M0,7 H20" stroke="#fff" stroke-width="4.6"/><path d="M10,0 V14 M0,7 H20" stroke="#cf142b" stroke-width="2.4"/></svg>',
};
let currentLangDict={};
let langsCache=[];
async function loadLangOptions(current){
 const r=await api('/api/langs');
 langsCache=r.langs||[];
 const list=document.getElementById('lang-dropdown-list');
 list.innerHTML='';
 langsCache.forEach(l=>{
  const item=document.createElement('div');
  item.className='flag-dropdown-item';
  item.innerHTML=(FLAG_SVG[l.code]||'')+'<span>'+l.name+'</span>';
  item.onclick=()=>{onLangChange(l.code);closeLangDropdown()};
  list.appendChild(item);
 });
 setLangButton(current);
}
function setLangButton(code){
 const l=langsCache.find(x=>x.code===code)||langsCache[0];
 if(!l)return;
 document.getElementById('lang-current-flag').innerHTML=FLAG_SVG[l.code]||'';
 document.getElementById('lang-current-name').textContent=l.name;
}
function toggleLangDropdown(e){
 e.stopPropagation();
 document.getElementById('lang-dropdown-list').classList.toggle('show');
}
function closeLangDropdown(){document.getElementById('lang-dropdown-list').classList.remove('show')}
document.addEventListener('click',function(e){
 const dd=document.getElementById('lang-dropdown');
 if(dd && !dd.contains(e.target))closeLangDropdown();
});
async function applyLang(code){
 if(!code)return;
 const r=await fetch('/api/lang?code='+encodeURIComponent(code));
 const dict=await r.json();
 currentLangDict=dict;
 document.querySelectorAll('[data-i18n]').forEach(el=>{const k=el.getAttribute('data-i18n');if(dict[k])el.textContent=dict[k]});
 document.querySelectorAll('[data-i18n-title]').forEach(el=>{const k=el.getAttribute('data-i18n-title');if(dict[k])el.title=dict[k]});
 document.documentElement.lang=code;
}
function _t(key,vars){
 let s=(currentLangDict&&currentLangDict[key])||key;
 if(vars)for(const k in vars)s=s.replace('{'+k+'}',vars[k]);
 return s;
}
function _now(){
 const loc=(currentLangDict&&document.documentElement.lang==='en')?'en-US':'pt-PT';
 return new Date().toLocaleTimeString(loc,{hour:'2-digit',minute:'2-digit',second:'2-digit'});
}
function onLangChange(code){toggleSetting('language',code);applyLang(code);setLangButton(code)}

// Settings modal
function closeAppWindow(){api('/api/window/hide','POST')}

// Redimensionar a janela a mao -- janelas frameless no pywebview nao tem
// bordas nativas de redimensionar, e preciso de as simular em JS.
(function(){
 const MIN_W=700, MIN_H=400;
 let win={x:0,y:0,width:900,height:600};
 let drag=null,startX=0,startY=0,start={};
 let pending=null;

 function sendResize(){
  if(pending)return;
  pending=true;
  requestAnimationFrame(()=>{
   api('/api/window/resize','POST',{width:Math.round(win.width),height:Math.round(win.height),x:Math.round(win.x),y:Math.round(win.y)});
   pending=false;
  });
 }

 function onMove(e){
  if(!drag)return;
  const dx=e.screenX-startX, dy=e.screenY-startY;
  let w=start.width,h=start.height,x=start.x,y=start.y;
  if(drag.includes('e'))w=Math.max(MIN_W,start.width+dx);
  if(drag.includes('s'))h=Math.max(MIN_H,start.height+dy);
  if(drag.includes('w')){w=Math.max(MIN_W,start.width-dx);x=start.x+(start.width-w);}
  if(drag.includes('n')){h=Math.max(MIN_H,start.height-dy);y=start.y+(start.height-h);}
  win={x,y,width:w,height:h};
  sendResize();
 }
 function onUp(){drag=null}
 function onDown(dir){
  return function(e){
   drag=dir;startX=e.screenX;startY=e.screenY;start={...win};
   e.preventDefault();
  };
 }

 document.addEventListener('mousemove',onMove);
 document.addEventListener('mouseup',onUp);

 async function initResizeHandles(){
  try{
   const g=await api('/api/window/geometry');
   win={x:g.x,y:g.y,width:g.width,height:g.height};
  }catch(ex){}
  ['n','s','e','w','ne','nw','se','sw'].forEach(dir=>{
   const el=document.createElement('div');
   el.className='resize-edge resize-'+dir;
   el.addEventListener('mousedown',onDown(dir));
   document.body.appendChild(el);
  });
 }
 window._initResizeHandles=initResizeHandles;
})();

async function openSettings(){
 document.getElementById('settings-modal').classList.add('show');
 const s=await api('/api/settings');
 document.getElementById('opt-startup').checked=s.startup;
 document.getElementById('opt-start-minimized').checked=s.start_minimized;
 // opt-minimized: opcao escondida por agora (X ja nao fecha a app de todo)
 document.getElementById('opt-confirm-exit').checked=s.confirm_exit;
 await loadThemeOptions(s.theme);
 await loadLangOptions(s.language);
}
function closeSettings(){document.getElementById('settings-modal').classList.remove('show')}
async function toggleSetting(k,v){await api('/api/settings','POST',{key:k,value:v})}
async function openChangelog(){
 document.getElementById('changelog-modal').classList.add('show');
 const memo=document.getElementById('changelog-memo');
 memo.value=_t('changelog_loading');
 const r=await api('/api/changelog');
 memo.value=r.ok?r.content:(r.error||_t('changelog_error'));
}
function closeChangelog(){document.getElementById('changelog-modal').classList.remove('show')}

document.getElementById('settings-modal').addEventListener('click',function(e){if(e.target===this)closeSettings()});
document.getElementById('update-manager-modal').addEventListener('click',function(e){if(e.target===this)closeUpdateManager()});
document.getElementById('changelog-modal').addEventListener('click',function(e){if(e.target===this)closeChangelog()});

// Init
connectSSE();pollStatus();setInterval(pollStatus,5000);
if(window._initResizeHandles)window._initResizeHandles();
api('/api/settings').then(async s=>{
 await applyTheme(s.theme||'Dark');
 await applyLang(s.language||'pt');
 addLine('SYSTEM',_t('sys_gui_iniciada'),_now());
 if(s.update_check_on_startup){
  setTimeout(checkForUpdate,2000);
 }
});
setTimeout(async()=>{const r=await api('/settings');if(r.auto_shield){const s=await api('/api/status');if(!s.shield){addLine('SYSTEM',_t('sys_auto_iniciando'),_now());await shieldOn()}}},1000);
</script><!--ONIX_PLUGINS_SCRIPTS--></body></html>"""

# ============================================================
# PLUGINS — loader generico (Fase 1 do "Sistema de plugins" da roadmap)
# ============================================================
PLUGINS = plugins.discover(PLUGINS_DIR)
HTML = plugins.inject(HTML)

# ============================================================
# HTTP HANDLER
# ============================================================
class OniXProtectHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _send(self, status, body, ct="application/json"):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", ct)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def _json(self, data, status=200): self._send(status, json.dumps(data))

    def do_GET(self):
        parsed = urlparse(self.path)
        p = parsed.path
        qs = parse_qs(parsed.query)
        if p in ("/", "/index.html"): self._send(200, HTML, "text/html; charset=utf-8")
        elif p == "/api/status": self._json({"shield": pm.is_shield_running(), "watcher": pm.is_watcher_running()})
        elif p == "/api/window/geometry":
            try:
                self._json({"x": _window_ref.x, "y": _window_ref.y,
                             "width": _window_ref.width, "height": _window_ref.height})
            except Exception:
                self._json({"x": 0, "y": 0, "width": 900, "height": 600})
        elif p == "/api/settings": self._json({**settings, "watcher_interval": state_cfg.get("watcher_interval", 60), "python": SYSTEM_PYTHON, "onixprotect_script": str(ONIXPROTECT_SCRIPT), "watcher_script": str(WATCHER_SCRIPT), "app_version": updater.APP_VERSION})
        elif p in plugins.ROUTES: self._json(plugins.ROUTES[p]())
        elif p.startswith("/plugins/") and (p.endswith("/ui.js") or p.endswith("/script.js")): self._send(200, plugins.script_for(p.split("/")[2]), "application/javascript; charset=utf-8")
        elif p == "/api/threat": self._json({"level": _threat_level})
        elif p == "/api/alerts":
            try:
                limit = int((qs.get("limit") or ["50"])[0])
            except ValueError:
                limit = 50
            self._json({"alerts": get_recent_alerts(limit)})
        elif p == "/api/themes": self._json({"themes": list_themes()})
        elif p == "/api/theme":
            name = (qs.get("name") or [""])[0]
            f = THEMES_DIR / f"{name}.css"
            if name and f.exists():
                self._send(200, f.read_text(encoding="utf-8"), "text/css; charset=utf-8")
            else:
                self._send(200, "", "text/css; charset=utf-8")
        elif p == "/api/langs": self._json({"langs": LANGS})
        elif p == "/api/lang":
            code = (qs.get("code") or ["pt"])[0]
            self._json(load_lang(code))
        elif p == "/api/changelog":
            try:
                self._json({"ok": True, "content": CHANGELOG_FILE.read_text(encoding="utf-8")})
            except Exception as e:
                self._json({"ok": False, "error": str(e)})
        elif p == "/api/update/check": self._json(updater.check_for_update())
        elif p == "/api/update/progress": self._json(updater.PROGRESS)
        elif p == "/api/stream": self._sse()
        else: self._json({"error": "not found"}, 404)

    def do_POST(self):
        p = urlparse(self.path).path
        ln = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(ln)) if ln else {}
        if p in plugins.ROUTES_POST: self._json(plugins.ROUTES_POST[p](data))
        elif p == "/api/interval":
            state_cfg["watcher_interval"] = data.get("interval", 60)
            save_config(state=state_cfg)
            self._json({"ok": True})
        elif p == "/api/open-logs":
            try:
                os.startfile(str(LOG_DIR)); self._json({"ok": True})
            except Exception as e:
                pm.output_queue.put({"source": "ERROR", "text": _gt("sys_erro", err=e), "time": datetime.now().strftime("%H:%M:%S")})
                self._json({"ok": False, "error": str(e)})
        elif p == "/api/window/hide":
            global _window_ref, _window_visible
            if _window_ref:
                try:
                    _window_ref.hide()
                    _window_visible = False
                except Exception: pass
            self._json({"ok": True})
        elif p == "/api/window/resize":
            try:
                w = max(700, int(data.get("width", 900)))
                h = max(400, int(data.get("height", 600)))
                x = data.get("x")
                y = data.get("y")
                if x is not None and y is not None:
                    _window_ref.move(int(x), int(y))
                _window_ref.resize(w, h)
                self._json({"ok": True})
            except Exception as e:
                self._json({"ok": False, "error": str(e)})
        elif p == "/api/open-reports":
            try:
                reports_dir = ONIXPROTECT_DIR / "Data" / "Reports"
                reports_dir.mkdir(parents=True, exist_ok=True)
                os.startfile(str(reports_dir))
                self._json({"ok": True})
            except Exception as e:
                pm.output_queue.put({"source": "ERROR", "text": _gt("sys_erro", err=e), "time": datetime.now().strftime("%H:%M:%S")})
                self._json({"ok": False, "error": str(e)})
        elif p == "/api/settings": set_setting(data.get("key"), data.get("value")); self._json({"ok": True})
        elif p == "/api/threat": _set_threat_level(data.get("level", 0)); self._json({"ok": True})
        elif p == "/api/update/apply":
            if FROZEN:
                # Build portatil (onefile): o auto-update substitui .py/.pyw na
                # pasta — aqui nao ha nada disso. Atualizar = trocar o .exe.
                self._json({"ok": False, "error": "auto-update nao disponivel na build compilada — substitua o OniXProtect.exe manualmente"})
            else:
                asset_url = data.get("asset_url")
                expected_sha256 = data.get("sha256")
                if not asset_url:
                    self._json({"ok": False, "error": "asset_url em falta"})
                else:
                    result = updater.apply_update(asset_url, expected_sha256, ONIXPROTECT_DIR, SYSTEM_PYTHONW)
                    self._json(result)
                    if result.get("ok"):
                        def _quit_for_update():
                            time.sleep(1.5)
                            try: pm.shutdown()
                            except Exception: pass
                            os._exit(0)
                        threading.Thread(target=_quit_for_update, daemon=True).start()
        else: self._json({"error": "not found"}, 404)

    def _sse(self):
        self.send_response(200); self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache"); self.send_header("Connection", "keep-alive")
        self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers()
        _dbg = os.environ.get("ONIX_DEBUG_STREAM")  # tee de diagnostico (so se a var estiver definida)
        try:
            while True:
                try:
                    msg = pm.output_queue.get(timeout=5)
                    self.wfile.write(f"data: {json.dumps(msg)}\n\n".encode()); self.wfile.flush()
                    if _dbg:
                        try:
                            with open(_dbg, "a", encoding="utf-8") as _df:
                                _df.write(json.dumps(msg, ensure_ascii=False) + "\n")
                        except Exception: pass
                except queue.Empty:
                    self.wfile.write(f"data: {json.dumps({'source':'HEARTBEAT','text':'','time':''})}\n\n".encode()); self.wfile.flush()
        except: pass

    def handle_one_request(self):
        try: super().handle_one_request()
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError): pass

    def log_message(self, *a): pass

# ============================================================
# SYSTEM TRAY
# ============================================================
_tray_icon = None
_window_ref = None
_window_visible = True
_threat_level = 0
_threat_timer = None
_exit_prompt_open = False

def _refresh_tray():
    """Forca o pystray a redesenhar o menu (texto/checked nao atualizam sozinhos no Windows)."""
    if _tray_icon:
        try: _tray_icon.update_menu()
        except Exception: pass

def _base_icon_path():
    """Icone reflete o estado dos modulos: verde -- tudo ligado; laranja --
    só um dos dois ligado; vermelho -- os 2 desligados. Se
    tray_ignore_watcher estiver ativo, o WatCher deixa de contar para a cor
    -- fica só a refletir o ShielD (verde ligado, vermelho desligado)."""
    shield_up = pm.is_shield_running()
    if settings.get("tray_ignore_watcher", False):
        name = "icon_Green.ico" if shield_up else "icon_Red.ico"
        return ICONS_DIR / name
    watcher_up = pm.is_watcher_running()
    if shield_up and watcher_up:
        name = "icon_Green.ico"
    elif not shield_up and not watcher_up:
        name = "icon_Red.ico"
    else:
        name = "icon_Orange.ico"
    return ICONS_DIR / name

def _apply_tray_icon():
    """Aplica o icone certo ao tray, conforme o estado atual do ShielD e do WatCher."""
    if not _tray_icon:
        return
    ico_path = _base_icon_path()
    if ico_path and ico_path.exists():
        try:
            _tray_icon.icon = Image.open(str(ico_path))
        except Exception: pass

def _set_threat_level(level: int):
    global _threat_level, _threat_timer
    if level == _threat_level: return
    _threat_level = level
    if _threat_timer: _threat_timer.cancel()
    _apply_tray_icon()
    if level > 0:
        _threat_timer = threading.Timer(60, lambda: _set_threat_level(0))
        _threat_timer.daemon = True
        _threat_timer.start()

def _tray_thread():
    """Thread dedicada para o system tray icon."""
    try:
        import pystray
        ico_path = _base_icon_path()
        if not ico_path.exists():
            print(f"[TRAY] Icone nao encontrado: {ico_path}, aborting", flush=True)
            return
        img = Image.open(str(ico_path))
        menu = pystray.Menu(
            pystray.MenuItem(lambda i: _t("menu_show_hide"), lambda i: _tray_show_hide(), default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                lambda i: _t("menu_shield_on") if pm.is_shield_running() else _t("menu_shield_off"),
                lambda i: pm.stop_shield() if pm.is_shield_running() else pm.start_shield(),
                checked=lambda i: pm.is_shield_running()),
            pystray.MenuItem(
                lambda i: _t("menu_watcher_on") if pm.is_watcher_running() else _t("menu_watcher_off"),
                lambda i: pm.stop_watcher() if pm.is_watcher_running() else pm.start_watcher(),
                checked=lambda i: pm.is_watcher_running()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(lambda i: _t("menu_exit"), lambda i: _tray_exit()),
        )
        global _tray_icon
        _tray_icon = pystray.Icon("shield", img, "OniXProtect", menu)
        _tray_icon.run()
    except Exception as e:
        print(f"[TRAY] Failed: {e}", flush=True)
        import traceback; traceback.print_exc()

def _tray_show_hide():
    global _window_ref, _window_visible
    if not _window_ref:
        return
    try:
        if _window_visible:
            _window_ref.hide()
            _window_visible = False
        else:
            _window_ref.show()
            try: _window_ref.restore()
            except Exception: pass
            _window_visible = True
    except Exception as e:
        print(f"[TRAY] show/hide falhou: {e}", flush=True)

def _confirm_exit() -> bool:
    """Mostra uma caixa de confirmacao nativa. Se o Bloqueio Hard estiver ativo,
    avisa SEMPRE (mesmo com 'confirm_exit' desligado), porque o bloqueio
    persiste no sistema depois da app fechar -- e importante o utilizador saber."""
    MB_OKCANCEL = 0x00000001
    MB_ICONQUESTION = 0x00000020
    MB_ICONWARNING = 0x00000030
    MB_SYSTEMMODAL = 0x00001000
    IDOK = 1

    # --- Bloqueio Hard warning: desactivado (mantido para referencia) ---
    # if state_cfg.get("lockdown_active", False):
    #     result = ctypes.windll.user32.MessageBoxW(
    #         0,
    #         _t("confirm_exit_lockdown_text"),
    #         _t("confirm_exit_lockdown_title"),
    #         MB_OKCANCEL | MB_ICONWARNING | MB_SYSTEMMODAL)
    #     return result == IDOK
    # --- Fim do bloqueio desactivado ---

    if not settings.get("confirm_exit", True):
        return True
    result = ctypes.windll.user32.MessageBoxW(
        0,
        _t("confirm_exit_text"),
        _t("confirm_exit_title"),
        MB_OKCANCEL | MB_ICONQUESTION | MB_SYSTEMMODAL)
    return result == IDOK

def _do_exit():
    global _exit_prompt_open
    try:
        if not _confirm_exit():
            return
        try:
            if _window_ref:
                window_cfg["width"], window_cfg["height"] = _window_ref.width, _window_ref.height
                window_cfg["x"], window_cfg["y"] = _window_ref.x, _window_ref.y
            save_config(window=window_cfg)
        except Exception: pass
        pm.shutdown()
        save_state()
        if _tray_icon: _tray_icon.stop()
        os._exit(0)
    finally:
        _exit_prompt_open = False

def _tray_exit():
    """Chamado pelo menu do tray. Corre a confirmacao/saida numa thread propria
    (nao na thread do pystray) para a caixa nao ficar sem resposta, e evita
    abrir varias caixas em simultaneo se clicares 'Sair' repetidamente."""
    global _exit_prompt_open
    if _exit_prompt_open:
        return
    _exit_prompt_open = True
    threading.Thread(target=_do_exit, daemon=True).start()

# ============================================================
# MAIN
# ============================================================
def main():
    global _window_ref, _window_visible
    # Single instance check
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if s.connect_ex((HOST, PORT)) == 0:
        s.close()
        ctypes.windll.user32.MessageBoxW(0, _t("already_running_text"), _t("already_running_title"), 0x40)
        sys.exit(0)
    s.close()

    # Matar orphans de sessoes anteriores (shield.py/watcher.py zombies)
    pm._kill_orphans("shield.py")
    pm._kill_orphans("watcher.py")

    server = ThreadingHTTPServer((HOST, PORT), OniXProtectHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    import urllib.request
    for _ in range(20):
        try: urllib.request.urlopen(GUI_URL, timeout=1); break
        except: time.sleep(0.2)

    # Tray em thread NAO-daemon (precisa de message pump vivo)
    threading.Thread(target=_tray_thread, daemon=False).start()

    # Posicao/tamanho: usa o que estiver gravado no .ini, senao centra
    import ctypes.wintypes
    user32 = ctypes.windll.user32
    sw, sh = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
    ww = window_cfg.get("width") or 900
    wh = window_cfg.get("height") or 600
    if window_cfg.get("x") is not None and window_cfg.get("y") is not None:
        x, y = window_cfg["x"], window_cfg["y"]
    else:
        x, y = (sw - ww) // 2, max(0, (sh - wh) // 2 - 30)

    # Plugins: linhas de boot no terminal da app (o SSE entrega-as a quem
    # se ligar primeiro — bufferizadas na output_queue ate la chegar)
    for _m in plugins.boot_messages():
        pm.output_queue.put({"source": "SYSTEM", "text": _m, "time": datetime.now().strftime("%H:%M:%S")})

    import webview
    # So o elemento com a classe "pywebview-drag-region" arrasta a janela --
    # os filhos dele (botoes) NAO, o que evita repetir o bug da 1a tentativa
    # (onde os cliques nos botoes eram "engolidos" pelo arrasto).
    webview.settings["DRAG_REGION_DIRECT_TARGET_ONLY"] = True
    start_hidden = settings.get("start_minimized", False)
    _window_ref = webview.create_window(
        title="OniXProtect", url=GUI_URL,
        width=ww, height=wh, x=x, y=y,
        resizable=True, min_size=(700, 400), text_select=True,
        frameless=True, easy_drag=False,
        hidden=start_hidden)
    _window_visible = not start_hidden

    def on_resized(width, height):
        window_cfg["width"], window_cfg["height"] = width, height
        save_config(window=window_cfg)

    def on_moved(x, y):
        window_cfg["x"], window_cfg["y"] = x, y
        save_config(window=window_cfg)

    _window_ref.events.resized += on_resized
    _window_ref.events.moved += on_moved

    def on_closing():
        global _window_ref, _window_visible
        # Por agora, o X nunca fecha a app -- so esconde para o tray.
        # So "Sair" no menu do tray encerra mesmo a aplicacao.
        _window_ref.hide()
        _window_visible = False
        return False  # cancela o close nativo do pywebview
    _window_ref.events.closing += on_closing

    if settings.get("auto_shield", True):
        threading.Thread(target=lambda: (time.sleep(1.5), pm.start_shield()), daemon=True).start()
    if settings.get("auto_watcher", False):
        threading.Thread(target=lambda: (time.sleep(1.5), pm.start_watcher()), daemon=True).start()

    webview.start(debug=False, http_server=False)

    pm.shutdown()
    if _tray_icon: _tray_icon.stop()

if __name__ == "__main__":
    main()
