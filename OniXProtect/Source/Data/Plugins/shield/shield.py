#!/usr/bin/env python3
"""
OniXProtect — Filesystem watchdog + access monitor.
Nao precisa de Admin. Monitoriza as pastas de tokens do Discord em tempo real.
Detecta acessos, identifica processos suspeitos, logga e notifica no desktop.
"""

import os
import sys
import time
import json
import ctypes
import psutil
import subprocess
from pathlib import Path
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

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
LANG_DIR = ONIXPROTECT_DIR / "Data" / "Lang"

# ASCII art + titulo/subtitulo do cabecalho do terminal. Vivem so aqui,
# no codigo: o titulo/subtitulo sao resolvidos em runtime pelo CLI_LANG,
# logo seguem a lingua activa. (Os antigos Data\Docs\shield_ascii.txt e
# shield_header.json foram removidos -- congelavam o titulo na lingua da
# primeira execucao.)
DEFAULT_SHIELD_ASCII = r""" ____  _     _      _ ____  
/ ___|| |__ (_) ___| |  _ \ 
\___ \| '_ \| |/ _ \ | | | |
 ___) | | | | |  __/ | |_| |
|____/|_| |_|_|\___|_|____/ """

# ============================================================
# IDIOMA DA CONSOLA -- le as mesmas chaves que a GUI grava em
# Data\Lang\LangPt.ini / LangEn.ini, para nao haver strings duplicadas
# em sitios diferentes. Se o ficheiro/chave nao existir (ainda), cai
# no default embutido -- nunca rebenta por falta de traducao.
# ============================================================
_DEFAULT_CLI_STRINGS = {
    "pt": {
        "cli_onixprotect_title": "OniXProtect",
        "cli_onixprotect_subtitle": "(modo watchdog — sem Admin)",
        "cli_onixprotect_active": "OniXProtect ativo — {n} paths",
        "cli_logs_label": "Logs",
        "cli_onixprotect_stopping": "OniXProtect a parar...",
        "cli_lockdown_no_targets": "Nenhuma pasta de tokens do Discord encontrada para bloquear.",
        "cli_lockdown_icacls_fail": "icacls falhou em {path}: {err}",
        "cli_lockdown_run_fail": "Erro a correr icacls em {path}: {err}",
        "cli_browser_path": "Path de browser: {path}",
        "cli_new_path": "Novo path: {path}",
        "cli_path_fail": "Falhou {path}: {err}",
        "txt_browser_added": "Browser User Data adicionado",
        "txt_discord_added": "Discord path adicionado",
        "lvl_alert": "ALERTA",
        "lvl_warn": "AVISO",
        "txt_suspect_label": "Suspeito",
    },
    "en": {
        "cli_onixprotect_title": "OniXProtect",
        "cli_onixprotect_subtitle": "(watchdog mode — no Admin)",
        "cli_onixprotect_active": "OniXProtect active — {n} paths",
        "cli_logs_label": "Logs",
        "cli_onixprotect_stopping": "OniXProtect stopping...",
        "cli_lockdown_no_targets": "No Discord token folders found to lock down.",
        "cli_lockdown_icacls_fail": "icacls failed on {path}: {err}",
        "cli_lockdown_run_fail": "Error running icacls on {path}: {err}",
        "cli_browser_path": "Browser path: {path}",
        "cli_new_path": "New path: {path}",
        "cli_path_fail": "Failed {path}: {err}",
        "txt_browser_added": "Browser User Data added",
        "txt_discord_added": "Discord path added",
        "lvl_alert": "ALERT",
        "lvl_warn": "WARNING",
        "txt_suspect_label": "Suspect",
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

DISCORD_PATHS = [
    # Desktop
    Path(os.path.expandvars(r"%APPDATA%\discord")),
    Path(os.path.expandvars(r"%APPDATA%\discordptb")),
    Path(os.path.expandvars(r"%APPDATA%\discordcanary")),
    Path(os.path.expandvars(r"%APPDATA%\discorddevelopment")),
    # Browsers (Discord Web)
    Path(os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\User Data")),
    Path(os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data")),
    Path(os.path.expandvars(r"%LOCALAPPDATA%\BraveSoftware\Brave-Browser\User Data")),
    Path(os.path.expandvars(r"%APPDATA%\Opera Software\Opera GX Stable")),
    Path(os.path.expandvars(r"%APPDATA%\Opera Software\Opera Stable")),
]

TOKEN_SUBPATHS = [
    "Local Storage",
    "Session Storage",
    "WebStorage",
    "Local State",
    "Network/Cookies",
]

SAFE_PROCESSES = {
    "discord.exe", "discordptb.exe", "discordcanary.exe",
    "discorddevelopment.exe", "discord voice.exe",
    "explorer.exe", "taskmgr.exe", "searchindexer.exe",
    "msmpeng.exe", "svchost.exe", "system",
    # Hermes + workers (falsos positivos comuns)
    "pythonw.exe", "hermes.exe", "hermes_cli",
    "slash_worker", "tui_gateway",
    # KeePassXC (proxy legitimo que toca em pastas de browser p/ extensao)
    "keepassxc-proxy.exe",
    # Malwarebytes (corre neste PC; faz manutencao de ficheiros de browser)
    "malwarebytes.exe", "mbupdatrV5.exe", "mbam.exe", "mbamservice.exe",
    # OneDrive (faz manutencao/indexacao legitima de pastas de browser
    # -- Cookies, Code Cache, WebStorage -- e nao tem qualquer ligacao real
    # aos ficheiros de tokens do Discord; causava falsos positivos AVISO)
    "onedrive.exe", "onedrive.sync.service.exe",
}

# Caminhos de executaveis considerados sempre seguros (whitelist por path).
# Evita falsos positivos quando o Hermes/agent faz pesquisas de ficheiros
# que descem por AppData (incl. Edge/Chrome User Data).
#  - venv do Hermes (Local\hermes)
#  - python gerido pelo uv (Roaming\uv\python) usado pelos workers do agent
#  - G:\Python (teu python de sistema)
SAFE_PATHS = [
    os.path.expandvars(r"%LOCALAPPDATA%\hermes").lower(),
    os.path.expandvars(r"%APPDATA%\uv").lower(),
    r"g:\python".lower(),
]

# Substrings de cmdline que identificam processos proprios do Hermes/agent.
# Qualquer processo cuja linha de comando as contenha e ignorado como suspeito,
# independentemente do python (venv, uv, ou outro) que o lanca.
# Inclui:
#  - workers do agent (tui_gateway, slash_worker, hermes_cli, hermes-agent)
#  - o proprio toast do ONIXPROTECT (powershell que corre NotifyIcon/BalloonTip
#    para mostrar a notificacao no canto — causa falsos positivos circulares)
SAFE_CMDLINES = [
    "tui_gateway", "slash_worker", "hermes_cli", "hermes-agent",
    "hermes-agent\\venv", "hermes.exe",
    "notifyicon", "balloontip", "system.windows.forms",
]

SUSPICIOUS_INDICATORS = [
    # Processos a correr de pastas temporarias
    r"\\Temp\\",
    r"\\AppData\\Local\\Temp\\",
    r"\\Downloads\\",
    # Padroes tipicos de malware/grabbers
    "token", "grab", "steal", "discord", "logger",
    "inject", "hook", "dump", "extract",
]

def is_suspicious_process(proc) -> bool:
    """Verifica se um processo tem caracteristicas suspeitas."""
    try:
        name = (proc.info.get("name") or "").lower()
        exe = (proc.info.get("exe") or "").lower()
        cmdline = " ".join(proc.info.get("cmdline") or []).lower()

        # Whitelist por path: processos lancados de locais conhecidos e seguros
        # (ex.: venv do Hermes, python do uv, G:\Python) nunca sao suspeitos,
        # evitando falsos positivos quando o agent faz pesquisas de ficheiros.
        if exe:
            for safe in SAFE_PATHS:
                if exe.startswith(safe):
                    return False

        # Whitelist por cmdline: workers proprios do Hermes/agent
        if any(c in cmdline for c in SAFE_CMDLINES):
            return False

        # Python scripts (shields se nao for o proprio shield)
        if name in {"python.exe", "pythonw.exe"}:
            if "onixprotect" not in cmdline:
                return True
        
        # Nomes aleatorios (ex: "a7f3b2c.exe")
        if len(name) <= 12 and name.endswith(".exe"):
            base = name[:-4]
            if len(base) >= 6 and not any(c.isalpha() for c in base[:3] if c.isalpha()):
                # Nome parece hex/random
                if not any(word in base for word in ["setup", "install", "update", "vcredist"]):
                    return True
        
        # A correr de localizacoes suspeitas
        for pattern in SUSPICIOUS_INDICATORS:
            if pattern in exe or pattern in cmdline:
                return True
        
        return False
    except Exception:
        return False

# ============================================================
# NOTIFICACOES (Windows toast via PowerShell — sem deps extra)
# ============================================================
def show_toast(title: str, body: str):
    """Mostra notificacao no desktop."""
    ps_code = f'''
    Add-Type -AssemblyName System.Windows.Forms
    $balloon = New-Object System.Windows.Forms.NotifyIcon
    $balloon.Icon = [System.Drawing.SystemIcons]::Warning
    $balloon.BalloonTipTitle = "{title}"
    $balloon.BalloonTipText = "{body}"
    $balloon.BalloonTipIcon = "Warning"
    $balloon.Visible = $true
    $balloon.ShowBalloonTip(5000)
    Start-Sleep -Seconds 6
    $balloon.Dispose()
    '''
    try:
        subprocess.Popen(
            ["powershell", "-NoProfile", "-Command", ps_code],
            creationflags=subprocess.CREATE_NO_WINDOW
        )
    except Exception:
        pass


def show_messagebox(title: str, body: str):
    """Pop-up bloqueante como fallback."""
    try:
        ctypes.windll.user32.MessageBoxW(0, body, f"[OniXProtect] {title}", 0x30)
    except Exception:
        pass


# ============================================================
# LOGGING
# ============================================================
class Logger:
    def __init__(self):
        self._date = None
        self._file = None
        self._blocked_file = None

    def _rotate(self):
        today = datetime.now().strftime("%Y-%m-%d")
        if today != self._date:
            self._date = today
            self._file = LOG_DIR / f"access_{today}.log"
            self._blocked_file = LOG_DIR / f"blocked_{today}.log"

    def _truncate(self, filepath, max_lines=100):
        """Mantem apenas as ultimas N linhas do ficheiro."""
        try:
            if not os.path.exists(filepath): return
            with open(filepath, "r", encoding="utf-8") as f:
                lines = f.readlines()
            if len(lines) > max_lines:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.writelines(lines[-max_lines:])
        except: pass

    def log(self, status: str, path: str, reason: str = ""):
        self._rotate()
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        line = f"[{ts}] {status:7s} | {path}"
        if reason:
            line += f" | {reason}"
        print(line, flush=True)
        with open(self._file, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        self._truncate(self._file, max_lines=100)

    def blocked(self, path: str, process_info: dict):
        self._rotate()
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = {
            "timestamp": ts,
            "path": str(path),
            "process": process_info.get("name", "unknown"),
            "pid": process_info.get("pid", 0),
            "exe": process_info.get("exe", ""),
            "cmdline": process_info.get("cmdline", ""),
        }
        with open(self._blocked_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
        self._truncate(self._blocked_file, max_lines=100)


# ============================================================
# BLOQUEIO HARD (ACL) -- acao pontual, chamada via --deny / --remove-deny.
# So aplica ACLs nas pastas do cliente Discord Desktop (discord, discordptb,
# discordcanary, discorddevelopment) -- nao nos browsers, para nao bloquear
# o resto do perfil (cookies/sessoes de outros sites que nada tem a ver
# com o Discord Web).
# ============================================================
def _lockdown_targets() -> list[Path]:
    targets = []
    for base in DISCORD_PATHS:
        s = str(base)
        if "User Data" in s or "Opera" in s:
            continue  # browsers ficam de fora do bloqueio hard
        for sub in TOKEN_SUBPATHS:
            p = base / sub
            if p.exists():
                targets.append(p)
    return targets


def apply_lockdown(deny: bool) -> bool:
    """Aplica (ou remove) uma DENY ACE para o utilizador atual nas pastas de
    tokens do Discord Desktop. No Windows, DENY tem sempre prioridade sobre
    ALLOW -- por isso bloqueia mesmo o proprio Discord, que corre como o
    mesmo utilizador. E reversivel com /remove:d, sem tocar nas restantes
    permissoes da pasta (nao usa /reset)."""
    user = os.environ.get("USERNAME", "")
    domain = os.environ.get("USERDOMAIN", "")
    principal = f"{domain}\\{user}" if domain else user

    targets = _lockdown_targets()
    if not targets:
        print(f"[!] {CLI_LANG['cli_lockdown_no_targets']}", flush=True)
        return False

    ok_all = True
    for p in targets:
        if deny:
            cmd = ["icacls", str(p), "/deny", f"{principal}:(OI)(CI)F"]
        else:
            cmd = ["icacls", str(p), "/remove:d", principal]
        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, timeout=30,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            if result.returncode == 0:
                print(f"[{'DENY' if deny else 'OK'}] {p}", flush=True)
            else:
                ok_all = False
                print(f"[!] {CLI_LANG['cli_lockdown_icacls_fail'].format(path=p, err=(result.stderr or result.stdout).strip())}", flush=True)
        except Exception as e:
            ok_all = False
            print(f"[!] {CLI_LANG['cli_lockdown_run_fail'].format(path=p, err=e)}", flush=True)
    return ok_all


# ============================================================
# DETECCAO DE PROCESSOS SUSPEITOS
# ============================================================
def is_discord_running() -> bool:
    """Verifica se o Discord esta a correr."""
    for proc in psutil.process_iter(["name"]):
        try:
            if proc.info["name"] and proc.info["name"].lower() in SAFE_PROCESSES:
                # So retornamos True se for especificamente o discord*.exe
                if "discord" in proc.info["name"].lower():
                    return True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return False


def find_suspicious_process(target_path: str | None = None) -> dict | None:
    """Procura processos suspeitos usando heuristica.

    target_path: caminho do ficheiro que disparou o evento (se conhecido).
    Usado no segundo loop para CONFIRMAR, via open_files(), que o processo
    tem mesmo o ficheiro aberto -- em vez de assumir que o primeiro processo
    de user "estranho" encontrado e o culpado (o que produzia falsos
    positivos consistentes, ex.: OneDrive, que nao tinha ligacao real ao
    evento mas era sempre o primeiro a bater as condicoes soltas).
    """
    # Primeiro: processos com indicadores claros
    for proc in psutil.process_iter(["name", "pid", "exe", "cmdline"]):
        try:
            name = (proc.info["name"] or "").lower()
            if name in SAFE_PROCESSES:
                continue
            # Whitelist por path (ex.: venv do Hermes) — nunca suspeito
            exe = (proc.info["exe"] or "").lower()
            if exe and any(exe.startswith(s) for s in SAFE_PATHS):
                continue
            # Whitelist por cmdline (workers do Hermes/agent) — nunca suspeito
            cl = " ".join(proc.info.get("cmdline") or []).lower()
            if any(c in cl for c in SAFE_CMDLINES):
                continue
            if is_suspicious_process(proc):
                return {
                    "name": proc.info["name"] or "unknown",
                    "pid": proc.info["pid"] or 0,
                    "exe": proc.info["exe"] or "",
                    "cmdline": " ".join(proc.info["cmdline"] or [])[:300],
                }
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    # Segundo: so avancamos se tivermos um caminho para CONFIRMAR a ligacao
    # real via open_files(). Sem isso, nao ha como saber quem tocou no
    # ficheiro -- devolver "o primeiro processo de user que aparecer" era
    # uma adivinha, nao uma deteccao, e gerava o mesmo "suspeito" sempre
    # que nenhum indicador claro batia certo no primeiro loop.
    if not target_path:
        return None

    target_lower = str(target_path).lower()
    for proc in psutil.process_iter(["name", "pid", "exe", "cmdline", "username"]):
        try:
            name = (proc.info["name"] or "").lower()
            if name in SAFE_PROCESSES:
                continue
            exe = (proc.info["exe"] or "").lower()
            # Whitelist por path (ex.: venv do Hermes) — nunca suspeito
            if exe and any(exe.startswith(s) for s in SAFE_PATHS):
                continue
            # Whitelist por cmdline (workers do Hermes/agent) — nunca suspeito
            cl = " ".join(proc.info.get("cmdline") or []).lower()
            if any(c in cl for c in SAFE_CMDLINES):
                continue
            username = (proc.info["username"] or "").lower()

            # Sistema + sem exe no disco = provavelmente legitimo
            if not exe and "system" in username:
                continue
            # Processos em System32 = Windows legitimo
            if "system32" in exe:
                continue
            if "program files" in exe:
                continue

            # So confirmamos se o processo tiver mesmo o ficheiro aberto
            if exe and "darkangel" in username:
                try:
                    open_files = proc.open_files()
                except (psutil.AccessDenied, psutil.NoSuchProcess, OSError):
                    continue
                if any(target_lower == f.path.lower() for f in open_files):
                    return {
                        "name": proc.info["name"] or "unknown",
                        "pid": proc.info["pid"] or 0,
                        "exe": proc.info["exe"] or "",
                        "cmdline": " ".join(proc.info["cmdline"] or [])[:300],
                    }
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    return None


def find_recent_processes(seconds: int = 60) -> list[dict]:
    """Encontra processos criados nos ultimos N segundos."""
    recent = []
    now = time.time()
    for proc in psutil.process_iter(["name", "pid", "exe", "cmdline", "create_time"]):
        try:
            create_time = proc.info.get("create_time", 0)
            if create_time and (now - create_time) <= seconds:
                name = (proc.info["name"] or "").lower()
                if name in SAFE_PROCESSES:
                    continue
                recent.append({
                    "name": proc.info["name"] or "unknown",
                    "pid": proc.info["pid"] or 0,
                    "exe": proc.info["exe"] or "",
                    "cmdline": " ".join(proc.info["cmdline"] or [])[:200],
                    "created_s": int(now - create_time),
                })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    # Ordenar por mais recente
    recent.sort(key=lambda p: p["created_s"])
    return recent


# ============================================================
# WATCHDOG HANDLER
# ============================================================
class TokenAccessHandler(FileSystemEventHandler):
    def __init__(self, logger: Logger):
        super().__init__()
        self.logger = logger
        self._last_alert = 0  # throttle alerts (1 a cada 5s)

    def on_any_event(self, event):
        if event.is_directory:
            return
        
        path = event.src_path
        reason = event.event_type
        now = time.time()
        
        discord_on = is_discord_running()
        
        # Se Discord esta ativo, o acesso e quase certamente do Discord
        # So alertamos se houver evidencia DIRECTA de outro processo
        if discord_on:
            suspicious = find_suspicious_process(path)
            if suspicious:
                # Verificar se o processo tem acesso DIRETO aos ficheiros Discord
                cmdline = suspicious.get("cmdline", "")
                has_discord_ref = any(p in cmdline for p in ["discord\\", "discordptb\\", "discordcanary\\"])
                
                if has_discord_ref:
                    # Evidencia direta: cmdline referencia ficheiros Discord
                    proc_name = suspicious["name"]
                    proc_pid = suspicious["pid"]
                    self.logger.log(CLI_LANG["lvl_alert"], path, f"{reason} | Discord=ON | ACESSO DIRETO: {proc_name} (PID {proc_pid})")
                    self.logger.blocked(path, suspicious)
                    if now - self._last_alert >= 5:
                        self._last_alert = now
                        show_toast("!!! ALERTA - OniXProtect", f"{proc_name} (PID {proc_pid})\nAcesso direto a ficheiros Discord:\n{path}")
                else:
                    # Sem evidencia direta = provavelmente o Discord a mexer nos proprios ficheiros
                    self.logger.log("ALLOW", path, f"{reason} (Discord ativo, sem evidencia direta de grabber)")
            else:
                self.logger.log("ALLOW", path, f"{reason} (Discord ativo)")
            return
        
        # Discord NAO esta a correr -> qualquer acesso e assinalado como AVISO
        # (cor laranja/amarelo no terminal, para distinguir de ALERTA vermelho).
        # Mantemos "Suspeito: X" na razao para identificar o processo, como dantes.
        suspicious = find_suspicious_process(path)
        proc_name = suspicious["name"] if suspicious else "unknown"
        proc_pid = suspicious["pid"] if suspicious else 0

        self.logger.log(CLI_LANG["lvl_warn"], path, f"{reason} | Discord=OFF | {CLI_LANG["txt_suspect_label"]}: {proc_name} (PID {proc_pid})")
        self.logger.blocked(path, suspicious or {})
        # AVISO (laranja) aparece no terminal mas NAO dispara toast do lado
        # direito — apenas ALERTA vermelho (ramo Discord-ON com acesso direto)
        # despoleta a notificacao.


# ============================================================
# MONITOR PRINCIPAL
# ============================================================
def start_shield():
    logger = Logger()
    handler = TokenAccessHandler(logger)
    observer = Observer()
    watched = set()
    
    def rescan():
        """Adiciona novos paths que apareceram (ex: Discord recriou pastas)."""
        added = 0
        for base_path in DISCORD_PATHS:
            if not base_path.exists():
                continue
            is_browser = "User Data" in str(base_path) or "Opera" in str(base_path)
            
            if is_browser:
                # Para browsers, monitorizar a pasta "User Data" RAIZ (recursiva).
                # O Local State (com a encrypted_key) vive AO NIVEL DA RAIZ, nao
                # dentro de cada perfil — por isso tem de ser a raiz, nao "Default".
                # Isto cobre Local State + Default + Profile 1..9 + todos os tokens.
                monitor_path = str(base_path)
                if monitor_path not in watched:
                    try:
                        observer.schedule(handler, monitor_path, recursive=True)
                        watched.add(monitor_path)
                        print(f"[+] {CLI_LANG['cli_browser_path'].format(path=monitor_path)}", flush=True)
                        logger.log("INFO", monitor_path, CLI_LANG["txt_browser_added"])
                        added += 1
                    except Exception as e:
                        pass  # Silencioso para browsers
            else:
                # Discord Desktop — monitorizar a pasta raiz do Discord (recursiva).
                # Cobre Local State (ficheiro com a encrypted_key), Local Storage,
                # Network/Cookies, Session Storage, WebStorage — todos os tokens.
                monitor_path = str(base_path)
                if monitor_path not in watched:
                    try:
                        observer.schedule(handler, monitor_path, recursive=True)
                        watched.add(monitor_path)
                        print(f"[+] {CLI_LANG['cli_new_path'].format(path=monitor_path)}", flush=True)
                        logger.log("INFO", monitor_path, CLI_LANG["txt_discord_added"])
                        added += 1
                    except Exception as e:
                        print(f"[!] {CLI_LANG['cli_path_fail'].format(path=monitor_path, err=e)}", flush=True)
        return added
    
    header.print_header(
        DEFAULT_SHIELD_ASCII,
        {
            "title": CLI_LANG.get("cli_onixprotect_title", "OniXProtect"),
            "subtitle": CLI_LANG.get("cli_onixprotect_subtitle", ""),
            "separator_width": 60,
        },
    )
    print(f"{CLI_LANG.get('cli_onixprotect_active', 'OniXProtect ativo — {n} paths').format(n=0)}")
    
    # Scan inicial
    rescan()
    n = len(watched)
    print(f"{CLI_LANG.get('cli_onixprotect_active', 'OniXProtect ativo — {n} paths').format(n=n)}")
    print("-" * 60)
    
    observer.start()
    try:
        while True:
            time.sleep(5)
            # Re-scan periodicamente para apanhar novas pastas
            added = rescan()
            if added:
                n = len(watched)
                print(f"  [+] {added} paths adicionados — total: {n}")
    except KeyboardInterrupt:
        print(f"\n{CLI_LANG.get('cli_onixprotect_stopping', 'OniXProtect a parar...')}")
    finally:
        observer.stop()
        observer.join()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="OniXProtect — Discord token watchdog")
    parser.add_argument("--lang", choices=["pt", "en"], default="pt", help="Idioma da consola")
    parser.add_argument("--app-dir", default=None, help="Pasta da app (indicada pela GUI)")
    parser.add_argument("--deny", action="store_true",
                         help="Ativa o Bloqueio Hard (ACL) nas pastas de tokens do Discord Desktop")
    parser.add_argument("--remove-deny", action="store_true",
                         help="Remove o Bloqueio Hard (ACL)")
    args = parser.parse_args()
    
    # Atualizar CLI_LANG conforme argumento
    CLI_LANG = _load_cli_lang(args.lang)
    
    # --deny / --remove-deny sao acoes pontuais (corre e termina) -- nao
    # arrancam o watcher continuo.
    if args.deny or args.remove_deny:
        ok = apply_lockdown(deny=args.deny)
        sys.exit(0 if ok else 1)
    
    start_shield()