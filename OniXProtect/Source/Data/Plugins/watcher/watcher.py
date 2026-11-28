#!/usr/bin/env python3
"""
Discord ShielD — Process WatCher
Modo watchdog: observa processos E servicos Windows continuamente, e segue
o pipeline DETETAR -> INVESTIGAR -> REPORTAR -> GRAVAR para possiveis
token grabbers e outro malware:
- DETETAR: acumula comportamento de cada processo durante uma janela de
  observacao (short-lived, acesso a ficheiros Discord, keywords suspeitas,
  localizacoes suspeitas, ligacoes de rede suspeitas); servicos novos ou
  suspeitos desde o arranque.
- INVESTIGAR: quando algo e assinalado, reune mais evidencia sobre esse
  caso especifico (processo pai, ligacoes de rede ativas, ficheiros abertos)
  antes de decidir se e mesmo suspeito.
- REPORTAR: notificacao (toast) + linha de alerta no terminal.
- GRAVAR: log de texto (processes_*.log) + log estruturado JSON de alertas
  (watcher_alerts_*.log).
Integrado no projecto ShielD. Logs partilhados.
"""

import os
import sys
import time
import json
import ctypes
import signal
import psutil
import socket
import platform
import threading
import subprocess
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict

# ============================================================
# CONFIG
# ============================================================
FROZEN = getattr(sys, "frozen", False)


def _app_dir_from_argv():
    """Pasta da app indicada pela GUI via --app-dir.

    A GUI sabe sempre onde esta a app -- e ela que arranca os modulos.
    Passar o caminho evita que o modulo o adivinhe a partir do proprio
    sitio: ele vive em <app>\\Data\\Plugins\\<nome>\\, logo apontaria para
    dentro do plugin (logs no plugin, traducoes nao encontradas)."""
    argv = sys.argv
    if "--app-dir" in argv:
        i = argv.index("--app-dir")
        if i + 1 < len(argv):
            p = Path(argv[i + 1]).expanduser()
            if p.is_dir():
                return p.resolve()
    return None


def _resolve_app_dir() -> Path:
    """--app-dir da GUI; sem ele, sobe a partir do proprio modulo ate achar
    a app (a pasta que tem Data\\Plugins e Data\\Lang). Cobre o lancamento a
    mao, testes e depuracao. Nunca hardcoded: o projeto muda de sitio."""
    from_gui = _app_dir_from_argv()
    if from_gui is not None:
        return from_gui
    base = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent
    for cand in (base, *base.parents[:4]):
        if (cand / "Data" / "Plugins").is_dir() and (cand / "Data" / "Lang").is_dir():
            return cand
    return base


ONIXPROTECT_DIR = _resolve_app_dir()

# O modulo irmao (onixprotect_header) vive na pasta da APP, nao na do plugin:
# em dev o sys.path[0] e a pasta deste ficheiro, logo sem isto o import falha
# com ModuleNotFoundError. Na build o PyInstaller ja o traz no bundle.
if str(ONIXPROTECT_DIR) not in sys.path:
    sys.path.insert(0, str(ONIXPROTECT_DIR))

import onixprotect_header as header  # noqa: E402  (depende de ONIXPROTECT_DIR)

LOG_DIR = ONIXPROTECT_DIR / "Data" / "Logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
STOP_FLAG = ONIXPROTECT_DIR / "Data" / ".watcher_stop_request"
LANG_DIR = ONIXPROTECT_DIR / "Data" / "Lang"
DOCS_DIR = ONIXPROTECT_DIR / "Data" / "Docs"

# ASCII art + titulo/subtitulo do cabecalho do terminal. Vivem so aqui,
# no codigo: o titulo/subtitulo sao resolvidos em runtime pelo CLI_LANG,
# logo seguem a lingua activa. (Os antigos Data\Docs\watcher_ascii.txt e
# watcher_header.json foram removidos -- congelavam o titulo na lingua da
# primeira execucao.)
DEFAULT_WATCHER_ASCII = r"""__        __    _    ____ _               
\ \      / /_ _| |_ / ___| |__   ___ _ __ 
 \ \ /\ / / _` | __| |   | '_ \ / _ \ '__|
  \ V  V / (_| | |_| |___| | | |  __/ |   
   \_/\_/ \__,_|\__|\____|_| |_|\___|_|   """

# ============================================================
# IDIOMA DA CONSOLA -- le as mesmas chaves que a GUI grava em
# Data\Lang\LangPt.ini / LangEn.ini, para nao haver strings duplicadas
# em sitios diferentes. Se o ficheiro/chave nao existir (ainda), cai
# no default embutido -- nunca rebenta por falta de traducao.
# ============================================================
_DEFAULT_CLI_STRINGS = {
    "pt": {
        "cli_watcher_title": "Process WatCher (ShielD Project)",
        "cli_watcher_started": "WatCher iniciado — modo watchdog",
        "cli_watcher_session_duration": "Duracao da sessao: {s}s — o WatCher para sozinho no fim (como o botao Parar)",
        "cli_watcher_mode_continuous": "Modo continuo: avalia e regista no log a cada {c}s durante a sessao",
        "cli_watcher_mode_session": "Modo por sessao: so avalia e regista no FIM da sessao — alertas/resposta automatica so disparam nessa altura",
        "cli_watcher_report_status": "Relatorio no fim da sessao: {status}",
        "cli_watcher_report_active": "ativo",
        "cli_watcher_report_off": "desligado",
        "cli_watcher_monitoring": "A monitorizar: processos + servicos Windows + webhooks Discord",
        "cli_watcher_autokill_active": "Resposta ativa (terminar processo em sinal de webhook): ATIVA",
        "cli_watcher_autokill_off": "Resposta ativa (terminar processo em sinal de webhook): desligada",
        "cli_watcher_ending": "WatCher a terminar — {motivo}.",
        "cli_watcher_reason_manual": "parado manualmente",
        "cli_watcher_reason_deadline": "duracao da sessao atingida",
        "cli_watcher_report_line": "Relatorio: {path}",
        "cli_watcher_top_line": "Tabela top: {path}",
        "txt_baseline_start": "A estabelecer baseline de serviços Windows...",
        "txt_baseline_done": "Baseline: {n} serviços conhecidos",
        "txt_scan_slow": "Scan demorou {dt}s (esperado ~{fp}s) — pode atrasar o checkpoint",
        "txt_final_eval_fail": "Falha na avaliação final: {err}",
        "txt_report_saved": "Relatório gravado: {name}",
        "txt_report_save_fail": "Falha ao gravar relatório da sessão: {err}",
        "txt_report_skipped_no_alerts": "Relatório não gravado — sessão sem alertas e 'só se houver alertas' está ativo",
        "txt_watcher_started_log": "WatCher iniciado — {mode} — duração da sessão: {s}s",
        "txt_watcher_ending_log": "WatCher a terminar — motivo: {motivo}",
        "rpt_title": "Relatorio WatCher — {date}",
        "rpt_section_session": "Sessao",
        "rpt_start": "Inicio",
        "rpt_end": "Fim",
        "rpt_duration_real": "Duracao real",
        "rpt_duration_configured": "Duracao configurada",
        "rpt_mode": "Modo",
        "rpt_windows_evaluated": "Janelas avaliadas",
        "rpt_section_system": "Sistema",
        "rpt_user": "Utilizador",
        "rpt_os": "Sistema Operativo",
        "rpt_cpu": "CPU",
        "rpt_ram": "RAM",
        "rpt_gpu": "GPU",
        "rpt_vram": "VRAM",
        "rpt_section_summary": "Resumo",
        "rpt_processes_observed": "Processos observados (distintos)",
        "rpt_alerts_total": "Alertas totais",
        "rpt_terminated_auto": "Processos terminados automaticamente",
        "rpt_section_top": "Top processos mais suspeitos",
        "rpt_no_alerts": "Sem alertas nesta sessao.",
        "rpt_col_num": "#",
        "rpt_col_process": "Processo",
        "rpt_col_alerts": "Nº alertas",
        "rpt_col_pid": "PID",
        "rpt_col_path": "Caminho",
        "rpt_col_reason_all": "Todos os motivos",
        "rpt_col_reason_last": "Ultimo motivo",
        "rpt_section_timeline": "Linha temporal de alertas",
        "rpt_col_time": "Hora",
        "rpt_col_reason": "Motivo",
        "rpt_png_title": "WatCher — Relatório de Sessão",
        "rpt_png_activity": "Atividade suspeita da sessão",
        "rpt_png_detail": "Detalhe",
        "rpt_png_timeline": "Linha temporal",
        "rpt_png_footer": "Gerado por OniXProtect · WatCher — {date}",
        "rpt_alert_types": "Tipos de alerta",
        "rpt_col_reason_all_short": "(todos)",
        "rpt_col_reason_last_short": "(último)",
        "rpt_not_detected": "Não detectada",
        "rpt_cat_terminated": "Terminado automaticamente",
        "rpt_cat_conns": "Ligações suspeitas",
        "rpt_cat_discord_files": "Acesso a ficheiros Discord",
        "rpt_cat_keyword": "Keyword suspeita",
        "rpt_cat_location": "Localização suspeita",
        "rpt_cat_ephemeral": "Processo efémero",
        "rpt_cat_service": "Serviço novo",
        "rpt_cat_parent": "Processo-pai suspeito",
        "rpt_cat_files_open": "Ficheiros abertos",
        "rpt_cat_other": "Outro",
        "cli_logs_label": "Logs",
        "lvl_alert": "ALERTA",
        "txt_suspicious_service": "!!! WatCher - Serviço Suspeito",
        "txt_suspicious_behavior": "!!! WatCher - Comportamento suspeito",
        "txt_kill_marker": "PROCESSO TERMINADO AUTOMATICAMENTE",
    },
    "en": {
        "cli_watcher_title": "Process WatCher (ShielD Project)",
        "cli_watcher_started": "WatCher started — watchdog mode",
        "cli_watcher_session_duration": "Session duration: {s}s — the WatCher stops by itself at the end (same as the Stop button)",
        "cli_watcher_mode_continuous": "Continuous mode: evaluates and logs every {c}s during the session",
        "cli_watcher_mode_session": "Session mode: only evaluates and logs at the END of the session — alerts/auto-response only fire at that point",
        "cli_watcher_report_status": "Report at session end: {status}",
        "cli_watcher_report_active": "on",
        "cli_watcher_report_off": "off",
        "cli_watcher_monitoring": "Monitoring: processes + Windows services + Discord webhooks",
        "cli_watcher_autokill_active": "Active response (terminate process on webhook signal): ON",
        "cli_watcher_autokill_off": "Active response (terminate process on webhook signal): off",
        "cli_watcher_ending": "WatCher stopping — {motivo}.",
        "cli_watcher_reason_manual": "stopped manually",
        "cli_watcher_reason_deadline": "session duration reached",
        "cli_watcher_report_line": "Report: {path}",
        "cli_watcher_top_line": "Top table: {path}",
        "txt_baseline_start": "Establishing Windows services baseline...",
        "txt_baseline_done": "Baseline: {n} known services",
        "txt_scan_slow": "Scan took {dt}s (expected ~{fp}s) — may delay the checkpoint",
        "txt_final_eval_fail": "Final evaluation failed: {err}",
        "txt_report_saved": "Report saved: {name}",
        "txt_report_save_fail": "Failed to save session report: {err}",
        "txt_report_skipped_no_alerts": "Report not saved — session had no alerts and 'only if alerts' is on",
        "txt_watcher_started_log": "WatCher started — {mode} — session duration: {s}s",
        "txt_watcher_ending_log": "WatCher stopping — reason: {motivo}",
        "rpt_title": "WatCher Report — {date}",
        "rpt_section_session": "Session",
        "rpt_start": "Start",
        "rpt_end": "End",
        "rpt_duration_real": "Actual duration",
        "rpt_duration_configured": "Configured duration",
        "rpt_mode": "Mode",
        "rpt_windows_evaluated": "Windows evaluated",
        "rpt_section_system": "System",
        "rpt_user": "User",
        "rpt_os": "Operating System",
        "rpt_cpu": "CPU",
        "rpt_ram": "RAM",
        "rpt_gpu": "GPU",
        "rpt_vram": "VRAM",
        "rpt_section_summary": "Summary",
        "rpt_processes_observed": "Processes observed (distinct)",
        "rpt_alerts_total": "Total alerts",
        "rpt_terminated_auto": "Automatically terminated processes",
        "rpt_section_top": "Top most suspicious processes",
        "rpt_no_alerts": "No alerts in this session.",
        "rpt_col_num": "#",
        "rpt_col_process": "Process",
        "rpt_col_alerts": "Alert count",
        "rpt_col_pid": "PID",
        "rpt_col_path": "Path",
        "rpt_col_reason_all": "All reasons",
        "rpt_col_reason_last": "Last reason",
        "rpt_section_timeline": "Alert timeline",
        "rpt_col_time": "Time",
        "rpt_col_reason": "Reason",
        "rpt_png_title": "WatCher — Session Report",
        "rpt_png_activity": "Suspicious session activity",
        "rpt_png_detail": "Detail",
        "rpt_png_timeline": "Timeline",
        "rpt_png_footer": "Generated by OniXProtect · WatCher — {date}",
        "rpt_alert_types": "Alert types",
        "rpt_col_reason_all_short": "(all)",
        "rpt_col_reason_last_short": "(last)",
        "rpt_not_detected": "Not detected",
        "rpt_cat_terminated": "Automatically terminated",
        "rpt_cat_conns": "Suspicious connections",
        "rpt_cat_discord_files": "Discord file access",
        "rpt_cat_keyword": "Suspicious keyword",
        "rpt_cat_location": "Suspicious location",
        "rpt_cat_ephemeral": "Ephemeral process",
        "rpt_cat_service": "New service",
        "rpt_cat_parent": "Suspicious parent process",
        "rpt_cat_files_open": "Open files",
        "rpt_cat_other": "Other",
        "cli_logs_label": "Logs",
        "lvl_alert": "ALERT",
        "txt_suspicious_service": "!!! WatCher - Suspicious Service",
        "txt_suspicious_behavior": "!!! WatCher - Suspicious behavior",
        "txt_kill_marker": "PROCESS AUTOMATICALLY TERMINATED",
    },
}

def _load_cli_lang(code: str) -> dict:
    fname = "LangEn.ini" if code == "en" else "LangPt.ini"
    f = LANG_DIR / fname
    defaults = _DEFAULT_CLI_STRINGS.get(code, _DEFAULT_CLI_STRINGS["pt"])
    try:
        import configparser
        cp = configparser.ConfigParser()
        if f.exists():
            cp.read(f, encoding="utf-8")
        if cp.has_section("Strings"):
            merged = dict(defaults)
            merged.update({k: v for k, v in cp["Strings"].items() if k in defaults})
            return merged
    except Exception:
        pass
    return defaults

CLI_LANG = _DEFAULT_CLI_STRINGS["pt"]  # reatribuido no __main__ conforme --lang

SCAN_INTERVAL = 2  # segundos entre scans (usado como fallback se --interval nao for passado)
FAST_POLL = 1.5  # cadencia fixa do scan de processos (deteccao de efemeros) — NAO configuravel,
                 # tem de ser curta para conseguir apanhar processos que vivem poucos segundos
AUTO_KILL_DEFAULT = False  # so muda via --autokill; por seguranca comeca desligado

# Caminhos sensiveis do Discord
DISCORD_SENSITIVE_PATHS = [
    "discord\\local storage",
    "discord\\session storage",
    "discord\\webstorage",
    "discord\\local state",
    "discord\\network",
    "discord\\cookies",
    "discordptb\\",
    "discordcanary\\",
]

# Keywords suspeitas em nomes/cmdlines
# (evitamos palavras muito comuns como 'dump' para reduzir falsos positivos)
SUS_KEYWORDS = [
    "token grab", "token stealer", "token logger",
    "discord token", "discord grab", "discord steal",
    "grabber", "stealer", "tokenlogger",
    "inject", "hook",
    "leveldb", "webhook",
]

# Localizacoes suspeitas
# APENAS pastas verdadeiramente suspeitas, nao "onedrive" ou "desktop"
SUS_LOCATIONS = [
    "\\temp\\",          # Temp do sistema
    "\\appdata\\local\\temp\\",  # Temp do user
    "\\downloads\\",     # Downloads (comum para malware)
    "\\public\\",        # Pasta publica
]

# Processos legitimos a ignorar
SAFE_PROCESSES = {
    "discord.exe", "discordptb.exe", "discordcanary.exe",
    "discorddevelopment.exe",
    "system idle process", "system",
    "csrss.exe", "winlogon.exe", "services.exe", "lsass.exe",
    "svchost.exe", "smss.exe", "wininit.exe", "dwm.exe",
    "explorer.exe", "taskmgr.exe", "taskhostw.exe", "sihost.exe",
    "ctfmon.exe", "fontdrvhost.exe", "runtimebroker.exe",
    "shellexperiencehost.exe", "searchapp.exe", "searchindexer.exe",
    "startmenuexperiencehost.exe", "textinputhost.exe",
    "securityhealthsystray.exe", "securityhealthservice.exe",
    "applicationframehost.exe", "systemsettings.exe",
    "msmpeng.exe", "spoolsv.exe", "conhost.exe",
    "wlms.exe", "audiodg.exe", "wudfhost.exe",
    "cmd.exe", "powershell.exe", "bash.exe", "typeperf.exe",
    "code.exe", "obsidian.exe", "windows terminal.exe",
    "steam.exe", "telegram.exe", "spotify.exe",
    "firefox.exe", "chrome.exe", "msedge.exe", "opera.exe",
    "onedrive.exe", "onedrive.sync.service.exe", "filecoauth.exe",
    "steamwebhelper.exe", "steamservice.exe", "gamebar.exe",
    "discordshield.exe", "shield.py", "watcher.py", "onixprotect_shield.py", "onixprotect_watcher.py",
    "sleep.exe", "timeout.exe", "waitfor.exe",  # bash/builtins
}

# ============================================================
# NOTIFICACOES
# ============================================================
def show_toast(title: str, body: str):
    ps_code = f'''
    Add-Type -AssemblyName System.Windows.Forms
    $balloon = New-Object System.Windows.Forms.NotifyIcon
    $balloon.Icon = [System.Drawing.SystemIcons]::Warning
    $balloon.BalloonTipTitle = "{title}"
    $balloon.BalloonTipText = "{body}"
    $balloon.BalloonTipIcon = "Warning"
    $balloon.Visible = $true
    $balloon.ShowBalloonTip(8000)
    Start-Sleep -Seconds 9
    $balloon.Dispose()
    '''
    try:
        subprocess.Popen(
            ["powershell", "-NoProfile", "-Command", ps_code],
            creationflags=subprocess.CREATE_NO_WINDOW
        )
    except Exception:
        pass


def show_popup(title: str, body: str):
    """MessageBox bloqueante para alertas criticos."""
    try:
        ctypes.windll.user32.MessageBoxW(0, body, f"[ShielD WatCher] {title}", 0x30)
    except Exception:
        pass


# ============================================================
# LOGGING
# ============================================================
class Logger:
    def __init__(self, name: str):
        self.name = name
        self._file = None
        self._blocked_file = None
        self._date = None

    def _rotate(self):
        today = datetime.now().strftime("%Y-%m-%d")
        if today != self._date:
            self._date = today
            self._file = LOG_DIR / f"processes_{today}.log"
            self._blocked_file = LOG_DIR / f"watcher_alerts_{today}.log"

    def _truncate(self, filepath, max_lines=500):
        """Mantem apenas as ultimas N linhas do ficheiro."""
        try:
            if not os.path.exists(filepath): return
            with open(filepath, "r", encoding="utf-8") as f:
                lines = f.readlines()
            if len(lines) > max_lines:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.writelines(lines[-max_lines:])
        except Exception:
            pass

    def log(self, level: str, msg: str):
        self._rotate()
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        line = f"[{ts}] {level:7s} | {msg}"
        print(line, flush=True)
        with open(self._file, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        self._truncate(self._file)

    def alert(self, threat_type: str, process_info: dict, reason: str):
        self._rotate()
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = {
            "timestamp": ts,
            "type": threat_type,
            "process": process_info.get("name", "unknown"),
            "pid": process_info.get("pid", 0),
            "exe": process_info.get("exe", ""),
            "cmdline": process_info.get("cmdline", ""),
            "reason": reason,
        }
        with open(self._blocked_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")


# ============================================================
# NETWORK MONITOR
# ============================================================
def get_active_connections() -> list[dict]:
    """Lista conexoes de rede ativas."""
    conns = []
    try:
        for conn in psutil.net_connections(kind="inet"):
            if conn.status == "ESTABLISHED" and conn.raddr:
                try:
                    proc = psutil.Process(conn.pid) if conn.pid else None
                    proc_name = proc.name() if proc else "unknown"
                except Exception:
                    proc_name = "unknown"
                conns.append({
                    "pid": conn.pid,
                    "process": proc_name,
                    "local": f"{conn.laddr.ip}:{conn.laddr.port}" if conn.laddr else "",
                    "remote": f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else "",
                    "status": conn.status,
                })
    except Exception:
        pass
    return conns


def flag_suspicious_connections(conns: list[dict]) -> list[dict]:
    """Flag conexoes para IPs/portas suspeitas."""
    flagged = []
    sus_ports = {4444, 5555, 6666, 7777, 8888, 9999, 1337, 31337,  # Meterpreter/C2
                 8080, 8443, 9001, 9002}  # Web alternativas
    for c in conns:
        if c["remote"]:
            port = int(c["remote"].split(":")[-1]) if ":" in c["remote"] else 0
            # Portas suspeitas com processos nao-browser
            if port in sus_ports and c["process"].lower() not in {"chrome.exe", "msedge.exe", "firefox.exe", "opera.exe"}:
                flagged.append(c)
    return flagged


# Grabbers exfiltram o token roubado enviando-o para um webhook do Discord
# controlado pelo atacante (discord.com/api/webhooks/...). E dificil ver o
# path exato do pedido HTTPS sem inspecionar o trafego, mas conseguimos ver
# a que IP/porta um processo se liga -- por isso: um processo que NAO e o
# proprio Discord nem um browser, a ligar-se ao IP do discord.com na porta
# 443, e um sinal forte de exfiltracao de token via webhook.
DISCORD_HOSTNAMES = ["discord.com", "discordapp.com"]
DISCORD_CLIENT_PROCESSES = {"discord.exe", "discordptb.exe", "discordcanary.exe", "discorddevelopment.exe"}
BROWSER_PROCESSES = {"chrome.exe", "msedge.exe", "firefox.exe", "opera.exe"}


def resolve_discord_ips() -> set:
    """Resolve os IPs atuais do discord.com/discordapp.com (podem mudar, e CDN).
    Timeout curto -- isto e chamado a partir de uma thread de fundo, mas mesmo
    assim nao vale a pena deixar ficar pendurado indefinidamente se o DNS
    estiver lento/em baixo."""
    ips = set()
    old_timeout = socket.getdefaulttimeout()
    socket.setdefaulttimeout(2.0)
    try:
        for host in DISCORD_HOSTNAMES:
            try:
                _, _, addrs = socket.gethostbyname_ex(host)
                ips.update(addrs)
            except Exception:
                pass
    finally:
        socket.setdefaulttimeout(old_timeout)
    return ips


def flag_discord_webhook_traffic(conns: list[dict], discord_ips: set) -> list[dict]:
    """Processos a ligar-se ao Discord (porta 443) que NAO sao o cliente Discord
    nem um browser -- possivel exfiltracao de token via webhook."""
    flagged = []
    if not discord_ips:
        return flagged
    for c in conns:
        if not c["remote"]:
            continue
        ip = c["remote"].split(":")[0]
        port = int(c["remote"].split(":")[-1]) if ":" in c["remote"] else 0
        if ip in discord_ips and port == 443:
            proc_name = (c["process"] or "").lower()
            if proc_name not in DISCORD_CLIENT_PROCESSES and proc_name not in BROWSER_PROCESSES:
                flagged.append(c)
    return flagged


# ============================================================
# SERVICOS DO WINDOWS
# ============================================================
# Malware/grabbers por vezes instalam-se como servico do Windows para
# persistencia (sobrevive a reinicios, corre como SYSTEM). psutil.win_service_iter()
# so funciona no Windows.
def get_services() -> list[dict]:
    services = []
    try:
        for s in psutil.win_service_iter():
            try:
                services.append(s.as_dict())
            except Exception:
                pass
    except Exception:
        pass
    return services


def flag_suspicious_services(services: list[dict], known_names: set) -> list[dict]:
    """Flag: servicos novos desde o arranque, ou com keywords/localizacoes suspeitas."""
    flagged = []
    for s in services:
        name = (s.get("name") or "").lower()
        display = (s.get("display_name") or "").lower()
        binpath = (s.get("binpath") or "").lower()
        reasons = []

        if known_names and name not in known_names:
            reasons.append("servico novo (nao existia no arranque do watcher)")
        for kw in SUS_KEYWORDS:
            if kw in name or kw in display or kw in binpath:
                reasons.append(f"keyword suspeita ('{kw}')")
                break
        for loc in SUS_LOCATIONS:
            if loc in binpath:
                reasons.append(f"binario a correr de localizacao suspeita ('{loc}')")
                break

        if reasons:
            flagged.append({"name": s.get("name"), "display_name": s.get("display_name"),
                             "binpath": s.get("binpath"), "status": s.get("status"), "reasons": reasons})
    return flagged


# ============================================================
# INVESTIGACAO — quando um processo/servico e assinalado, reune mais
# evidencia sobre ELE especificamente antes de reportar (nao e so
# comparar com padroes; e ir a fundo naquele caso concreto).
# ============================================================
def investigate_process(pid: int) -> dict:
    """Reune contexto adicional sobre um processo suspeito: quem o lancou (pai),
    que ligacoes de rede tem abertas, quantos ficheiros tem abertos."""
    evidence = {"parent": None, "connections": [], "open_files": None}
    try:
        proc = psutil.Process(pid)
        try:
            parent = proc.parent()
            if parent:
                evidence["parent"] = f"{parent.name()} (PID {parent.pid})"
        except Exception:
            pass
        try:
            conn_fn = getattr(proc, "net_connections", None) or proc.connections
            conns = conn_fn(kind="inet")
            evidence["connections"] = [
                f"{c.raddr.ip}:{c.raddr.port}" for c in conns if c.raddr
            ][:5]
        except Exception:
            pass
        try:
            evidence["open_files"] = len(proc.open_files())
        except Exception:
            pass
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass
    return evidence


# ============================================================
# PROCESS WATCHER — modo watchdog
# ============================================================
# Ideia: em vez de comparar cada processo com padroes a cada scan (instantaneo,
# repetido), o watcher observa TODOS os processos continuamente (poll rapido,
# FAST_POLL) durante uma janela de tempo (scan_interval, o valor do dropdown),
# vai acumulando o que cada processo fez nesse periodo (acedeu a ficheiros do
# Discord, keyword suspeita, localizacao suspeita, ligacoes de rede, se e
# efemero), e SO NO FIM DA JANELA decide quais processos tiveram comportamento
# estranho e alerta -- com o quadro completo do que aconteceu, nao um instante
# isolado.
class ProcessWatcher:
    def __init__(self, logger: Logger, auto_kill: bool = False):
        self.logger = logger
        self.auto_kill = auto_kill
        self.profiles: dict[int, dict] = {}  # PID -> perfil acumulado na janela atual
        self.known_service_names: set = set()  # populado no arranque (baseline)
        self.discord_ips: set = set()  # resolvido periodicamente (CDN, pode mudar)
        self._dns_thread_running = False
        self._last_net_check = 0.0
        self._last_dns_check = 0.0
        self._last_heartbeat = 0.0
        self._alert_throttle: dict[str, float] = {}  # key -> ultimo alerta
        # Agregacao da sessao inteira (para o relatorio final -- nao se perde
        # quando um processo morre e sai de self.profiles, ao contrario do
        # dict acima que e por janela).
        self.session_seen_names: set = set()
        self.session_windows = 0
        self.session_alert_count = 0
        self.session_kill_count = 0
        self.session_top: dict[str, dict] = defaultdict(lambda: {"alert_count": 0, "reasons": [], "last_pid": None, "exe": ""})
        self.session_alert_log: list[dict] = []

    def _should_alert(self, key: str, cooldown: int = 30) -> bool:
        """Throttle alerts. Max 1 por key a cada N segundos (evita repetir o mesmo alerta janela apos janela)."""
        now = time.time()
        if key in self._alert_throttle and now - self._alert_throttle[key] < cooldown:
            return False
        self._alert_throttle[key] = now
        return True

    def _profile(self, pid: int, proc_info: dict, now: float | None = None) -> dict:
        p = self.profiles.get(pid)
        if not p:
            now = now if now is not None else time.time()
            p = {
                "pid": pid,
                "name": proc_info["name"],
                "exe": proc_info["exe"] or "",
                "cmdline": " ".join(proc_info["cmdline"] or []),
                "first_seen": now,
                "last_seen": now,
                "alive": True,
                "discord_access": None,
                "sus_keyword": None,
                "sus_location": None,
                "sus_conns": [],
                "webhook_conn": None,
            }
            self.profiles[pid] = p
        return p

    def poll(self):
        """Corre a cada FAST_POLL segundos. Observa e acumula -- e regista uma linha
        de atividade periodica, para se ver que esta mesmo a correr (sem listar
        todos os processos, so um resumo + o que for genuinamente novo)."""
        now = time.time()
        current_pids = set()
        non_safe_count = 0

        for proc in psutil.process_iter([
            "pid", "name", "exe", "cmdline", "create_time",
            "username", "cpu_percent", "memory_info"
        ]):
            try:
                pid = proc.info["pid"]
                name = (proc.info["name"] or "").lower()
                current_pids.add(pid)

                if name in SAFE_PROCESSES:
                    continue

                non_safe_count += 1
                exe = (proc.info["exe"] or "").lower()
                cmdline = " ".join(proc.info["cmdline"] or []).lower()
                is_new = pid not in self.profiles

                p = self._profile(pid, proc.info, now)
                p["last_seen"] = now
                p["alive"] = True

                if is_new:
                    self.logger.log("NEW", f"Processo novo: {proc.info['name']} (PID {pid})")
                    self.session_seen_names.add(p["name"])

                # Acumular sinais -- guarda so a primeira ocorrencia de cada tipo na janela
                if p["discord_access"] is None:
                    for pattern in DISCORD_SENSITIVE_PATHS:
                        if pattern in cmdline:
                            p["discord_access"] = pattern
                            break
                if p["sus_keyword"] is None:
                    for kw in SUS_KEYWORDS:
                        if kw in name or kw in cmdline:
                            p["sus_keyword"] = kw
                            break
                if p["sus_location"] is None:
                    for loc in SUS_LOCATIONS:
                        if loc in exe:
                            p["sus_location"] = loc
                            break

            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

        # Linha de atividade -- so um resumo curto (nao lista nomes), a cada ~5s
        # (nao a cada FAST_POLL, senao enche o terminal depressa demais).
        if now - self._last_heartbeat >= 5:
            self._last_heartbeat = now
            self.logger.log("SCAN", f"{len(current_pids)} processos ativos ({non_safe_count} nao-seguros monitorizados)")

        # Marcar quem ja nao esta na lista (morreu desde o ultimo poll)
        for pid, p in self.profiles.items():
            if pid not in current_pids:
                p["alive"] = False

        # Rede: nao vale a pena verificar a cada FAST_POLL (mais pesado) -- de 5 em 5s chega
        # para apanhar ligacoes feitas durante a janela.
        if now - self._last_net_check >= 5:
            self._last_net_check = now

            # Re-resolver os IPs do Discord de vez em quando (CDN, podem mudar).
            # Numa thread de fundo -- se o DNS estiver lento, NAO pode bloquear o
            # poll() e atrasar a janela (era exatamente isto que estava a acontecer).
            if (now - self._last_dns_check >= 120 or not self.discord_ips) and not self._dns_thread_running:
                self._last_dns_check = now
                self._dns_thread_running = True

                def _resolve_bg():
                    try:
                        self.discord_ips = resolve_discord_ips()
                    finally:
                        self._dns_thread_running = False

                threading.Thread(target=_resolve_bg, daemon=True).start()

            conns = get_active_connections()
            for c in flag_suspicious_connections(conns):
                p = self.profiles.get(c["pid"])
                if p and c["remote"] not in p["sus_conns"]:
                    p["sus_conns"].append(c["remote"])

            # Exfiltracao via webhook Discord: processo que nao e o Discord nem um
            # browser a ligar-se ao discord.com -- IOC muito especifico.
            for c in flag_discord_webhook_traffic(conns, self.discord_ips):
                p = self.profiles.get(c["pid"])
                if p and not p["webhook_conn"]:
                    p["webhook_conn"] = c["remote"]

    def scan_services(self):
        """Detetar: compara servicos Windows atuais com o baseline do arranque.
        Investigar: nao aplicavel a servicos (nao tem PID de processo vivo sempre).
        Reportar+Gravar: alerta e regista os que forem novos/suspeitos."""
        services = get_services()
        flagged = flag_suspicious_services(services, self.known_service_names)
        for f in flagged:
            key = f"service_{f['name']}"
            if self._should_alert(key, 300):
                reason_txt = "; ".join(f["reasons"])
                info = {"name": f["display_name"] or f["name"], "pid": 0,
                        "exe": f["binpath"] or "", "cmdline": ""}
                self.logger.alert("SUS_SERVICE", info, reason_txt)
                self.logger.log(
                    CLI_LANG["lvl_alert"],
                    f"SERVICO: {f['display_name'] or f['name']} ({f['status']}) — {reason_txt} — {f['binpath']}"
                )
                show_toast(
                    CLI_LANG["txt_suspicious_service"],
                    f"{f['display_name'] or f['name']}\n{reason_txt}"
                )

    def evaluate_window(self, configured_interval: float, actual_duration: float):
        """Corre no fim de cada janela. configured_interval = valor do dropdown;
        actual_duration = tempo que a janela realmente durou (podem diverger se o
        poll demorar mais que FAST_POLL, ex: sistema com muitos processos ou
        psutil.net_connections() lento)."""
        now = time.time()
        alert_count = 0

        for pid, p in list(self.profiles.items()):
            lifespan = p["last_seen"] - p["first_seen"]
            is_short_lived = (not p["alive"]) and lifespan < 5
            reasons = []

            # "Efemero" e o sinal mais fraco (processos legitimos que vivem
            # poucos segundos sao muito comuns -- instaladores, updaters,
            # scripts de build, utilitarios do Windows). Por isso so entra
            # na lista de razoes se vier acompanhado de PELO MENOS mais um
            # sinal -- nunca dispara um ALERTA sozinho.
            other_signals = bool(
                p["webhook_conn"] or p["discord_access"] or p["sus_keyword"]
                or p["sus_location"] or p["sus_conns"]
            )
            if is_short_lived and other_signals:
                reasons.append(f"efemero (viveu {lifespan:.1f}s)")
            elif is_short_lived:
                # Efemero sozinho, sem mais nenhum sinal: so info em log,
                # nunca ALERTA nem toast.
                self.logger.log(
                    "INFO",
                    f"{p['name']} (PID {pid}) — efemero (viveu {lifespan:.1f}s), sem outros sinais"
                )
            if p["webhook_conn"]:
                reasons.insert(0, f"LIGACAO A WEBHOOK DISCORD ({p['webhook_conn']}) — possivel exfiltracao de token")
            if p["discord_access"]:
                reasons.append(f"acesso a ficheiros Discord ('{p['discord_access']}')")
            if p["sus_keyword"]:
                reasons.append(f"keyword suspeita ('{p['sus_keyword']}')")
            if p["sus_location"]:
                reasons.append(f"a correr de localizacao suspeita ('{p['sus_location']}')")
            if p["sus_conns"]:
                reasons.append(f"ligacoes suspeitas ({', '.join(p['sus_conns'][:3])})")

            if reasons:
                key = f"win_{pid}_{p['name']}"
                if self._should_alert(key, 60):
                    alert_count += 1

                    # INVESTIGAR: antes de reportar, reune mais evidencia sobre
                    # este processo especifico (se ainda estiver vivo).
                    extra = investigate_process(pid) if p["alive"] else {}
                    if extra.get("parent"):
                        reasons.append(f"lancado por: {extra['parent']}")
                    if extra.get("connections"):
                        reasons.append(f"ligado a: {', '.join(extra['connections'])}")
                    if extra.get("open_files") is not None:
                        reasons.append(f"{extra['open_files']} ficheiro(s) aberto(s)")

                    # RESPOSTA ATIVA: so mata o processo automaticamente para o sinal
                    # mais fiavel (ligacao a webhook Discord) -- os outros sinais
                    # (keyword, localizacao, efemero) sao heuristicas com mais risco
                    # de falso positivo, nao chegam para uma acao destrutiva sozinhos.
                    if self.auto_kill and p["webhook_conn"] and p["alive"]:
                        try:
                            target = psutil.Process(pid)
                            target.terminate()
                            try:
                                target.wait(timeout=3)
                            except psutil.TimeoutExpired:
                                target.kill()
                            reasons.append("PROCESSO TERMINADO AUTOMATICAMENTE")
                            self.logger.log("KILL", f"Processo terminado automaticamente: {p['name']} (PID {pid})")
                        except Exception as e:
                            reasons.append(f"falha ao terminar automaticamente ({e})")
                            self.logger.log("KILL_FAIL", f"Falha ao terminar {p['name']} (PID {pid}): {e}")

                    info = {"name": p["name"], "pid": pid, "exe": p["exe"], "cmdline": p["cmdline"]}
                    reason_txt = "; ".join(reasons)

                    # Agregacao da sessao inteira, para o relatorio final.
                    self.session_alert_count += 1
                    st = self.session_top[p["name"]]
                    st["alert_count"] += 1
                    st["reasons"].append(reason_txt)
                    st["last_pid"] = pid
                    st["exe"] = p["exe"] or st.get("exe", "")
                    self.session_alert_log.append({
                        "time": now, "name": p["name"], "pid": pid, "reason": reason_txt,
                    })
                    if "PROCESSO TERMINADO AUTOMATICAMENTE" in reasons:
                        self.session_kill_count += 1

                    # REPORTAR + GRAVAR
                    self.logger.alert("WINDOW_BEHAVIOR", info, reason_txt)
                    self.logger.log(
                        CLI_LANG["lvl_alert"],
                        f"{p['name']} (PID {pid}) — {reason_txt} — observado durante {lifespan:.1f}s"
                    )
                    show_toast(
                        CLI_LANG["txt_suspicious_behavior"],
                        f"{p['name']} (PID {pid})\n{reason_txt}"
                    )

            # Fim da janela: quem morreu sai do tracking; quem continua vivo
            # mantem-se, mas os sinais pontuais resetam para a proxima janela
            # (senao o mesmo alerta repetia-se janela apos janela so por continuar aberto).
            if not p["alive"]:
                del self.profiles[pid]
            else:
                p["discord_access"] = None
                p["sus_keyword"] = None
                p["sus_location"] = None
                p["sus_conns"] = []
                p["webhook_conn"] = None

        # Linha SEMPRE visivel no fim da janela -- mostra a duracao REAL medida vs
        # a definida no dropdown, para se conseguir confirmar/detetar atrasos.
        drift = actual_duration - configured_interval
        drift_txt = f" (atraso de {drift:.1f}s)" if drift > 1 else ""
        self.session_windows += 1
        self.logger.log(
            "WINDOW",
            f"Janela concluida — durou {actual_duration:.1f}s, definido {configured_interval:.0f}s{drift_txt} "
            f"— {len(self.profiles)} processos em observacao, {alert_count} alerta(s)"
        )

    @staticmethod
    def _gpu_vram_from_registry(gpu_name: str):
        """O WMI Win32_VideoController.AdapterRAM e um DWORD de 32 bits --
        satura/embrulha para qualquer GPU com 4GB+ de VRAM. O valor certo
        (64 bits) mora no registo, na chave da classe dos adaptadores de
        video, campo HardwareInformation.qwMemorySize."""
        try:
            import winreg
            base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as root:
                i = 0
                while True:
                    try:
                        sub = winreg.EnumKey(root, i)
                    except OSError:
                        break
                    i += 1
                    if not sub.isdigit():
                        continue
                    try:
                        with winreg.OpenKey(root, sub) as k:
                            desc, _ = winreg.QueryValueEx(k, "DriverDesc")
                            if desc.strip() != gpu_name.strip():
                                continue
                            size, _ = winreg.QueryValueEx(k, "HardwareInformation.qwMemorySize")
                            return int(size)
                    except OSError:
                        continue
        except Exception:
            pass
        return None

    def _gather_system_info(self) -> dict:
        """Recolha pontual de specs para o relatorio -- utilizador, computador,
        SO, CPU, RAM, GPU(s)/VRAM. Nunca rebenta -- qualquer falha fica "?"."""
        info = {
            "user": os.environ.get("USERNAME", "?"),
            "computer": os.environ.get("COMPUTERNAME", "?"),
            "os": "?", "cpu": "?", "cpu_cores": "?", "ram": "?", "gpus": [],
        }
        try:
            info["os"] = f"{platform.system()} {platform.release()} (build {platform.version()})"
        except Exception:
            pass
        try:
            out = subprocess.check_output(
                'wmic cpu get Name /format:csv', shell=True, text=True, timeout=5,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            lines = [l.strip() for l in out.strip().split("\n") if l.strip() and "," in l][1:]
            info["cpu"] = lines[0].split(",")[1].strip() if lines else platform.processor() or "?"
        except Exception:
            info["cpu"] = platform.processor() or "?"
        try:
            info["cpu_cores"] = f"{psutil.cpu_count(logical=False)}C/{psutil.cpu_count(logical=True)}T"
            mem = psutil.virtual_memory()
            info["ram"] = f"{mem.total // (1024 ** 3):.0f} GB"
        except Exception:
            pass
        try:
            out = subprocess.check_output(
                'wmic path Win32_VideoController get Name,AdapterRAM /format:csv', shell=True, text=True, timeout=5,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            rows = [l.strip() for l in out.strip().split("\n") if l.strip()]
            if rows:
                header = [h.strip() for h in rows[0].split(",")]
                idx_name = header.index("Name") if "Name" in header else None
                idx_ram = header.index("AdapterRAM") if "AdapterRAM" in header else None
                for l in rows[1:]:
                    parts = l.split(",")
                    if idx_name is None or idx_name >= len(parts) or not parts[idx_name].strip():
                        continue
                    name = parts[idx_name].strip()
                    vram_bytes = None
                    if idx_ram is not None and idx_ram < len(parts):
                        try: vram_bytes = int(parts[idx_ram].strip())
                        except Exception: vram_bytes = None
                    reg_bytes = self._gpu_vram_from_registry(name)
                    if reg_bytes:
                        vram_bytes = reg_bytes
                    vram = f"{vram_bytes // (1024 ** 3):.0f} GB" if vram_bytes else "?"
                    info["gpus"].append({"name": name, "vram": vram})
        except Exception:
            pass
        if not info["gpus"]:
            info["gpus"] = [{"name": CLI_LANG["rpt_not_detected"], "vram": "?"}]
        return info

    def generate_report(self, session_start: float, session_end: float, mode_label: str,
                         configured_interval: float, docs_dir: Path, reports_dir: Path,
                         include_summary: bool = True, include_top: bool = True,
                         include_details: bool = False, include_all_reasons: bool = False):
        """Gera o relatorio da sessao: .md estruturado (Data\\Docs) + (opcional)
        imagem .png (Data\\Reports) com resumo, grafico de barras e tabela dos
        processos mais suspeitos. Chamado sempre que o WatCher para -- seja
        pelo tempo definido, seja pelo botao Parar. include_summary/include_top
        controlam as seccoes principais; include_details acrescenta PID +
        caminho do executavel; include_all_reasons mostra todos os motivos
        distintos observados em vez de so o ultimo (as seccoes de Sessao/motivo
        ficam sempre, sao o minimo para identificar a sessao)."""
        docs_dir.mkdir(parents=True, exist_ok=True)
        reports_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.fromtimestamp(session_end).strftime("%Y%m%d_%H%M%S")
        duration = session_end - session_start
        top_sorted = sorted(self.session_top.items(), key=lambda kv: kv[1]["alert_count"], reverse=True)[:10]
        sys_info = self._gather_system_info()
        L = CLI_LANG

        # --- Markdown (Data\Docs) ---
        md_path = docs_dir / f"watcher_report_{ts}.md"
        lines = [
            f"# {L['rpt_title'].format(date=datetime.fromtimestamp(session_end).strftime('%Y-%m-%d %H:%M:%S'))}",
            "",
            f"## {L['rpt_section_session']}",
            f"- {L['rpt_start']}: {datetime.fromtimestamp(session_start).strftime('%Y-%m-%d %H:%M:%S')}",
            f"- {L['rpt_end']}: {datetime.fromtimestamp(session_end).strftime('%Y-%m-%d %H:%M:%S')}",
            f"- {L['rpt_duration_real']}: {duration:.0f}s",
            f"- {L['rpt_duration_configured']}: {configured_interval:.0f}s",
            f"- {L['rpt_mode']}: {mode_label}",
            f"- {L['rpt_windows_evaluated']}: {self.session_windows}",
            "",
            f"## 🖥️ {L['rpt_section_system']}",
            f"- 👤 {L['rpt_user']}: {sys_info['user']} (`{sys_info['computer']}`)",
            f"- 🪟 {L['rpt_os']}: {sys_info['os']}",
            f"- 🧠 {L['rpt_cpu']}: {sys_info['cpu']} ({sys_info['cpu_cores']})",
            f"- 💾 {L['rpt_ram']}: {sys_info['ram']}",
        ]
        for g in sys_info["gpus"]:
            lines.append(f"- 🎮 {L['rpt_gpu']}: {g['name']} — {L['rpt_vram']}: {g['vram']}")
        if include_summary:
            lines += [
                "",
                f"## {L['rpt_section_summary']}",
                f"- {L['rpt_processes_observed']}: {len(self.session_seen_names)}",
                f"- {L['rpt_alerts_total']}: {self.session_alert_count}",
                f"- {L['rpt_terminated_auto']}: {self.session_kill_count}",
            ]
        if include_top:
            lines += ["", f"## {L['rpt_section_top']}"]
            if top_sorted:
                header = [L["rpt_col_num"], L["rpt_col_process"], L["rpt_col_alerts"]]
                if include_details:
                    header += [L["rpt_col_pid"], L["rpt_col_path"]]
                header += [L["rpt_col_reason_all"] if include_all_reasons else L["rpt_col_reason_last"]]
                lines.append("")
                lines.append("| " + " | ".join(header) + " |")
                lines.append("|" + "---|" * len(header))
                for i, (name, data) in enumerate(top_sorted, 1):
                    if include_all_reasons:
                        seen, uniq = set(), []
                        for r in data["reasons"]:
                            if r not in seen:
                                seen.add(r); uniq.append(r)
                        reason_txt = " ~ ".join(uniq)
                    else:
                        reason_txt = data["reasons"][-1] if data["reasons"] else ""
                    if len(reason_txt) > 120:
                        reason_txt = reason_txt[:117] + "..."
                    reason_txt = reason_txt.replace("|", "/")
                    row = [str(i), name, str(data["alert_count"])]
                    if include_details:
                        row += [str(data.get("last_pid") or ""), (data.get("exe") or "").replace("|", "/")]
                    row += [reason_txt]
                    lines.append("| " + " | ".join(row) + " |")
            else:
                lines.append("")
                lines.append(L["rpt_no_alerts"])

            if self.session_alert_log:
                lines += ["", f"## {L['rpt_section_timeline']}"]
                lines.append("")
                lines.append(f"| {L['rpt_col_time']} | {L['rpt_col_process']} | {L['rpt_col_pid']} | {L['rpt_col_reason']} |")
                lines.append("|---|---|---|---|")
                for ev in self.session_alert_log:
                    reason_txt = ev["reason"].replace("|", "/")
                    if len(reason_txt) > 120:
                        reason_txt = reason_txt[:117] + "..."
                    hora = datetime.fromtimestamp(ev["time"]).strftime("%H:%M:%S")
                    lines.append(f"| {hora} | {ev['name']} | {ev['pid']} | {reason_txt} |")
        md_path.write_text("\n".join(lines), encoding="utf-8")

        # --- PNG (Data\Reports, só se a tabela top estiver incluida) ---
        png_path = None
        if include_top:
            png_path = reports_dir / f"watcher_top_{ts}.png"
            try:
                self._render_report_png(
                    png_path, session_start, session_end, mode_label, top_sorted,
                    include_summary=include_summary, include_details=include_details,
                    include_all_reasons=include_all_reasons, sys_info=sys_info)
            except Exception as e:
                self.logger.log("WARN", f"Falha ao gerar imagem do relatorio: {e}")
                png_path = None

        return md_path, png_path

    @classmethod
    def _reason_categories(cls):
        """As CHAVES de deteção sao sempre em PT (vocabulario interno fixo,
        gerado por reasons.append() em evaluate_window() -- nao muda com o
        idioma da app). Os ROTULOS mostrados ja vem traduzidos do CLI_LANG."""
        L = CLI_LANG
        return [
            ("PROCESSO TERMINADO AUTOMATICAMENTE", L["rpt_cat_terminated"]),
            ("ligacoes suspeitas", L["rpt_cat_conns"]),
            ("ligado a:", L["rpt_cat_conns"]),
            ("acesso a ficheiros Discord", L["rpt_cat_discord_files"]),
            ("keyword suspeita", L["rpt_cat_keyword"]),
            ("localizacao suspeita", L["rpt_cat_location"]),
            ("efemero", L["rpt_cat_ephemeral"]),
            ("servico novo", L["rpt_cat_service"]),
            ("lancado por:", L["rpt_cat_parent"]),
            ("ficheiro(s) aberto(s)", L["rpt_cat_files_open"]),
        ]

    @classmethod
    def _categorize_reason(cls, reason_txt: str) -> list[str]:
        """Devolve as categorias (podem ser mais que uma) que um texto de
        motivo cobre, usando o vocabulario fixo de reasons.append() do
        evaluate_window(). Sem correspondencia -> categoria 'Outro'."""
        cats = [label for key, label in cls._reason_categories() if key.lower() in reason_txt.lower()]
        return cats or [CLI_LANG["rpt_cat_other"]]

    def _render_report_png(self, png_path: Path, session_start: float, session_end: float,
                            mode_label: str, top_sorted, include_summary: bool = True,
                            include_details: bool = False, include_all_reasons: bool = False,
                            sys_info: dict | None = None):
        """Imagem do relatorio da sessao -- o conteudo cresce conforme as
        opcoes marcadas: cabecalho (sempre), cartoes de sistema (specs da
        maquina), cartoes de resumo (include_summary), repartição por tipo
        de alerta (sempre que ha alertas), grafico de barras + tabela
        (sempre que ha 'top' -- e' o que chama esta funcao), colunas extra
        de PID/caminho na tabela (include_details), linha temporal dos
        alertas (sempre que a sessao teve alertas), e um rodape no fim."""
        from PIL import Image, ImageDraw, ImageFont
        from collections import Counter

        L = CLI_LANG
        width = 960
        pad = 20
        bg = (15, 23, 42)
        card_bg = (23, 35, 60)
        row_bg_a, row_bg_b = (20, 30, 52), (17, 26, 46)
        cyan, white, grey, green, red = (79, 209, 255), (230, 236, 245), (150, 165, 185), (86, 211, 145), (240, 100, 100)
        purple, orange = (177, 140, 245), (240, 170, 90)
        bar_bg = (35, 48, 78)
        palette = [cyan, purple, orange, green, red, (240, 210, 90), (110, 190, 230), (210, 130, 200)]

        def _font(size, bold=False):
            for name in (("segoeuib.ttf" if bold else "segoeui.ttf"), ("arialbd.ttf" if bold else "arial.ttf")):
                try:
                    return ImageFont.truetype(name, size)
                except Exception:
                    continue
            return ImageFont.load_default()

        f_title, f_sub, f_head, f_cell, f_big, f_foot = _font(24, True), _font(13), _font(14, True), _font(13), _font(22, True), _font(11)

        def _icon_user(draw, cx, cy, r, color):
            draw.ellipse([cx - r, cy - r * 1.3, cx + r, cy - r * 1.3 + r * 1.1], fill=color)  # cabeca
            draw.pieslice([cx - r * 1.3, cy - r * 0.3, cx + r * 1.3, cy + r * 1.8], 180, 360, fill=color)  # ombros

        def _icon_windows(draw, cx, cy, r, colors4):
            g = r * 0.18
            s = r * 0.85
            coords = [(-1, -1), (0, -1), (-1, 0), (0, 0)]
            for (dx, dy), c in zip(coords, colors4):
                x0, y0 = cx + dx * s + (g if dx == 0 else 0), cy + dy * s + (g if dy == 0 else 0)
                x1, y1 = x0 + s - g, y0 + s - g
                draw.rectangle([x0, y0, x1, y1], fill=c)

        def _icon_cpu(draw, cx, cy, r, color):
            draw.rectangle([cx - r, cy - r, cx + r, cy + r], fill=color)
            draw.rectangle([cx - r * 0.5, cy - r * 0.5, cx + r * 0.5, cy + r * 0.5], fill=bg)
            for i in (-1, 0, 1):
                draw.line([(cx + i * r * 0.5, cy - r), (cx + i * r * 0.5, cy - r * 1.4)], fill=color, width=2)
                draw.line([(cx + i * r * 0.5, cy + r), (cx + i * r * 0.5, cy + r * 1.4)], fill=color, width=2)
                draw.line([(cx - r, cy + i * r * 0.5), (cx - r * 1.4, cy + i * r * 0.5)], fill=color, width=2)
                draw.line([(cx + r, cy + i * r * 0.5), (cx + r * 1.4, cy + i * r * 0.5)], fill=color, width=2)

        def _icon_ram(draw, cx, cy, r, color):
            draw.rectangle([cx - r * 1.3, cy - r * 0.7, cx + r * 1.3, cy + r * 0.7], fill=color)
            for i in range(-2, 3):
                x = cx + i * r * 0.45
                draw.rectangle([x - 3, cy + r * 0.7, x + 3, cy + r * 1.1], fill=color)

        def _icon_gpu(draw, cx, cy, r, color):
            draw.rounded_rectangle([cx - r * 1.4, cy - r * 0.9, cx + r * 1.4, cy + r * 0.9], radius=6, fill=color)
            draw.ellipse([cx - r * 0.5, cy - r * 0.5, cx + r * 0.5, cy + r * 0.5], outline=bg, width=3)
            draw.ellipse([cx - r * 0.12, cy - r * 0.12, cx + r * 0.12, cy + r * 0.12], fill=bg)

        def _icon_vram(draw, cx, cy, r, color):
            draw.rounded_rectangle([cx - r, cy - r * 1.2, cx + r, cy + r * 1.2], radius=4, fill=color)
            for i in (-1, 0, 1):
                draw.line([(cx - r * 0.6, cy + i * r * 0.5), (cx + r * 0.6, cy + i * r * 0.5)], fill=bg, width=2)

        _measure_img = Image.new("RGB", (10, 10))
        _measure_draw = ImageDraw.Draw(_measure_img)

        def _wrap(text, font, max_width):
            words = text.split(" ")
            lines, cur = [], ""
            for w in words:
                trial = (cur + " " + w).strip()
                if _measure_draw.textlength(trial, font=font) <= max_width or not cur:
                    cur = trial
                else:
                    lines.append(cur)
                    cur = w
            if cur:
                lines.append(cur)
            return lines

        rows = top_sorted or []
        max_alerts = max((d["alert_count"] for _, d in rows), default=1) or 1
        timeline = self.session_alert_log[-25:]  # os 25 mais recentes -- o resto fica so no .md

        periodo = (f"{datetime.fromtimestamp(session_start).strftime('%Y-%m-%d %H:%M:%S')} — "
                   f"{datetime.fromtimestamp(session_end).strftime('%H:%M:%S')} "
                   f"({session_end - session_start:.0f}s) · {mode_label}")
        periodo_lines = _wrap(periodo, f_sub, width - pad * 2)

        # --- categorias de alerta, contadas a partir da linha temporal completa ---
        cat_counter = Counter()
        for ev in self.session_alert_log:
            for cat in self._categorize_reason(ev["reason"]):
                cat_counter[cat] += 1
        cat_sorted = cat_counter.most_common(8)
        max_cat = max((c for _, c in cat_sorted), default=1) or 1

        # --- alturas das seccoes (para calcular a altura total antecipadamente) ---
        periodo_line_h = 18
        header_h = 40 + periodo_line_h * len(periodo_lines) + 12
        sys_badge_h = 100
        sys_rows = 2  # 6 badges, 3 por linha
        sys_h = (sys_badge_h * sys_rows + 10 * (sys_rows - 1) + 20) if sys_info else 0
        cards_h = 90 if include_summary else 0
        cat_row_h = 24
        cat_h = (36 + cat_row_h * len(cat_sorted) + 10) if cat_sorted else 0
        chart_row_h = 26
        chart_h = 40 + chart_row_h * max(len(rows), 1) + 10 if rows else 60
        table_row_h = 32
        table_header_h = 36
        table_h = 30 + table_header_h + table_row_h * max(len(rows), 1)
        timeline_row_h = 24
        timeline_h = (40 + timeline_row_h * len(timeline) + 10) if timeline else 0
        footer_h = 34
        height = header_h + sys_h + cards_h + cat_h + chart_h + table_h + timeline_h + footer_h + pad * 2 + 30

        img = Image.new("RGB", (width, height), bg)
        draw = ImageDraw.Draw(img)
        y = pad

        # --- Cabecalho ---
        draw.text((pad, y), L["rpt_png_title"], font=f_title, fill=cyan)
        y += 30
        for line in periodo_lines:
            draw.text((pad, y), line, font=f_sub, fill=grey)
            y += periodo_line_h
        y += 16

        # --- Sistema: specs da maquina, com badges e icones coloridos ---
        if sys_info:
            gap = 12
            badge_w = (width - pad * 2 - gap * 2) // 3
            win_colors = [(247, 99, 12), (127, 186, 0), (0, 168, 243), (255, 185, 0)]  # 4 cores do logo Windows
            gpu0 = sys_info["gpus"][0] if sys_info["gpus"] else {"name": "?", "vram": "?"}
            gpu_names = ", ".join(g["name"] for g in sys_info["gpus"]) or "?"
            items = [
                (_icon_user, cyan, L["rpt_user"], sys_info["user"], sys_info["computer"]),
                (_icon_windows, win_colors, L["rpt_os"], sys_info["os"], ""),
                (_icon_cpu, purple, L["rpt_cpu"], sys_info["cpu"], sys_info["cpu_cores"]),
                (_icon_ram, green, L["rpt_ram"], sys_info["ram"], ""),
                (_icon_gpu, orange, L["rpt_gpu"], gpu_names, ""),
                (_icon_vram, red, L["rpt_vram"], gpu0["vram"], ""),
            ]
            row_y = y
            for i, (icon_fn, color, label, value, sub) in enumerate(items):
                col = i % 3
                if col == 0 and i > 0:
                    row_y += sys_badge_h + 10
                x0 = pad + col * (badge_w + gap)
                draw.rounded_rectangle([x0, row_y, x0 + badge_w, row_y + sys_badge_h], radius=8, fill=card_bg)
                icon_fn(draw, x0 + 30, row_y + 32, 14, color)
                draw.text((x0 + 56, row_y + 12), label, font=f_sub, fill=grey)
                val_txt = value if len(value) <= 26 else value[:23] + "..."
                draw.text((x0 + 56, row_y + 30), val_txt, font=f_cell, fill=white)
                if sub:
                    sub_txt = sub if len(sub) <= 30 else sub[:27] + "..."
                    draw.text((x0 + 12, row_y + 68), sub_txt, font=f_foot, fill=grey)
            y = row_y + sys_badge_h + 20

        # --- Cartoes de resumo (opcional) ---
        if include_summary:
            card_w = (width - pad * 2 - 16) // 3
            stats = [
                (str(len(self.session_seen_names)), L["rpt_processes_observed"], white),
                (str(self.session_alert_count), L["rpt_alerts_total"], cyan if self.session_alert_count == 0 else red),
                (str(self.session_kill_count), L["rpt_terminated_auto"], green if self.session_kill_count == 0 else red),
            ]
            for i, (num, label, color) in enumerate(stats):
                x0 = pad + i * (card_w + 8)
                draw.rectangle([x0, y, x0 + card_w, y + cards_h - 10], fill=card_bg)
                draw.text((x0 + 14, y + 12), num, font=f_big, fill=color)
                draw.text((x0 + 14, y + 44), label, font=f_sub, fill=grey)
            y += cards_h

        # --- Tipos de alerta (repartição por categoria) ---
        if cat_sorted:
            draw.text((pad, y), L["rpt_alert_types"], font=f_head, fill=white)
            y += 26
            label_w = 220
            bar_area_w = width - pad * 2 - label_w - 50
            for i, (cat, count) in enumerate(cat_sorted):
                color = palette[i % len(palette)]
                frac = count / max_cat
                bar_w = max(4, int(bar_area_w * frac))
                draw.text((pad, y + 4), cat, font=f_cell, fill=white)
                draw.rectangle([pad + label_w, y, pad + label_w + bar_area_w, y + cat_row_h - 6], fill=bar_bg)
                draw.rectangle([pad + label_w, y, pad + label_w + bar_w, y + cat_row_h - 6], fill=color)
                draw.text((pad + label_w + bar_area_w + 8, y + 4), str(count), font=f_cell, fill=color)
                y += cat_row_h
            y += 14

        # --- Grafico de barras: processos com mais alertas ---
        draw.text((pad, y), L["rpt_png_activity"], font=f_head, fill=white)
        y += 26
        if not rows:
            draw.text((pad, y), L["rpt_no_alerts"], font=f_cell, fill=grey)
            y += 34
        else:
            label_w = 220
            bar_area_w = width - pad * 2 - label_w - 50
            for name, data in rows:
                frac = data["alert_count"] / max_alerts
                bar_w = max(4, int(bar_area_w * frac))
                label = name if len(name) <= 28 else name[:25] + "..."
                draw.text((pad, y + 5), label, font=f_cell, fill=white)
                draw.rectangle([pad + label_w, y, pad + label_w + bar_area_w, y + chart_row_h - 6], fill=bar_bg)
                draw.rectangle([pad + label_w, y, pad + label_w + bar_w, y + chart_row_h - 6], fill=cyan)
                draw.text((pad + label_w + bar_area_w + 8, y + 5), str(data["alert_count"]), font=f_cell, fill=cyan)
                y += chart_row_h
            y += 14

        # --- Tabela detalhada (colunas extra de PID/caminho se include_details) ---
        draw.text((pad, y), L["rpt_png_detail"], font=f_head, fill=white)
        y += 10
        y_table_top = y + 20
        col_name_x = pad + 30
        if include_details:
            col_alerts_x = pad + 260
            col_pid_x = pad + 330
            col_path_x = pad + 400
            col_reason_x = pad + 560
        else:
            col_alerts_x = pad + 300
            col_pid_x = col_path_x = None
            col_reason_x = pad + 380
        draw.rectangle([pad, y_table_top, width - pad, y_table_top + table_header_h], fill=card_bg)
        draw.text((pad + 8, y_table_top + 10), L["rpt_col_num"], font=f_head, fill=grey)
        draw.text((col_name_x, y_table_top + 10), L["rpt_col_process"], font=f_head, fill=grey)
        draw.text((col_alerts_x, y_table_top + 10), "Nº", font=f_head, fill=grey)
        if include_details:
            draw.text((col_pid_x, y_table_top + 10), L["rpt_col_pid"], font=f_head, fill=grey)
            draw.text((col_path_x, y_table_top + 10), L["rpt_col_path"], font=f_head, fill=grey)
        draw.text((col_reason_x, y_table_top + 10), L["rpt_col_reason"] + " " + (L["rpt_col_reason_all_short"] if include_all_reasons else L["rpt_col_reason_last_short"]), font=f_head, fill=grey)
        yy = y_table_top + table_header_h
        if not rows:
            draw.text((pad + 8, yy + 8), L["rpt_no_alerts"], font=f_cell, fill=grey)
            yy += table_row_h
        else:
            for i, (name, data) in enumerate(rows):
                draw.rectangle([pad, yy, width - pad, yy + table_row_h], fill=(row_bg_a if i % 2 == 0 else row_bg_b))
                draw.text((pad + 8, yy + 8), str(i + 1), font=f_cell, fill=white)
                draw.text((col_name_x, yy + 8), name[:28], font=f_cell, fill=white)
                draw.text((col_alerts_x, yy + 8), str(data["alert_count"]), font=f_cell, fill=cyan)
                if include_details:
                    draw.text((col_pid_x, yy + 8), str(data.get("last_pid") or ""), font=f_cell, fill=grey)
                    exe = (data.get("exe") or "")
                    if len(exe) > 22:
                        exe = "..." + exe[-19:]
                    draw.text((col_path_x, yy + 8), exe, font=f_cell, fill=grey)
                if include_all_reasons:
                    seen, uniq = set(), []
                    for r in data["reasons"]:
                        if r not in seen:
                            seen.add(r); uniq.append(r)
                    reason = " ~ ".join(uniq)
                else:
                    reason = data["reasons"][-1] if data["reasons"] else ""
                max_chars = max(10, (width - pad - col_reason_x) // 7)
                if len(reason) > max_chars:
                    reason = reason[:max_chars - 3] + "..."
                draw.text((col_reason_x, yy + 8), reason, font=f_cell, fill=grey)
                yy += table_row_h
        y = yy

        # --- Linha temporal dos alertas (so aparece se a sessao teve alertas) ---
        if timeline:
            y += 24
            draw.text((pad, y), L["rpt_png_timeline"], font=f_head, fill=white)
            y += 30
            for i, ev in enumerate(timeline):
                draw.rectangle([pad, y, width - pad, y + timeline_row_h - 4], fill=(row_bg_a if i % 2 == 0 else row_bg_b))
                hora = datetime.fromtimestamp(ev["time"]).strftime("%H:%M:%S")
                draw.text((pad + 8, y + 4), hora, font=f_cell, fill=cyan)
                draw.text((pad + 80, y + 4), ev["name"][:22], font=f_cell, fill=white)
                reason = ev["reason"]
                max_chars = max(10, (width - pad - (pad + 260)) // 7)
                if len(reason) > max_chars:
                    reason = reason[:max_chars - 3] + "..."
                draw.text((pad + 260, y + 4), reason, font=f_cell, fill=grey)
                y += timeline_row_h

        # --- Rodape ---
        y += 20
        draw.line([(pad, y), (width - pad, y)], fill=card_bg, width=1)
        y += 10
        gerado = L["rpt_png_footer"].format(date=datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        draw.text((pad, y), gerado, font=f_foot, fill=grey)

        img.save(png_path)



# ============================================================
# MAIN
# ============================================================
CHECKPOINT_INTERVAL = 30.0  # cadencia fixa dos checkpoints de log em modo continuo (nao configuravel)

_stop_requested = False
def _handle_stop_signal(signum, frame):
    global _stop_requested
    _stop_requested = True

if __name__ == "__main__":
    # Parse args simples
    scan_interval = SCAN_INTERVAL
    auto_kill = AUTO_KILL_DEFAULT
    lang_code = "pt"
    continuous = False
    save_report = True
    report_summary = True
    report_top = True
    report_only_alerts = False
    report_details = False
    report_all_reasons = False
    for i, arg in enumerate(sys.argv):
        if arg == "--interval" and i + 1 < len(sys.argv):
            try:
                scan_interval = float(sys.argv[i + 1])
            except ValueError:
                pass
        if arg == "--autokill" and i + 1 < len(sys.argv):
            auto_kill = sys.argv[i + 1].strip().lower() in ("1", "true", "yes", "on")
        if arg == "--save-report" and i + 1 < len(sys.argv):
            save_report = sys.argv[i + 1].strip().lower() in ("1", "true", "yes", "on")
        if arg == "--report-summary" and i + 1 < len(sys.argv):
            report_summary = sys.argv[i + 1].strip().lower() in ("1", "true", "yes", "on")
        if arg == "--report-top" and i + 1 < len(sys.argv):
            report_top = sys.argv[i + 1].strip().lower() in ("1", "true", "yes", "on")
        if arg == "--report-only-alerts" and i + 1 < len(sys.argv):
            report_only_alerts = sys.argv[i + 1].strip().lower() in ("1", "true", "yes", "on")
        if arg == "--report-details" and i + 1 < len(sys.argv):
            report_details = sys.argv[i + 1].strip().lower() in ("1", "true", "yes", "on")
        if arg == "--report-all-reasons" and i + 1 < len(sys.argv):
            report_all_reasons = sys.argv[i + 1].strip().lower() in ("1", "true", "yes", "on")
        if arg == "--lang" and i + 1 < len(sys.argv):
            lang_code = sys.argv[i + 1].strip().lower()
        if arg == "--continuous":
            continuous = True

    CLI_LANG = _load_cli_lang(lang_code)

    # Paragem graciosa -- Ctrl+C (consola) e CTRL_BREAK (enviado pela GUI ao
    # parar o WatCher) tem de dar tempo a escrever o relatorio antes de sair,
    # em vez de serem simplesmente mortos. O ficheiro STOP_FLAG e um segundo
    # mecanismo, independente do sinal -- se o CTRL_BREAK falhar por qualquer
    # razao (antivirus, particularidades do Windows, etc.), o loop principal
    # tambem verifica este ficheiro a cada ciclo (no maximo FAST_POLL de atraso).
    signal.signal(signal.SIGINT, _handle_stop_signal)
    if hasattr(signal, "SIGBREAK"):
        signal.signal(signal.SIGBREAK, _handle_stop_signal)
    try:
        STOP_FLAG.unlink(missing_ok=True)
    except Exception:
        pass

    header.print_header(
        DEFAULT_WATCHER_ASCII,
        {"title": CLI_LANG["cli_watcher_title"], "subtitle": ""},
    )

    logger = Logger("watcher")
    watcher = ProcessWatcher(logger, auto_kill=auto_kill)

    # Baseline de servicos -- para so alertar sobre servicos NOVOS depois disto
    logger.log("INFO", CLI_LANG["txt_baseline_start"])
    watcher.known_service_names = {(s.get("name") or "").lower() for s in get_services()}
    logger.log("INFO", CLI_LANG["txt_baseline_done"].format(n=len(watcher.known_service_names)))

    print(f"[*] {CLI_LANG['cli_watcher_started']}", flush=True)
    print(f"[*] {CLI_LANG['cli_watcher_session_duration'].format(s=scan_interval)}", flush=True)
    if continuous:
        print(f"[*] {CLI_LANG['cli_watcher_mode_continuous'].format(c=CHECKPOINT_INTERVAL)}", flush=True)
    else:
        print(f"[*] {CLI_LANG['cli_watcher_mode_session']}", flush=True)
    print(f"[*] {CLI_LANG['cli_watcher_monitoring']}", flush=True)
    print(f"[*] {CLI_LANG['cli_watcher_autokill_active'] if auto_kill else CLI_LANG['cli_watcher_autokill_off']}", flush=True)
    report_status = CLI_LANG["cli_watcher_report_active"] if save_report else CLI_LANG["cli_watcher_report_off"]
    print(f"[*] {CLI_LANG['cli_watcher_report_status'].format(status=report_status)}", flush=True)
    print(f"[*] {CLI_LANG['cli_logs_label']}: .\\Data\\Logs", flush=True)
    print("-" * 60, flush=True)

    mode_label = CLI_LANG["cli_watcher_mode_continuous"].format(c=CHECKPOINT_INTERVAL) if continuous else CLI_LANG["cli_watcher_mode_session"]
    logger.log("INFO", CLI_LANG["txt_watcher_started_log"].format(mode=mode_label, s=f"{scan_interval:.0f}"))

    session_start = time.time()
    # Em modo continuo a sessao nao tem prazo -- fica a vigiar ate seres tu a
    # parar (botao Parar / CTRL_BREAK / STOP_FLAG). A duracao configurada so
    # se aplica ao modo por sessao (avaliacao unica no fim).
    session_deadline = float("inf") if continuous else session_start + scan_interval
    last_eval = session_start

    try:
        while True:
            poll_t0 = time.time()
            watcher.poll()
            poll_dt = time.time() - poll_t0
            if poll_dt > FAST_POLL * 2:
                logger.log("WARN", CLI_LANG["txt_scan_slow"].format(dt=f"{poll_dt:.1f}", fp=FAST_POLL))

            now = time.time()
            if continuous and (now - last_eval >= CHECKPOINT_INTERVAL):
                watcher.scan_services()
                watcher.evaluate_window(CHECKPOINT_INTERVAL, now - last_eval)
                last_eval = time.time()

            if _stop_requested or time.time() >= session_deadline or STOP_FLAG.exists():
                break

            time.sleep(max(0.0, FAST_POLL - poll_dt))
    except KeyboardInterrupt:
        _stop_requested = True
    finally:
        session_end = time.time()
        # Avaliacao final -- cobre sempre o que ainda nao foi avaliado desde
        # o ultimo checkpoint (ou a sessao toda, em modo por sessao).
        try:
            watcher.scan_services()
            watcher.evaluate_window(session_end - last_eval, session_end - last_eval)
        except Exception as e:
            logger.log("WARN", CLI_LANG["txt_final_eval_fail"].format(err=e))

        stopped_manually = _stop_requested or STOP_FLAG.exists()
        motivo = CLI_LANG["cli_watcher_reason_manual"] if stopped_manually else CLI_LANG["cli_watcher_reason_deadline"]
        print(f"\n[*] {CLI_LANG['cli_watcher_ending'].format(motivo=motivo)}", flush=True)
        logger.log("INFO", CLI_LANG["txt_watcher_ending_log"].format(motivo=motivo))

        if save_report and (not report_only_alerts or watcher.session_alert_count > 0):
            try:
                reports_dir = ONIXPROTECT_DIR / "Data" / "Reports"
                md_path, png_path = watcher.generate_report(
                    session_start, session_end, mode_label, scan_interval, DOCS_DIR, reports_dir,
                    include_summary=report_summary, include_top=report_top,
                    include_details=report_details, include_all_reasons=report_all_reasons)
                logger.log("INFO", CLI_LANG["txt_report_saved"].format(name=md_path.name) + (f", {png_path.name}" if png_path else ""))
                print(f"[*] {CLI_LANG['cli_watcher_report_line'].format(path=md_path)}", flush=True)
                if png_path:
                    print(f"[*] {CLI_LANG['cli_watcher_top_line'].format(path=png_path)}", flush=True)
            except Exception as e:
                logger.log("WARN", CLI_LANG["txt_report_save_fail"].format(err=e))
        elif save_report and report_only_alerts:
            logger.log("INFO", CLI_LANG["txt_report_skipped_no_alerts"])

        try:
            STOP_FLAG.unlink(missing_ok=True)
        except Exception:
            pass

