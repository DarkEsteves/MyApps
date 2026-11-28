# LocresTools v2.0
# Copyright (c) 2024-2026 Bruno. Todos os direitos reservados.
#
# Freeware — uso gratuito, redistribuição sem alterações permitida.
# Proibido vender, modificar, descompilar ou redistribuir como próprio.
# Versões 1.0-1.2 foram open-source; v1.3+ código fechado.
# Ver LICENSE.md para detalhes completos.
# ─────────────────────────────────────────────────────────────────────────────

"""
Locres CSV Tools  v3
Tabs: Importar · Comparar · Editor CSV
Definicoes: Idioma + Tema
"""
import csv, os, re, sys, tkinter as tk
import datetime, traceback as _tb
try:
    from pypresence import Presence
    HAS_PRESENCE = True
except ImportError:
    HAS_PRESENCE = False
from tkinter import filedialog, messagebox, scrolledtext, ttk
from configparser import ConfigParser

try:
    from pylocres import LocresFile, Namespace, Entry, entry_hash
except ImportError:
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pylocres"])
    from pylocres import LocresFile, Namespace, Entry, entry_hash

# ─── Caminhos ────────────────────────────────────────────────────────────────
# BASE compatível com execução normal e PyInstaller onedir
if getattr(sys, "frozen", False):
    BASE   = os.path.dirname(sys.executable)
    ASSETS = sys._MEIPASS          # ficheiros embutidos no .exe
else:
    BASE   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ASSETS = BASE                  # em desenvolvimento usa BASE normalmente
SETTINGS    = os.path.join(BASE, "Settings.ini")
VERSION     = "v2.0"  # fallback — sobrescrito por load_lang()
DISCORD_ID  = "1500142270131863683"
THEMES_DIR  = os.path.join(BASE, "Themes")
LANG_DIR    = os.path.join(BASE, "Lang")

LANGS       = {"Português (PT)": "pt", "English (EN)": "en"}
_ICONS_ONLY  = False  # flag global — tooltips só activos em Modo Botão
_TIP_WIDGETS = set()   # set de widgets já com tooltip — evita duplicados


def _validate_csv(path):
    """Valida um ficheiro CSV antes de carregar.
    Retorna (True, "") se válido, ou (False, "mensagem de erro") se inválido."""
    import csv as _csv

    # 1. Ficheiro existe e não está vazio
    if not os.path.isfile(path):
        return False, f"Ficheiro não encontrado:\n{path}"
    if os.path.getsize(path) == 0:
        return False, f"O ficheiro está vazio:\n{path}"

    # 2. Detectar encoding
    enc = "utf-8-sig"
    for _enc in ("utf-8-sig", "utf-8", "latin-1", "cp1252"):
        try:
            with open(path, encoding=_enc) as _f: _f.read(1024)
            enc = _enc; break
        except (UnicodeDecodeError, LookupError):
            continue
    else:
        return False, f"Não foi possível detectar o encoding do ficheiro:\n{path}"

    # 3. Detectar separador e ler cabeçalho
    try:
        with open(path, encoding=enc, newline="") as _f:
            sample = _f.read(4096)
        dialect = _csv.Sniffer().sniff(sample, delimiters=",\t;|")
        sep = dialect.delimiter
    except _csv.Error:
        sep = ","  # fallback

    try:
        with open(path, encoding=enc, newline="") as _f:
            reader = _csv.DictReader(_f, delimiter=sep)
            headers = reader.fieldnames or []

            # 4. Colunas obrigatórias
            required = {"key", "source", "target"}
            missing = required - {h.strip().lower() for h in headers}
            if missing:
                return False, (
                    f"Colunas obrigatórias em falta: {', '.join(sorted(missing))}\n"
                    f"Colunas encontradas: {', '.join(headers)}\n\n"
                    f"Ficheiro: {path}")

            # 5. Pelo menos 1 linha de dados
            rows = list(reader)
            if not rows:
                return False, f"O ficheiro não tem linhas de dados (só cabeçalho):\n{path}"

            # 6. Verificar keys vazias nas primeiras 10 linhas
            empty_keys = [i+2 for i, r in enumerate(rows[:10])
                          if not (r.get("key") or "").strip()]
            if empty_keys:
                return False, (
                    f"Key vazia nas linhas: {empty_keys}\n"
                    f"As keys não podem estar vazias.\n\n"
                    f"Ficheiro: {path}")

    except Exception as _e:
        return False, f"Erro ao ler o ficheiro CSV:\n{_e}\n\nFicheiro: {path}"

    return True, ""


def _validate_locres(path):
    """Valida um ficheiro LOCRES antes de carregar/guardar.
    Retorna (True, "") se válido, ou (False, "mensagem") se inválido.
    """
    if not os.path.isfile(path):
        return False, f"Ficheiro não encontrado:\n{path}"
    if os.path.getsize(path) == 0:
        return False, f"O ficheiro está vazio:\n{path}"
    try:
        lf = LocresFile(); lf.read(path)
        total = sum(1 for ns in lf for _ in ns)
        if total == 0:
            return False, f"O ficheiro LOCRES não tem entradas:\n{path}"
        return True, ""
    except Exception as ex:
        _log("erro",
             f"LOCRES_ERROR | {os.path.basename(path)} | {type(ex).__name__}: {ex}",
             _tb.format_exc(),
             f"ERRO LOCRES | {os.path.basename(path)} | {type(ex).__name__}: {ex}",
             _tb.format_exc())
        return False, f"Ficheiro LOCRES inválido ou corrompido:\n{ex}\n\nFicheiro: {path}"


# ─── Log de sessão ────────────────────────────────────────────────────────────
_SESSION_LOG_PATH = ""
_SESSION_LOG_MAX  = 10

def _session_log_init():
    """Cria o ficheiro de log de sessão ao arrancar a app."""
    global _SESSION_LOG_PATH
    import datetime
    log_dir = os.path.join(BASE, "Data", "Logs", "Info")
    try:
        os.makedirs(log_dir, exist_ok=True)
        # Limitar a _SESSION_LOG_MAX ficheiros de sessão
        sessions = sorted(
            [f for f in os.listdir(log_dir) if f.startswith("session_") and f.endswith(".log")],
            key=lambda f: os.path.getmtime(os.path.join(log_dir, f)))
        while len(sessions) >= _SESSION_LOG_MAX:
            os.remove(os.path.join(log_dir, sessions.pop(0)))
        fname = datetime.datetime.now().strftime("session_%Y-%m-%d_%H-%M-%S") + ".log"
        _SESSION_LOG_PATH = os.path.join(log_dir, fname)
        with open(_SESSION_LOG_PATH, "w", encoding="utf-8") as f:
            f.write(f"{'='*60}\n")
            f.write(f"LocresTools {VERSION} — Session Log\n")
            f.write(f"Date / Data: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"{'='*60}\n\n")
    except Exception:
        _SESSION_LOG_PATH = ""

def _slog(operation, path="", result="OK", detail=""):
    """Regista uma operação no log de sessão.
    operation: GERAR LOCRES, SAVE CSV, LOAD LOCRES, SAVE LOCRES,
               MERGE ANALYSE, MERGE SAVE, COMPARE, EXPORT CSV
    """
    if not _SESSION_LOG_PATH: return
    import datetime
    hora = datetime.datetime.now().strftime("%H:%M:%S")
    fname = os.path.basename(path) if path else ""
    try:
        with open(_SESSION_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(f"[{hora}] {operation:<15} | {result}\n")
            if fname:
                f.write(f"  Ficheiro: {path}\n")
            if detail:
                f.write("  " + "─"*50 + "\n")
                for line in detail.strip().splitlines():
                    f.write(f"  {line}\n")
                f.write("  " + "─"*50 + "\n")
            f.write("\n")
    except Exception:
        pass

# ─── Tema padrão interno — Gruvbox Dark ──────────────────────────────────────
_GRUVBOX_DARK = {
    "bg": "#282828", "bg2": "#1d2021", "bg3": "#3c3836", "bg4": "#504945",
    "fg": "#ebdbb2", "fg2": "#a89984", "fg3": "#665c54",
    "accent": "#fabd2f", "green": "#b8bb26", "red": "#fb4934",
    "yellow": "#fabd2f", "blue": "#83a598", "cyan": "#8ec07c",
    "orange": "#fe8019", "bg_row": "#1d2021",
    "pb_trough": "#3c3836", "pb_fill": "#b8bb26",
    "tab_bg": "#3c3836", "tab_fg": "#665c54", "tab_active_bg": "#fabd2f",
    "tab_active_fg": "#1d2021", "tab_hover_bg": "#504945",
    "card_bg": "#1d2021", "card_accent1": "#fabd2f",
    "card_accent2": "#83a598", "card_accent3": "#b8bb26",
    "entry_bg": "#3c3836", "entry_fg": "#ebdbb2",
    "btn_default_bg": "#504945", "btn_default_fg": "#a89984",
    "settings_btn_fg": "#a89984",
    "settings_apply_bg": "#2a4a2a",
    "settings_apply_hover_bg": "#3a5a3a",
    "settings_apply_click_bg": "#4a6a4a",
    "settings_exit_bg": "#4a2a2a",
    "settings_exit_hover_bg": "#5a3a3a",
    "settings_exit_click_bg": "#6a4a4a",
    "toolbar_bg": "#1d2021", "toolbar_sep": "#3c3836",
    "header_bg": "#1d2021", "header_fg": "#fabd2f",
    "tbl_bg": "#1d2021", "tbl_fg": "#ebdbb2",
    "tbl_hdr_bg": "#3c3836", "tbl_hdr_fg": "#fabd2f",
    "tbl_sel_bg": "#1a2a0a", "tbl_sel_fg": "#b8bb26",
    "tbl_ref_sel_bg": "#2a0a0a", "tbl_ref_sel_fg": "#fb4934",
    "tbl_alt_row": "#1d2021",
    "hotkey_bg": "#3c3836", "hotkey_fg": "#a89984",
    "log_bg": "#1d2021", "log_fg": "#b8bb26",
    "status_fg": "#665c54", "dialog_bg": "#282828",
    "dialog_accent": "#fabd2f", "pane_sash": "#504945",
}

def load_themes():
    """Carrega temas da pasta Themes/. Gruvbox Dark está sempre disponível internamente."""
    themes = {"Gruvbox Dark": "Gruvbox Dark"}  # tema interno — sempre disponível
    if os.path.isdir(THEMES_DIR):
        for fname in sorted(os.listdir(THEMES_DIR)):
            if fname.endswith(".ini"):
                tid  = fname[:-4]
                path = os.path.join(THEMES_DIR, fname)
                cfg  = ConfigParser(interpolation=None, inline_comment_prefixes=(";",))
                cfg.read(path, encoding="utf-8-sig")
                name = cfg.get("meta", "name", fallback=tid)
                themes[name] = tid
    return themes

THEMES = load_themes()

# ─── Tema (paleta global) ────────────────────────────────────────────────────
C = {}

def load_theme(tid):
    global C
    path = os.path.join(THEMES_DIR, f"{tid}.ini")
    cfg  = ConfigParser(interpolation=None, inline_comment_prefixes=(";",))
    if os.path.isfile(path):
        cfg.read(path, encoding="utf-8-sig")
    def g(k, fb):
        # Ficheiro existe → usa cfg; caso contrário usa _GRUVBOX_DARK como fallback
        if cfg.has_section("colors"): return cfg.get("colors", k, fallback=fb)
        return _GRUVBOX_DARK.get(k, fb)
    C.update({
        "bg":     g("bg",     "#1e1e2e"),
        "bg2":    g("bg2",    "#181825"),
        "bg3":    g("bg3",    "#313244"),
        "bg4":    g("bg4",    "#45475a"),
        "fg":     g("fg",     "#cdd6f4"),
        "fg2":    g("fg2",    "#a6adc8"),
        "fg3":    g("fg3",    "#6c7086"),
        "accent": g("accent", "#cba6f7"),
        "green":  g("green",  "#a6e3a1"),
        "red":    g("red",    "#f38ba8"),
        "yellow": g("yellow", "#f9e2af"),
        "blue":   g("blue",   "#89b4fa"),
        "cyan":   g("cyan",   "#89dceb"),
        "orange": g("orange", "#fab387"),
        "bg_row":          g("bg_row",          "#202030"),
        "pb_trough":       g("pb_trough",        g("bg3",     "#313244")),
        "pb_fill":         g("pb_fill",          g("green",   "#a6e3a1")),
        "tab_bg":          g("tab_bg",           g("bg3",     "#313244")),
        "tab_fg":          g("tab_fg",           g("fg3",     "#6c7086")),
        "tab_active_bg":   g("tab_active_bg",    g("accent",  "#cba6f7")),
        "tab_active_fg":   g("tab_active_fg",    g("bg",      "#1e1e2e")),
        "tab_hover_bg":    g("tab_hover_bg",     g("bg4",     "#45475a")),
        "settings_btn_fg":         g("settings_btn_fg",         g("fg2", "#a6adc8")),
        "settings_apply_bg":       g("settings_apply_bg",       "#2a4a2a"),
        "settings_apply_hover_bg": g("settings_apply_hover_bg", "#3a5a3a"),
        "settings_apply_click_bg": g("settings_apply_click_bg", "#4a6a4a"),
        "settings_exit_bg":        g("settings_exit_bg",        "#4a2a2a"),
        "settings_exit_hover_bg":  g("settings_exit_hover_bg",  "#5a3a3a"),
        "settings_exit_click_bg":  g("settings_exit_click_bg",  "#6a4a4a"),
        # ── Cores das tabelas (controladas pelo tema) ──
        "tbl_bg":         g("tbl_bg",         g("bg2",    "#1d2021")),
        "tbl_fg":         g("tbl_fg",         g("fg",     "#ebdbb2")),
        "tbl_hdr_bg":     g("tbl_hdr_bg",     g("bg3",    "#3c3836")),
        "tbl_hdr_fg":     g("tbl_hdr_fg",     g("accent", "#fabd2f")),
        "tbl_alt_row":    g("tbl_alt_row",    g("bg2",    "#1d2021")),
        "tbl_sel_bg":     g("tbl_sel_bg",     "#1a3a1a"),
        "tbl_sel_fg":     g("tbl_sel_fg",     g("green",  "#b8bb26")),
        "tbl_ref_sel_bg": g("tbl_ref_sel_bg", "#2a0a0a"),
        "tbl_ref_sel_fg": g("tbl_ref_sel_fg", g("red",    "#fb4934")),
        "tbl_cmp_sel_bg": g("tbl_cmp_sel_bg", "#1a2030"),
        "tbl_cmp_sel_fg": g("tbl_cmp_sel_fg", g("blue",   "#83a598")),
    })

# ─── Tradução ────────────────────────────────────────────────────────────────
_TR = {}

def load_lang(code):
    global _TR, VERSION; _TR = {}
    path = os.path.join(LANG_DIR, f"lang_{code}.ini")
    if not os.path.isfile(path): return
    cfg = ConfigParser(interpolation=None)
    cfg.read(path, encoding="utf-8")
    for sec in cfg.sections():
        for k, v in cfg.items(sec):
            _TR[f"{sec}.{k}"] = v
    # Versão centralizada no ficheiro de tradução
    VERSION = _TR.get("app.version", VERSION)

def T(key, **kw):
    v = _TR.get(key, key)
    try:   return v.format(**kw) if kw else v
    except: return v

# ─── Settings ────────────────────────────────────────────────────────────────
def load_settings():
    cfg = ConfigParser()
    cfg.read(SETTINGS, encoding="utf-8")
    return {
        "lang":        cfg.get("app", "lang",        fallback="pt"),
        "theme":       cfg.get("app", "theme",       fallback="Gruvbox Dark"),
        "geometry":    cfg.get("app", "geometry",    fallback=""),
        "discord_rpc": cfg.get("app", "discord_rpc", fallback="true"),
        "hk_ed_open":  cfg.get("app", "hk_ed_open",  fallback="1"),
        "hk_cmp_open": cfg.get("app", "hk_cmp_open", fallback="1"),
        "icons_only":  cfg.get("app", "icons_only",  fallback="false"),
        "no_btn_bg":   cfg.get("app", "no_btn_bg",   fallback="false"),
    }

def save_settings(d):
    cfg = ConfigParser()
    cfg.read(SETTINGS, encoding="utf-8")  # preservar secções existentes
    cfg["app"] = d
    with open(SETTINGS, "w", encoding="utf-8") as f: cfg.write(f)


# ─── Discord Rich Presence ───────────────────────────────────────────────────
class RichPresence:
    """Gere o Discord Rich Presence de forma segura (ignora erros se Discord fechado)."""
    def __init__(self):
        self._rpc  = None
        self._active = False
        self._connect()

    def _connect(self):
        if not HAS_PRESENCE: return
        try:
            self._rpc = Presence(DISCORD_ID)
            self._rpc.connect()
            self._active = True
        except Exception:
            self._active = False

    def update(self, state, details="LocresTools", tab=None):
        if not self._active: return
        try:
            self._rpc.update(
                state   = state,
                details = details,
                large_image = "logo",
                large_text  = f"LocresTools {VERSION}",
                small_image = None,
            )
        except Exception:
            self._active = False

    def enable(self):
        if self._active: return
        self._rpc = None   # reset so _connect creates fresh instance
        self._connect()

    def disable(self):
        """Desactiva RPC — fecha a ligação (Discord limpa o status automaticamente)."""
        self._active = False   # marca inactivo PRIMEIRO para bloquear qualquer update
        if self._rpc is None: return   # nada para fechar
        try:
            self._rpc.clear()
        except Exception: pass
        try:
            self._rpc.close()
        except Exception: pass
        self._rpc = None

    def clear(self):
        if not self._active or not self._rpc: return
        try:   self._rpc.clear()
        except: pass

    def close(self):
        if not self._rpc: return
        try:   self._rpc.close()
        except: pass

# ─── Widget helpers ──────────────────────────────────────────────────────────
def mkbtn(parent, text, cmd, bg=None, fg=None, px=8):
    b = tk.Button(parent, text=text, command=cmd,
                  font=("Segoe UI", 10),
                  bg=bg or C["bg3"], fg=fg or C["fg"],
                  relief="flat", padx=px, cursor="hand2", bd=0,
                  activebackground=C["bg4"],
                  activeforeground=fg or C["fg"])
    b.bind("<Enter>", lambda _: b.config(bg=C["bg4"]) if b.cget("state") != "disabled" else None)
    b.bind("<Leave>", lambda _: b.config(bg=bg or C["bg3"]) if b.cget("state") != "disabled" else None)
    return b

def _tint(color):
    """Returns a dark-tinted version of a hex color for button backgrounds."""
    try:
        r, g, b = int(color[1:3],16), int(color[3:5],16), int(color[5:7],16)
        return f"#{r//3:02x}{g//3:02x}{b//3:02x}"
    except Exception:
        return C.get("bg3", "#2a2a2a")

def _lighten(color, factor=0.6):
    """Versão mais clara de uma cor — mistura com branco (factor=% de branco)."""
    try:
        r, g, b = int(color[1:3],16), int(color[3:5],16), int(color[5:7],16)
        r = int(r + (255 - r) * factor)
        g = int(g + (255 - g) * factor)
        b = int(b + (255 - b) * factor)
        return f"#{r:02x}{g:02x}{b:02x}"
    except Exception:
        return color

def mkbtn_c(parent, text, cmd, color, px=8, fsize=10):
    """Botão totalmente preenchido com cor — estilo Apply/Cancel."""
    bg = _tint(color)
    b = tk.Button(parent, text=text, command=cmd,
                  font=("Segoe UI", fsize), bg=bg, fg=color,
                  relief="flat", padx=px, cursor="hand2", bd=0,
                  activebackground=color, activeforeground=C["bg"])
    b.bind("<Enter>", lambda _: b.config(bg=color,  fg=C["bg"]) if b.cget("state") != "disabled" else None)
    b.bind("<Leave>", lambda _: b.config(bg=bg,     fg=color)  if b.cget("state") != "disabled" else None)
    return b

def mkradio_c(parent, text, variable, value, color, parent_bg=None, cmd=None, px=8):
    """Radio button totalmente preenchido quando seleccionado — estilo Apply/Cancel."""
    pbg  = parent_bg or C["bg"]
    tint = _tint(color)
    fr   = tk.Frame(parent, bg=pbg, cursor="hand2")
    lbl  = tk.Label(fr, text=f"  {text}  ", font=("Segoe UI", 10),
                    bg=pbg, fg=C["fg3"], padx=px)
    lbl.pack(fill="both", expand=True)

    def _upd(*_):
        sel = variable.get() == value
        bg  = tint  if sel else pbg
        fg  = color if sel else C["fg3"]
        fr.config(bg=bg); lbl.config(bg=bg, fg=fg)

    def _click(_=None):
        variable.set(value)
        if cmd: cmd()

    variable.trace_add("write", _upd)
    for w in (fr, lbl):
        w.bind("<Button-1>", _click)
        w.bind("<Enter>", lambda _, f=fr, l=lbl: (
            f.config(bg=color if variable.get()==value else C["bg4"]),
            l.config(bg=color if variable.get()==value else C["bg4"],
                     fg=C["bg"] if variable.get()==value else C["fg"])))
        w.bind("<Leave>", lambda *_: _upd())
    _upd()
    return fr

def mklbl(parent, text, bold=False, fg=None, size=10):
    f = ("Segoe UI", size, "bold") if bold else ("Segoe UI", size)
    return tk.Label(parent, text=text, font=f, bg=C["bg"],
                    fg=fg or (C["accent"] if bold else C["fg"]))

def mkent(parent, var):
    return tk.Entry(parent, textvariable=var,
                    font=("Segoe UI", 10), bg=C["bg3"], fg=C["fg"],
                    insertbackground=C["fg"], relief="flat", bd=4)

def mklog(parent, height=12):
    return scrolledtext.ScrolledText(parent,
        font=("Consolas", 9), bg=C["bg2"], fg=C["green"],
        insertbackground=C["fg"], relief="flat", bd=0, height=height)

# ─── Lógica: Importar ────────────────────────────────────────────────────────

def add_tip(widget, text, delay=600, font_size=9, offset=(12, 16), triggers=None):
    """Tooltip temático — aparece na ponta do rato.
    delay    : ms antes de aparecer (default 600)
    triggers : lista de widgets que disparam o tooltip (default: [widget])
               o <Leave> verifica se o rato saiu realmente de todos os triggers
    Protecção contra duplicados: se o widget já tem tooltip, não adiciona outro.
    """
    # Protecção contra duplicados
    _wid = str(widget)
    if _wid in _TIP_WIDGETS: return
    _TIP_WIDGETS.add(_wid)
    tip = None
    _pos = [0, 0]
    _all = triggers if triggers is not None else [widget]
    def _show():
        nonlocal tip
        if tip or not _ICONS_ONLY: return
        x = _pos[0] + offset[0]
        y = _pos[1] + offset[1]
        tip = tk.Toplevel(widget)
        tip.wm_overrideredirect(True)
        tip.wm_geometry(f"+{x}+{y}")
        outer = tk.Frame(tip, bg=C["accent"], padx=1, pady=1)
        outer.pack()
        tk.Label(outer, text=text, font=("Segoe UI", font_size),
                 bg=C["bg3"], fg=C["fg"],
                 relief="flat", bd=0, padx=10, pady=5).pack()
    def _hide():
        nonlocal tip
        if tip: tip.destroy(); tip = None
    _id = [None]
    def _enter(e):
        _pos[0] = e.x_root; _pos[1] = e.y_root
        if not _id[0]: _id[0] = widget.after(delay, _show)
    def _move(e):
        _pos[0] = e.x_root; _pos[1] = e.y_root
    def _leave(e):
        # verificar se o rato ainda está sobre algum dos triggers
        try:
            under = widget.winfo_containing(e.x_root, e.y_root)
            if under in _all or (under and any(under == t or str(under).startswith(str(t)) for t in _all)):
                return
        except Exception: pass
        if _id[0]: widget.after_cancel(_id[0]); _id[0] = None
        _hide()
    for t in _all:
        t.bind("<Enter>",  _enter, add=True)
        t.bind("<Motion>", _move,  add=True)
        t.bind("<Leave>",  _leave, add=True)

def import_csv_into_locres(locres_path, csv_path, out_path, log):
    log(f"A ler: {locres_path}")
    lf = LocresFile(); lf.read(locres_path)
    log(f"  Versão: {lf.version.name} | Namespaces: {len(lf.namespaces)}")
    idx = {}; nsi = {}; total = 0
    for ns in lf:
        nsi[ns.name.lower()] = ns
        for e in ns:
            total += 1
            idx[f"{ns.name}/{e.key}".lower()] = e
            idx[e.key.lower()] = e
    log(f"  {total} entradas indexadas")
    if total == 0: log("ERRO: 0 entradas"); return False
    log(f"\nA ler CSV: {csv_path}")
    rows = []
    for enc in ["utf-8-sig", "utf-8", "cp1252", "latin-1"]:
        try:
            with open(csv_path, encoding=enc, newline="") as f:
                rows = list(csv.DictReader(f))
            log(f"  {enc} | {len(rows)} linhas"); break
        except UnicodeDecodeError: continue
    if not rows: log("ERRO: não foi possível ler"); return False
    cm = {c.lower().strip(): c for c in rows[0].keys()}
    col_key = cm.get("key") or cm.get("chave")
    if not col_key: log("ERRO: coluna 'key' não encontrada"); return False
    ct = cm.get("target", ""); cs = cm.get("source", "")
    nt = sum(1 for r in rows if str(r.get(ct, "") or "").strip()) if ct else 0
    ns2= sum(1 for r in rows if str(r.get(cs, "") or "").strip()) if cs else 0
    col_trans = ct if nt >= ns2 and nt > 0 else cs
    log(f"  Tradução: '{'target' if col_trans==ct else 'source'}' ({max(nt,ns2)} preench.)")
    upd = ins = skip = 0
    for row in rows:
        k = str(row.get(col_key, "") or "").strip()
        v = str(row.get(col_trans, "") or "").strip()
        if not k or not v: skip += 1; continue
        e = idx.get(k.lower())
        if e: e.translation = v; upd += 1
        else:
            nn = k.split("/")[0] if "/" in k else ""; ek = k[len(nn)+1:] if "/" in k else k
            no = nsi.get(nn.lower())
            if not no: no = Namespace(nn); lf.add(no); nsi[nn.lower()] = no
            ne = Entry(ek, v, 0, is_hash=True); no.add(ne)
            idx[k.lower()] = ne; idx[ek.lower()] = ne; ins += 1
    log(f"\n  ✔ Actualizadas:{upd}  ✚ Inseridas:{ins}  – Ignoradas:{skip}")
    if upd + ins == 0: log("AVISO: nenhuma entrada processada"); return False
    # Reordenar LOCRES pela ordem exacta do CSV — linha a linha
    log("\nA reordenar pela ordem do CSV...")
    # Mapa id(entry) → namespace original (construído uma vez, O(n))
    entry_ns = {id(e): ns for ns in lf for e in ns}
    # Ordem dos namespaces e das entries conforme o CSV
    ns_entries_ordered = {}  # ns.name → [entries em ordem do CSV]
    ns_name_map = {ns.name.lower(): ns for ns in lf}
    placed = set()
    ns_order_list = []  # ordem de aparição dos namespaces no CSV
    for row in rows:
        k = str(row.get(col_key, "") or "").strip()
        if not k: continue
        e = idx.get(k.lower())
        if e is None or id(e) in placed: continue
        placed.add(id(e))
        orig_ns = entry_ns.get(id(e))
        if orig_ns is None: continue
        ns_key = orig_ns.name
        if ns_key not in ns_entries_ordered:
            ns_entries_ordered[ns_key] = []
            ns_order_list.append(ns_key)
        ns_entries_ordered[ns_key].append(e)
    # Construir novo LocresFile
    # pylocres reordena namespaces por nome — não pode haver dois com o mesmo nome
    # Extras ficam no fim das entries do seu namespace (após as entries do CSV)
    new_lf = LocresFile()
    new_lf.version = lf.version
    # Juntar: entries do CSV + extras no mesmo namespace
    all_ns = list(ns_order_list)  # namespaces mencionados no CSV
    for ns in lf:  # namespaces não no CSV → no fim
        if ns.name not in ns_entries_ordered:
            all_ns.append(ns.name)
    for ns_name in all_ns:
        new_ns = Namespace(ns_name)
        new_lf.add(new_ns)
        # Entries do CSV primeiro
        for e in ns_entries_ordered.get(ns_name, []):
            new_ns.add(e)
        # Extras deste namespace no fim
        orig_ns = next((ns for ns in lf if ns.name == ns_name), None)
        if orig_ns:
            placed_in = {id(e) for e in ns_entries_ordered.get(ns_name, [])}
            for e in orig_ns:
                if id(e) not in placed_in:
                    new_ns.add(e)
    log(f"\nA escrever: {out_path}")
    new_lf.write(out_path)
    log(f"  ✔ {upd+ins} entradas | {os.path.getsize(out_path)//1024} KB")
    return True

# ─── Lógica: Exportar Locres → CSV ──────────────────────────────────────────
def locres_to_csv(locres_path, csv_path, log):
    log(f"A ler: {locres_path}")
    lf = LocresFile(); lf.read(locres_path)
    log(f"  Versão: {lf.version.name} | Namespaces: {len(lf.namespaces)}")
    rows = []
    for ns in lf:
        for e in ns:
            rows.append({
                "key":    f"{ns.name}/{e.key}",
                "source": e.translation,
                "target": "",
            })
    log(f"  {len(rows)} entradas encontradas")
    if not rows:
        log("ERRO: 0 entradas no locres"); return False
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["key", "source", "target"])
        w.writeheader(); w.writerows(rows)
    log(f"\nA escrever: {csv_path}")
    log(f"  ✔ {len(rows)} entradas | {os.path.getsize(csv_path)//1024} KB")
    return True

# ─── Lógica: Comparar ────────────────────────────────────────────────────────
def _read_dict(path):
    for enc in ["utf-8-sig", "utf-8", "cp1252", "latin-1"]:
        try:
            with open(path, encoding=enc, newline="") as f:
                return {r["key"].strip(): r for r in csv.DictReader(f)}, enc
        except: continue
    return {}, ""

def _tcol(rows):
    if not rows: return "", ""
    s = next(iter(rows.values()))
    cm = {c.lower().strip(): c for c in s.keys()}
    ct = cm.get("target", ""); cs = cm.get("source", "")
    nt = sum(1 for r in rows.values() if str(r.get(ct,"") or "").strip()) if ct else 0
    ns = sum(1 for r in rows.values() if str(r.get(cs,"") or "").strip()) if cs else 0
    return (ct, "target") if nt >= ns and nt > 0 else (cs, "source")

def compare_csvs(pa, pb, mode):
    a, _ = _read_dict(pa); b, _ = _read_dict(pb)
    ca, _ = _tcol(a); cb, _ = _tcol(b)
    oa = sorted(k for k in a if k not in b)
    ob = sorted(k for k in b if k not in a)
    df = sorted(k for k in (a.keys() & b.keys())
                if str(a[k].get(ca,"") or "").strip() != str(b[k].get(cb,"") or "").strip())
    ta = T("compare.tag_only_a"); tb2 = T("compare.tag_only_b"); td = T("compare.tag_diff")
    res = []
    if mode in ("missing_in_b", "all"):
        for k in oa:
            res.append((ta,  k, str(a[k].get("source","") or "").strip(), str(a[k].get("target","") or "").strip()))
    if mode in ("missing_in_a", "all"):
        for k in ob:
            res.append((tb2, k, str(b[k].get("source","") or "").strip(), str(b[k].get("target","") or "").strip()))
    if mode in ("different", "all"):
        for k in df: res.append((td, k, str(a[k].get(ca,"") or "").strip(), str(b[k].get(cb,"") or "").strip()))
    return res, {"only_a": len(oa), "only_b": len(ob), "different": len(df)}


# ════════════════════════════════════════════════════════════════════════════
# APLICAÇÃO
# ════════════════════════════════════════════════════════════════════════════
class App(tk.Tk):
    def __init__(self, settings, rpc=None):
        super().__init__()
        self._s = settings
        self._rpc = rpc
        self.title(T("app.title"))
        self.resizable(True, True)
        self.minsize(960, 700)
        _icon = next((p for p in [
            os.path.join(ASSETS, "Data", "LocresToolsIcon.ico"),
            os.path.join(BASE,   "Data", "LocresToolsIcon.ico"),
        ] if os.path.isfile(p)), "")
        self._app_icon = _icon
        if _icon:
            try: self.after(50, lambda i=_icon: self.iconbitmap(i))
            except: pass
        global _ICONS_ONLY
        self._icon_widgets      = []  # lista para Style 2
        self._transparent_widgets = []  # lista para Modo Botão Transparente
        _ICONS_ONLY = self._s.get("icons_only", "false") == "true"
        _session_log_init()
        self._rebuild()
        geo = self._s.get("geometry", "")
        if geo:
            try:
                # Validate geometry before applying
                match = re.match(r'(\d+)x(\d+)\+([-\d]+)\+([-\d]+)', geo)
                if match:
                    w, h, x, y = int(match.group(1)), int(match.group(2)), int(match.group(3)), int(match.group(4))
                    sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
                    # Clamp coordinates to screen bounds
                    x = max(0, min(x, sw - w)) if x >= 0 else 0
                    y = max(0, min(y, sh - h)) if y >= 0 else 0
                    geo = f"{w}x{h}+{x}+{y}"
                self.geometry(geo)
            except: pass
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _on_close(self):
        geo = self.geometry()
        # Validate geometry - ensure positive coordinates
        try:
            match = re.match(r'(\d+)x(\d+)\+([-\d]+)\+([-\d]+)', geo)
            if match:
                w, h, x, y = int(match.group(1)), int(match.group(2)), int(match.group(3)), int(match.group(4))
                sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
                # Clamp coordinates to screen bounds
                x = max(0, min(x, sw - w)) if x >= 0 else max(0, sw - w)
                y = max(0, min(y, sh - h)) if y >= 0 else max(0, sh - h)
                geo = f"{w}x{h}+{x}+{y}"
        except: pass
        self._s["geometry"] = geo
        save_settings(self._s)
        self.destroy()

    def _rebuild(self):
        """Reconstrói toda a UI (chamado ao mudar tema ou idioma)."""
        self.configure(bg=C["bg"])
        for w in self.winfo_children(): w.destroy()
        self._icon_widgets       = []  # limpar lista — widgets antigos foram destruídos
        self._transparent_widgets = []  # limpar lista do Modo Botão Transparente
        _TIP_WIDGETS.clear()           # limpar tracking de tooltips — widgets recriados
        self._apply_ttk_style()
        _ic = getattr(self, "_app_icon", "")
        if _ic and os.path.isfile(_ic):
            try: self.after(50, lambda i=_ic: self.iconbitmap(i))
            except: pass
        # Aplicar opções de lista depois de tudo estar construído
        self.after(300, self._apply_all_list_options)

        # ── Header ────────────────────────────────────────────────────────
        hdr = tk.Frame(self, bg=C["bg2"])
        hdr.pack(fill="x")
        tk.Frame(hdr, bg=C["accent"], height=3).pack(fill="x")
        hrow = tk.Frame(hdr, bg=C["bg2"], padx=14, pady=8)
        hrow.pack(fill="x")
        # Logo — ícone real do .ico
        try:
            from PIL import Image, ImageTk
            _ico = os.path.join(ASSETS, "Data", "LocresToolsIcon.ico")
            _pil = Image.open(_ico).resize((48, 48), Image.LANCZOS)
            self._hdr_img = ImageTk.PhotoImage(_pil)
            tk.Label(hrow, image=self._hdr_img, bg=C["bg2"]).pack(side="left", padx=(0, 8))
        except Exception:
            tk.Label(hrow, text=T("app.header_icon"), font=("Segoe UI", 16),
                     bg=C["bg2"], fg=C["accent"]).pack(side="left", padx=(0, 8))
        self._hdr_var = tk.StringVar(value=f"LocresTools {VERSION}")
        tk.Label(hrow, textvariable=self._hdr_var, font=("Segoe UI", 11, "bold"),
                 bg=C["bg2"], fg=C["fg"]).pack(side="left")
        # Botões topo direito — Frame+Label para centramento perfeito do ícone
        def _mk_hdr_btn(parent, text, cmd, color):
            bg = _tint(color)
            fr = tk.Frame(parent, bg=bg, cursor="hand2", padx=8, pady=4)
            lbl = tk.Label(fr, text=text, font=("Segoe UI", 10),
                           bg=bg, fg=color, anchor="center", justify="center")
            lbl.pack(expand=True, fill="both")
            def _rest_bg():
                """Bg correcto conforme estado actual do Modo Transparente."""
                return C["bg2"] if (self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY) else bg
            def _enter(_):
                if self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY:
                    lbl.config(fg=_lighten(color))  # só texto muda — hover subtil
                else:
                    fr.config(bg=color); lbl.config(bg=color, fg=C["bg"])
            def _leave(_):
                _b = _rest_bg()
                fr.config(bg=_b); lbl.config(bg=_b, fg=color)
            for w in (fr, lbl):
                w.bind("<Button-1>", lambda _, c=cmd: c())
                w.bind("<Enter>",    _enter, add=True)
                w.bind("<Leave>",    _leave, add=True)
            return fr, lbl
        _sf, _sl = _mk_hdr_btn(hrow, T("app.settings_btn"), self._open_settings, C["accent"])
        _sf.pack(side="right", padx=(4, 0))
        self._reg_lbl(_sl, T("app.settings_btn"))
        self._reg_transp([_sf, _sl], _tint(C["accent"]))  # Modo Botão Transparente
        _if, _il = _mk_hdr_btn(hrow, T("app.info_btn"), self._open_info, C["blue"])
        _if.pack(side="right")
        self._info_btn_w = _if
        self._reg_lbl(_il, T("app.info_btn"))
        self._reg_transp([_if, _il], _tint(C["blue"]))    # Modo Botão Transparente
        tk.Frame(hdr, bg=C["bg3"], height=1).pack(fill="x")

        # ── Notebook + Sidebar ────────────────────────────────────────────
        self._nb_container = tk.Frame(self, bg=C["bg"])
        self._nb_container.pack(fill="both", expand=True, padx=6, pady=6)

        # Sidebar (Modo Botão) — criada mas oculta em modo normal
        self._side_bar = tk.Frame(self._nb_container, bg=C["bg2"], width=52)
        tk.Frame(self._nb_container, bg=C["bg4"], width=1).pack(side="left", fill="y")  # separador (pack depois)

        self.nb = ttk.Notebook(self._nb_container)
        self.nb.pack(fill="both", expand=True)
        self.nb.bind("<<NotebookTabChanged>>", self._on_tab_change)
        self.nb.bind("<<NotebookTabChanged>>", self._update_sb_active, add=True)

        t1 = ttk.Frame(self.nb); self.nb.add(t1, text=f"  {T('tabs.import')}  ")
        t2 = ttk.Frame(self.nb); self.nb.add(t2, text=f"  {T('tabs.compare')}  ")
        t3 = ttk.Frame(self.nb); self.nb.add(t3, text=f"  {T('tabs.editor')}  ")
        t4 = ttk.Frame(self.nb); self.nb.add(t4, text=f"  {T('tabs.merge')}  ")

        # Botões da sidebar — um por aba
        _tab_icons  = [T("tabs.import"), T("tabs.compare"), T("tabs.editor"), T("tabs.merge")]
        self._sb_colors = [C["accent"], C["red"], C["blue"], C["green"]]
        self._sb_btns = []
        for _i, _txt in enumerate(_tab_icons):
            _icon  = _txt.strip().split()[0]
            _color = self._sb_colors[_i]
            _transp0 = self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY
            _bg = C["bg2"] if _transp0 else _tint(_color)
            _fr = tk.Frame(self._side_bar, bg=_bg, cursor="hand2")
            _fr.pack(fill="x", pady=(0, 1))
            _lbl = tk.Label(_fr, text=_icon, font=("Segoe UI", 16),
                            bg=_bg, fg=_color, pady=10, padx=8, anchor="center", justify="center")
            # Registar na lista transparente para toggle automático
            self._reg_transp([_fr, _lbl], _tint(_color))
            _lbl.pack(fill="both", expand=True)
            def _make_sb_cmd(idx): return lambda _=None: self.nb.select(idx)
            def _sb_enter(e, f=_fr, l=_lbl, c=_color):
                if self._get_sb_active() == self._sb_btns.index((f, l)): return
                _transp = self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY
                if _transp: f.config(bg=C["bg2"]); l.config(bg=C["bg2"], fg=_lighten(c))
                else:       f.config(bg=C["bg4"]); l.config(bg=C["bg4"], fg=C["fg"])
            def _sb_leave(e, f=_fr, l=_lbl, i=_i, c=_color):
                if self._get_sb_active() == i: return
                _transp = self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY
                if _transp: f.config(bg=C["bg2"]); l.config(bg=C["bg2"], fg=c)
                else:       f.config(bg=_tint(c)); l.config(bg=_tint(c), fg=c)
            for _w in (_fr, _lbl):
                _w.bind("<Button-1>", _make_sb_cmd(_i), add=True)
                _w.bind("<Enter>",    _sb_enter, add=True)
                _w.bind("<Leave>",    _sb_leave, add=True)
            add_tip(_lbl, _txt.strip(), triggers=[_fr, _lbl])
            self._sb_btns.append((_fr, _lbl))

        # Botão de saída — fundo da sidebar
        tk.Frame(self._side_bar, bg=C["bg4"], height=1).pack(fill="x", pady=(4, 0))
        _transp0 = self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY
        _ex_bg = C["bg2"] if _transp0 else _tint(C["red"])
        _ex_fr = tk.Frame(self._side_bar, bg=_ex_bg, cursor="hand2")
        _ex_fr.pack(fill="x", side="bottom", pady=(0, 4))
        _ex_lbl = tk.Label(_ex_fr, text="⏏", font=("Segoe UI Symbol", 20),
                           bg=_ex_bg, fg=C["red"], pady=10, padx=8, anchor="center")
        _ex_lbl.pack(fill="both", expand=True)
        def _ex_enter(_):
            _transp = self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY
            if _transp: _ex_fr.config(bg=C["bg2"]); _ex_lbl.config(bg=C["bg2"], fg=_lighten(C["red"]))
            else:        _ex_fr.config(bg=C["red"]);    _ex_lbl.config(bg=C["red"],   fg=C["bg"])
        def _ex_leave(_):
            _transp = self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY
            if _transp: _ex_fr.config(bg=C["bg2"]); _ex_lbl.config(bg=C["bg2"], fg=C["red"])
            else:        _ex_fr.config(bg=_ex_bg);   _ex_lbl.config(bg=_ex_bg,   fg=C["red"])
        for _w in (_ex_fr, _ex_lbl):
            _w.bind("<Button-1>", lambda _: self.destroy())
            _w.bind("<Enter>",    _ex_enter, add=True)
            _w.bind("<Leave>",    _ex_leave, add=True)
        self._reg_transp([_ex_fr, _ex_lbl], _tint(C["red"]))
        add_tip(_ex_lbl, T("app.exit_tip"), triggers=[_ex_fr, _ex_lbl])

        self._build_import(t1)
        self._build_compare(t2)
        self._build_editor(t3)
        self._build_merge(t4)

        # Ctrl+S
        self.bind_all("<Control-s>", lambda _: self._ed_save())
        self.bind_all("<Control-S>", lambda _: self._ed_save())
        # Aplicar layout correcto após rebuild
        self.after(10, lambda: self._apply_icon_mode(_ICONS_ONLY))

    def _apply_all_list_options(self, _from_rebuild=False):
        """Aplica opções de lista de todas as tabelas guardadas em Settings.ini."""
        import os as _os3
        from configparser import ConfigParser as _CP3
        cfg = _CP3()
        cfg.read(SETTINGS, encoding="utf-8")
        _sm = {"editor":"ED.Treeview","compare":"LT.Treeview",
               "import":"IL.Treeview","ref":"REF.Treeview","merge":"IL.Treeview"}
        _ta = {"editor":"etree","compare":"ctree","import":"_i_locres_tree",
               "ref":"_ref_tree","merge":"mtree"}
        for tid in ("editor","compare","import","ref","merge"):
            sec = f"table_{tid}"
            if not cfg.has_section(sec): continue
            try:
                cg  = lambda k, fb="", _s=sec: cfg.get(_s, k, fallback=fb)
                sn  = _sm[tid]
                fam = cg("font_family","Consolas"); sz = int(cg("font_size","9"))
                rh  = int(cg("row_height","28"))
                bl  = cg("font_bold","0")=="1"; it = cg("font_italic","0")=="1"
                hfam= cg("hdr_font_family","Segoe UI"); hsz=int(cg("hdr_font_size","10"))
                hbl = cg("hdr_font_bold","1")=="1"; hit=cg("hdr_font_italic","0")=="1"
                _f  = (fam,sz,"bold italic") if (bl and it) else (fam,sz,"bold") if bl else (fam,sz,"italic") if it else (fam,sz)
                _hf = (hfam,hsz,"bold italic") if (hbl and hit) else (hfam,hsz,"bold") if hbl else (hfam,hsz,"italic") if hit else (hfam,hsz)
                st  = ttk.Style(self)
                st.configure(sn, font=_f, rowheight=rh)
                st.configure(f"{sn}.Heading", font=_hf)
                tree = getattr(self, _ta[tid], None)
                if tree and hasattr(tree,"winfo_exists") and tree.winfo_exists():
                    cur = cg("cursor","")
                    if cur:
                        try: tree.config(cursor=cur)
                        except: pass
                    for i, col in enumerate(list(tree["columns"])):
                        try:
                            w = cg(f"col{i}_width","").strip()
                            a = cg(f"col{i}_align","")
                            v = cg(f"col{i}_visible","1")
                            if w: tree.column(col, width=int(w))
                            if a: tree.column(col, anchor=a)
                            if v=="0": tree.column(col, width=0, minwidth=0, stretch=False)
                        except: pass
            except Exception: pass

    def _apply_ttk_style(self):
        s = ttk.Style(self); s.theme_use("default")
        s.configure("TNotebook", background=C["bg"], borderwidth=0, tabmargins=[0,0,0,0])
        s.configure("TNotebook.Tab",
                    background=C.get("tab_bg", C["bg3"]),
                    foreground=C.get("tab_fg", C["fg2"]),
                    font=("Segoe UI", 10, "bold"), padding=[16, 8],
                    borderwidth=0, relief="flat")
        s.map("TNotebook.Tab",
              background=[("selected", C.get("tab_active_bg", C["accent"])),
                          ("active",   C.get("tab_hover_bg",  C["bg4"]))],
              foreground=[("selected", C.get("tab_active_fg", C["bg"])),
                          ("active",   C["fg"])],
              expand=     [("selected", [1,1,1,0])])
        # Estilo sem tabs — usado em Modo Botão
        s.layout("NoTabs.TNotebook", [("Notebook.client", {"sticky": "nswe"})])
        s.configure("NoTabs.TNotebook", background=C["bg"], borderwidth=0, tabmargins=[0,0,0,0])
        s.layout("NoTabs.TNotebook.Tab", [])  # tabs sem layout = invisíveis
        s.configure("NoTabs.TNotebook.Tab", padding=[0,0,0,0])
        s.configure("TFrame", background=C["bg"])
        # LT + ED — Editor CSV e Comparar
        for n in ("LT", "ED"):
            s.configure(f"{n}.Treeview",
                        background=C["tbl_bg"], foreground=C["tbl_fg"],
                        fieldbackground=C["tbl_bg"], rowheight=28,
                        font=("Consolas", 9), borderwidth=0)
            s.configure(f"{n}.Treeview.Heading",
                        background=C["tbl_hdr_bg"], foreground=C["tbl_hdr_fg"],
                        font=("Segoe UI", 10, "bold"), relief="flat", padding=8)
            s.map(f"{n}.Treeview",
                  background=[("selected", C["tbl_sel_bg"])],
                  foreground=[("selected", C["tbl_sel_fg"])])
        # IL — tabela LOCRES da aba Importar
        s.configure("IL.Treeview",
                    background=C["tbl_bg"], foreground=C["tbl_fg"],
                    fieldbackground=C["tbl_bg"], rowheight=28,
                    font=("Consolas", 9), borderwidth=0)
        s.configure("IL.Treeview.Heading",
                    background=C["tbl_hdr_bg"], foreground=C["tbl_hdr_fg"],
                    font=("Segoe UI", 10, "bold"), relief="flat", padding=8)
        s.map("IL.Treeview",
              background=[("selected", C["tbl_sel_bg"])],
              foreground=[("selected", C["tbl_sel_fg"])])
        # CMP — aba Comparar: selecção em azul
        s.configure("CMP.Treeview",
                    background=C["tbl_bg"], foreground=C["tbl_fg"],
                    fieldbackground=C["tbl_bg"], rowheight=28,
                    font=("Consolas", 9), borderwidth=0)
        s.configure("CMP.Treeview.Heading",
                    background=C["tbl_hdr_bg"], foreground=C["tbl_hdr_fg"],
                    font=("Segoe UI", 10, "bold"), relief="flat", padding=8)
        s.map("CMP.Treeview",
              background=[("selected", C["tbl_cmp_sel_bg"])],
              foreground=[("selected", C["tbl_cmp_sel_fg"])])
        # REF — painel de referência: selecção a vermelho
        s.configure("REF.Treeview",
                    background=C["tbl_bg"], foreground=C["tbl_fg"],
                    fieldbackground=C["tbl_bg"], rowheight=28,
                    font=("Consolas", 9), borderwidth=0)
        s.configure("REF.Treeview.Heading",
                    background=C["tbl_hdr_bg"], foreground=C["tbl_hdr_fg"],
                    font=("Segoe UI", 10, "bold"), relief="flat", padding=8)
        s.map("REF.Treeview",
              background=[("selected", C["tbl_ref_sel_bg"])],
              foreground=[("selected", C["tbl_ref_sel_fg"])])
        s.configure("TScrollbar", background=C["bg3"], troughcolor=C["bg2"],
                    borderwidth=0, arrowcolor=C["fg3"], relief="flat")
        s.map("TScrollbar", background=[("active", C["bg4"])])
        s.configure("TCombobox",
                    fieldbackground=C["bg3"], background=C["bg3"],
                    foreground=C["fg"], selectbackground=C["bg4"],
                    selectforeground=C["fg"], borderwidth=0)
        s.map("TCombobox", fieldbackground=[("readonly", C["bg3"])])
        # Progressbar — estilo temático com cores do tema
        s.configure("Themed.Horizontal.TProgressbar",
                    troughcolor=C.get("pb_trough", C["bg3"]),
                    background=C.get("pb_fill",    C["green"]),
                    bordercolor=C.get("pb_trough", C["bg3"]),
                    lightcolor=C.get("pb_fill",    C["green"]),
                    darkcolor=C.get("pb_fill",     C["green"]),
                    thickness=14, borderwidth=0)

    # ── Definições ────────────────────────────────────────────────────────
    def _on_tab_change(self, _):
        if not self._rpc: return
        try:
            tab_idx = self.nb.index(self.nb.select())
            tab_names = [
                T("tabs.import"),
                T("tabs.compare"),
                T("tabs.editor"),
                T("tabs.merge"),
            ]
            tab = tab_names[tab_idx] if tab_idx < len(tab_names) else "?"
            self._rpc.update(
                state   = tab,
                details = "LocresTools",
                large_image = "logo",
                large_text  = f"LocresTools {VERSION}",
            )
        except Exception:
            pass


    # ── Janela "Opções de Lista" ──────────────────────────────────────────────
    _list_opts_wins = {}

    def _show_list_options(self, table_id):
        try:
            self._show_list_options_impl(table_id)
        except Exception as _e:
            import traceback
            tk.messagebox.showerror("Erro Opções de Lista", traceback.format_exc())
    def _show_list_options_impl(self, table_id):
        existing = self.__class__._list_opts_wins.get(table_id)
        if existing and existing.winfo_exists():
            existing.lift(); existing.focus_force(); return

        NAMES = {"editor":"Editor CSV","compare":"Comparar","import":"Importar","ref":"Referência","merge":"Merge"}
        COLS  = {"editor":["#","Chave","Source","Target"],"compare":["#","Chave","Source","Target"],
                 "import":["Chave","Source","Target"],"ref":["#","Chave","Source","Target"],"merge":["Chave","Source","Target"]}
        name = NAMES.get(table_id, table_id)
        ini  = f"table_{table_id}"
        import os as _os
        from configparser import ConfigParser as _CP
        _cfg = _CP(); _cfg.read(SETTINGS, encoding="utf-8")
        cg = lambda k, fb="": _cfg.get(ini, k, fallback=fb) if _cfg.has_section(ini) else fb
        def cs(k, v):
            if not _cfg.has_section(ini): _cfg.add_section(ini)
            _cfg.set(ini, k, str(v))
        def sv():
            with open(SETTINGS, "w", encoding="utf-8") as fh: _cfg.write(fh)

        win = tk.Toplevel(self)
        win.title(f"Opções de Lista — {name}")
        win.configure(bg=C["bg"])
        win.attributes("-topmost", True)
        win.resizable(False, False)
        self.__class__._list_opts_wins[table_id] = win
        win.protocol("WM_DELETE_WINDOW",
            lambda: (win.grab_release(), win.destroy(), self.__class__._list_opts_wins.pop(table_id, None)))
        # Ícone igual ao da app
        try:
            if getattr(self, "_app_icon", ""):
                win.iconbitmap(self._app_icon)
        except Exception: pass
        win.grab_set()  # modal — bloqueia janela principal

        # Header
        tk.Frame(win, bg=C["accent"], height=3).pack(fill="x")
        tk.Label(win, text=f"Opções de Lista — {name}",
                 font=("Segoe UI",11,"bold"), bg=C["bg"], fg=C["accent"],
                 padx=14, pady=8).pack(anchor="w")
        tk.Frame(win, bg=C["bg3"], height=1).pack(fill="x")

        # Botões fundo
        tk.Frame(win, bg=C["bg3"], height=1).pack(side="bottom", fill="x")
        bot = tk.Frame(win, bg=C["bg"], padx=12, pady=8)
        bot.pack(side="bottom", fill="x")

        # Notebook
        nb = ttk.Notebook(win)
        nb.pack(fill="both", expand=True, padx=10, pady=10)

        def tab(label):
            f = tk.Frame(nb, bg=C["bg2"], padx=14, pady=12)
            nb.add(f, text=f"  {label}  ")
            return f

        def lrow(parent, lbl):
            r = tk.Frame(parent, bg=C["bg2"]); r.pack(fill="x", pady=4)
            tk.Label(r, text=lbl, font=("Segoe UI",9), bg=C["bg2"],
                     fg=C["fg2"], width=20, anchor="w").pack(side="left")
            return r

        def entry_(parent, var):
            tk.Entry(parent, textvariable=var, width=18,
                     bg=C["bg3"], fg=C["fg"], insertbackground=C["fg"],
                     relief="flat", bd=3).pack(side="left")

        def spin_(parent, var, lo, hi):
            tk.Spinbox(parent, textvariable=var, from_=lo, to=hi, width=6,
                       bg=C["bg3"], fg=C["fg"], buttonbackground=C["bg4"],
                       relief="flat", bd=3).pack(side="left")

        def chk_(parent, lbl, var):
            tk.Checkbutton(parent, text=lbl, variable=var,
                           bg=C["bg2"], fg=C["fg"], selectcolor=C["bg3"],
                           activebackground=C["bg2"],
                           font=("Segoe UI",9)).pack(side="left", padx=(0,8))

        # ── TAB 1: Linhas ───────────────────────────────────────────
        t1 = tab("Linhas")

        r = lrow(t1, "Família de fonte")
        fam_v = tk.StringVar(value=cg("font_family","Consolas"))
        entry_(r, fam_v)

        r = lrow(t1, "Tamanho (pt)")
        sz_v = tk.StringVar(value=cg("font_size","9"))
        spin_(r, sz_v, 6, 32)

        r = lrow(t1, "Estilo")
        bold_v = tk.BooleanVar(value=cg("font_bold","0")=="1")
        ital_v = tk.BooleanVar(value=cg("font_italic","0")=="1")
        undr_v = tk.BooleanVar(value=cg("font_underline","0")=="1")
        chk_(r,"Negrito",bold_v); chk_(r,"Itálico",ital_v); chk_(r,"Sublinhado",undr_v)

        r = lrow(t1, "Altura das linhas")
        rh_v = tk.StringVar(value=cg("row_height","28"))
        spin_(r, rh_v, 16, 60)
        tk.Label(r, text="px", bg=C["bg2"], fg=C["fg3"], font=("Segoe UI",8)).pack(side="left", padx=3)

        # ── TAB 2: Cabeçalhos ───────────────────────────────────────
        t2 = tab("Cabeçalhos")

        r = lrow(t2, "Família de fonte")
        hfam_v = tk.StringVar(value=cg("hdr_font_family","Segoe UI"))
        entry_(r, hfam_v)

        r = lrow(t2, "Tamanho (pt)")
        hsz_v = tk.StringVar(value=cg("hdr_font_size","10"))
        spin_(r, hsz_v, 6, 32)

        r = lrow(t2, "Estilo")
        hbold_v = tk.BooleanVar(value=cg("hdr_font_bold","1")=="1")
        hital_v = tk.BooleanVar(value=cg("hdr_font_italic","0")=="1")
        chk_(r,"Negrito",hbold_v); chk_(r,"Itálico",hital_v)

        # ── TAB 3: Colunas ──────────────────────────────────────────
        t3 = tab("Colunas")
        cols = COLS.get(table_id,[])
        cw_v=[]; ca_v=[]; cv_v=[]
        for i, col in enumerate(cols):
            r = tk.Frame(t3, bg=C["bg2"]); r.pack(fill="x", pady=4)
            tk.Label(r, text=col, font=("Segoe UI",9,"bold"), bg=C["bg2"],
                     fg=C["accent"], width=10, anchor="w").pack(side="left")
            wv = tk.StringVar(value=cg(f"col{i}_width",""))
            tk.Entry(r, textvariable=wv, width=7, bg=C["bg3"], fg=C["fg"],
                     insertbackground=C["fg"], relief="flat", bd=3).pack(side="left")
            tk.Label(r, text="px", bg=C["bg2"], fg=C["fg3"],
                     font=("Segoe UI",8)).pack(side="left", padx=(2,10))
            av = tk.StringVar(value=cg(f"col{i}_align","w"))
            for sym, val in [("⇐","w"),("⇔","center"),("⇒","e")]:
                tk.Radiobutton(r, text=sym, variable=av, value=val,
                               bg=C["bg2"], fg=C["fg"], selectcolor=C["bg3"],
                               activebackground=C["bg2"],
                               font=("Segoe UI",9)).pack(side="left")
            vv = tk.BooleanVar(value=cg(f"col{i}_visible","1")=="1")
            tk.Checkbutton(r, text="Visível", variable=vv, bg=C["bg2"], fg=C["fg"],
                           selectcolor=C["bg3"], activebackground=C["bg2"],
                           font=("Segoe UI",9)).pack(side="left", padx=(10,0))
            cw_v.append(wv); ca_v.append(av); cv_v.append(vv)

        # ── TAB 4: Outros ───────────────────────────────────────────
        t4 = tab("Outros")
        r = lrow(t4, "Cursor ao passar")
        cur_v = tk.StringVar(value=cg("cursor",""))
        ttk.Combobox(r, textvariable=cur_v,
                     values=["","hand2","arrow","crosshair","fleur"],
                     width=14, state="readonly").pack(side="left")

        # ── Aplicar / Repor / Fechar ─────────────────────────────────
        def do_apply():
            # ── Guardar no ficheiro ──────────────────────────────────
            cs("font_family",    fam_v.get())
            cs("font_size",      sz_v.get())
            cs("font_bold",      "1" if bold_v.get() else "0")
            cs("font_italic",    "1" if ital_v.get() else "0")
            cs("font_underline", "1" if undr_v.get() else "0")
            cs("row_height",     rh_v.get())
            cs("hdr_font_family",hfam_v.get())
            cs("hdr_font_size",  hsz_v.get())
            cs("hdr_font_bold",  "1" if hbold_v.get() else "0")
            cs("hdr_font_italic","1" if hital_v.get() else "0")
            cs("cursor",         cur_v.get())
            for i in range(len(cols)):
                cs(f"col{i}_width",   cw_v[i].get())
                cs(f"col{i}_align",   ca_v[i].get())
                cs(f"col{i}_visible", "1" if cv_v[i].get() else "0")
            sv()
            # ── Aplicar ao estilo TTK imediatamente ──────────────────
            _sm = {"editor":"ED.Treeview","compare":"LT.Treeview",
                   "import":"IL.Treeview","ref":"REF.Treeview","merge":"IL.Treeview"}
            _ta = {"editor":"etree","compare":"ctree","import":"_i_locres_tree",
                   "ref":"_ref_tree","merge":"mtree"}
            sn   = _sm.get(table_id)
            tree = getattr(self, _ta.get(table_id,""), None)
            if sn:
                fam = fam_v.get(); sz = int(sz_v.get())
                rh  = int(rh_v.get())
                hfam = hfam_v.get(); hsz = int(hsz_v.get())
                _f  = (fam, sz, "bold italic") if (bold_v.get() and ital_v.get()) else                       (fam, sz, "bold")   if bold_v.get() else                       (fam, sz, "italic") if ital_v.get() else (fam, sz)
                _hf = (hfam, hsz, "bold italic") if (hbold_v.get() and hital_v.get()) else                       (hfam, hsz, "bold")   if hbold_v.get() else                       (hfam, hsz, "italic") if hital_v.get() else (hfam, hsz)
                st = ttk.Style(self)
                st.configure(sn, font=_f, rowheight=rh)
                st.configure(f"{sn}.Heading", font=_hf)
                self.update_idletasks()
            if tree and hasattr(tree, "winfo_exists") and tree.winfo_exists():
                cur = cur_v.get()
                if cur:
                    try: tree.config(cursor=cur)
                    except: pass
                for i, col in enumerate(list(tree["columns"])):
                    try:
                        w = cw_v[i].get().strip()
                        a = ca_v[i].get()
                        v = cv_v[i].get()
                        if w: tree.column(col, width=int(w))
                        if a: tree.column(col, anchor=a)
                        if not v: tree.column(col, width=0, minwidth=0, stretch=False)
                    except: pass

        def do_reset():
            # Remover secção do ficheiro
            if _cfg.has_section(ini): _cfg.remove_section(ini)
            with open(SETTINGS, "w", encoding="utf-8") as fh: _cfg.write(fh)
            # Repor estilo TTK
            self._apply_ttk_style()
            # Repor valores na janela para os defaults
            fam_v.set("Consolas");   sz_v.set("9")
            bold_v.set(False);       ital_v.set(False);  undr_v.set(False)
            rh_v.set("28")
            hfam_v.set("Segoe UI"); hsz_v.set("10")
            hbold_v.set(True);       hital_v.set(False)
            cur_v.set("")
            for i in range(len(cols)):
                cw_v[i].set(""); ca_v[i].set("w"); cv_v[i].set(True)

        mkbtn_c(bot,"Aplicar",do_apply,C["green"], px=12).pack(side="left",padx=(0,6))
        mkbtn_c(bot,"Repor",  do_reset,C["orange"],px=12).pack(side="left")
        mkbtn_c(bot,"Fechar", win.destroy,C["red"],px=12).pack(side="right")
        # Centrar com tamanho real do conteúdo
        win.update_idletasks()
        w = win.winfo_reqwidth(); h = min(win.winfo_reqheight() + 20, 600)
        x = self.winfo_x() + (self.winfo_width()  - w) // 2
        y = self.winfo_y() + (self.winfo_height() - h) // 2
        win.geometry(f"{w}x{h}+{x}+{y}")


    def _apply_list_options(self, table_id, opts=None):
        """Aplica as opções à tabela. opts=dict directo ou None para ler do ficheiro."""
        if opts is None:
            import os as _os2
            from configparser import ConfigParser as _CP2
            INI_SECTION = f"table_{table_id}"
            _cfg2 = _CP2()
            _cfg2.read(_os2.path.join(BASE, "Settings.ini"), encoding="utf-8")
            cfg_get = lambda k, fb="": _cfg2.get(INI_SECTION, k, fallback=fb) if _cfg2.has_section(INI_SECTION) else fb
        else:
            cfg_get = lambda k, fb="": opts.get(k, fb)

        # ── Fonte das linhas ──
        fam  = cfg_get("font_family", "Consolas")
        sz   = int(cfg_get("font_size", "9"))
        bold = cfg_get("font_bold", "0") == "1"
        ital = cfg_get("font_italic", "0") == "1"
        rh   = int(cfg_get("row_height", "28"))
        cur  = cfg_get("cursor", "")

        # ── Fonte dos cabeçalhos ──
        hfam  = cfg_get("hdr_font_family", "Segoe UI")
        hsz   = int(cfg_get("hdr_font_size", "10"))
        hbold = cfg_get("hdr_font_bold", "1") == "1"
        hital = cfg_get("hdr_font_italic", "0") == "1"

        # Construir strings de fonte correctas para tkinter
        fstyle  = " ".join(filter(None, ["bold" if bold else "", "italic" if ital else ""]))
        hfstyle = " ".join(filter(None, ["bold" if hbold else "", "italic" if hital else ""]))
        font_str  = f"{{{fam}}} {sz}" + (f" {fstyle}" if fstyle else "")
        hfont_str = f"{{{hfam}}} {hsz}" + (f" {hfstyle}" if hfstyle else "")

        # Mapeamento tabela → (estilo ttk, widget tree)
        def _get_tree(attr):
            t = getattr(self, attr, None)
            return t if t and t.winfo_exists() else None

        style_map = {
            "editor":  ("ED.Treeview",  _get_tree("etree")),
            "compare": ("LT.Treeview",  _get_tree("ctree")),
            "import":  ("IL.Treeview",  _get_tree("_i_locres_tree")),
            "ref":     ("REF.Treeview", _get_tree("_ref_tree")),
            "merge":   ("IL.Treeview",  _get_tree("mtree")),
        }
        style_name, tree = style_map.get(table_id, (None, None))
        if not style_name: return

        # Aplicar estilo ttk
        st = ttk.Style(self)
        _f  = (fam, sz, fstyle) if fstyle else (fam, sz)
        _hf = (hfam, hsz, hfstyle) if hfstyle else (hfam, hsz)
        st.configure(style_name, font=_f, rowheight=rh)
        st.configure(f"{style_name}.Heading", font=_hf)
        self.update_idletasks()

        if not tree: return

        # Aplicar cursor
        if cur:
            try: tree.config(cursor=cur)
            except: pass

        # Aplicar larguras e alinhamentos das colunas
        cols = list(tree["columns"])
        for i, col in enumerate(cols):
            w_str = cfg_get(f"col{i}_width", "")
            align = cfg_get(f"col{i}_align", "")
            vis   = cfg_get(f"col{i}_visible", "1")
            try:
                if w_str.strip():
                    tree.column(col, width=int(w_str))
                if align:
                    tree.column(col, anchor=align)
                if vis == "0":
                    tree.column(col, width=0, minwidth=0, stretch=False)
                elif vis == "1" and not w_str.strip():
                    pass  # manter largura actual
            except Exception:
                pass

    def _reset_list_options(self, table_id, win):
        """Remove as opções guardadas e repõe os valores por omissão."""
        INI_SECTION = f"table_{table_id}"
        if self._s.has_section(INI_SECTION):
            self._s.remove_section(INI_SECTION)
        from configparser import ConfigParser as _CP
        import os as _os
        cfg_path = _os.path.join(BASE, "Settings.ini")
        with io.open(cfg_path, "w", encoding="utf-8") as _f:
            self._s.write(_f)
        self._apply_ttk_style()
        win.destroy()
        self.__class__._list_opts_wins.pop(table_id, None)

    def _open_info(self):
        if self._settings_win and self._settings_win.winfo_exists(): return
        if self._info_win and self._info_win.winfo_exists():
            self._info_win.lift(); return
        win = tk.Toplevel(self)
        self._info_win = win
        win.protocol("WM_DELETE_WINDOW", lambda: (
            setattr(self, "_info_win", None), win.destroy()))
        win.title("Info")
        win.configure(bg=C["bg"])
        win.resizable(False, False)
        win.overrideredirect(True)  # remove a barra de título
        win.grab_set()
        _ico = os.path.join(ASSETS, "Data", "LocresToolsIcon.ico")
        _ico2 = getattr(self, "_app_icon", "")
        if _ico2 and os.path.isfile(_ico2):
            try: win.iconbitmap(_ico2)
            except: pass
        tk.Frame(win, bg=C["accent"], height=3).pack(fill="x")
        _info_hdr = tk.Label(win, text=T("info.info_title"), font=("Segoe UI", 11, "bold"),
                 bg=C["bg"], fg=C["accent"], anchor="w",
                 padx=16, pady=10)
        _info_hdr.pack(fill="x")
        tk.Frame(win, bg=C["bg3"], height=1).pack(fill="x")

        # Permitir arrastar a janela ao clicar no cabeçalho (sem barra de título)
        def _start_drag(e):
            win._drag_x = e.x_root - win.winfo_x()
            win._drag_y = e.y_root - win.winfo_y()
        def _do_drag(e):
            win.geometry(f"+{e.x_root - win._drag_x}+{e.y_root - win._drag_y}")
        _info_hdr.bind("<Button-1>", _start_drag)
        _info_hdr.bind("<B1-Motion>", _do_drag)

        inner = tk.Frame(win, bg=C["bg"], padx=12, pady=8)
        inner.pack(fill="both", expand=True)

        # Banner da app
        try:
            from PIL import Image, ImageTk
            _banner_path = os.path.join(ASSETS, "Data", "banner.png")
            _new_w = 430
            _new_h = int(576 * _new_w / 1024)
            _banner_img = Image.open(_banner_path).resize((_new_w, _new_h), Image.LANCZOS)
            _banner_tk = ImageTk.PhotoImage(_banner_img)
            _lbl_banner = tk.Label(inner, image=_banner_tk, bg=C["bg"])
            _lbl_banner.image = _banner_tk
            _lbl_banner.pack(fill="x", pady=(0, 14))
            _lbl_banner.bind("<Button-1>", _start_drag)
            _lbl_banner.bind("<B1-Motion>", _do_drag)
        except Exception:
            top = tk.Frame(inner, bg=C["bg"]); top.pack(fill="x", pady=(0, 16))
            tk.Label(top, text="⬡", font=("Segoe UI", 28),
                     bg=C["bg"], fg=C["accent"]).pack(side="left", padx=(0, 12))
            txt = tk.Frame(top, bg=C["bg"]); txt.pack(side="left", anchor="w")
            tk.Label(txt, text="LocresTools", font=("Segoe UI", 14, "bold"),
                     bg=C["bg"], fg=C["fg"]).pack(anchor="w")
            tk.Label(txt, text=T("info.info_subtitle"),
                     font=("Segoe UI", 9), bg=C["bg"], fg=C["fg3"]).pack(anchor="w")

        tk.Frame(inner, bg=C["bg3"], height=1).pack(fill="x", pady=(0, 14))

        def info_row(label, value, val_color=None):
            r = tk.Frame(inner, bg=C["bg"]); r.pack(fill="x", pady=3)
            tk.Label(r, text=label, font=("Segoe UI", 9, "bold"),
                     bg=C["bg"], fg=C["fg3"], width=14, anchor="w").pack(side="left")
            tk.Label(r, text=value, font=("Segoe UI", 10),
                     bg=C["bg"], fg=val_color or C["fg"]).pack(side="left")

        info_row(T("info.info_version"),  VERSION)
        info_row(T("info.info_dev"),       "DarkEsteves", C["accent"])
        info_row(T("info.info_contact"),   "JetDrugas@hotmail.com", C["cyan"])

        tk.Frame(inner, bg=C["bg3"], height=1).pack(fill="x", pady=(14, 10))
        mkbtn(inner, T("info.info_close"), win.destroy,
              bg=C["bg3"], px=14).pack(anchor="e")

        # Ajustar tamanho da janela ao conteúdo real
        win.update_idletasks()
        w = win.winfo_reqwidth()
        h = win.winfo_reqheight()
        x = self.winfo_x() + (self.winfo_width()  - w) // 2
        y = self.winfo_y() + (self.winfo_height() - h) // 2
        win.geometry(f"{w}x{h}+{x}+{y}")

    def _set_info_btn_enabled(self, enabled):
        """Activa ou desactiva visualmente o botão Info."""
        w = getattr(self, "_info_btn_w", None)
        if not w or not w.winfo_exists(): return
        col = C["blue"] if enabled else C["fg3"]
        _transp = self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY
        if enabled:
            bg = C["bg2"] if _transp else _tint(C["blue"])
        else:
            bg = C["bg2"]
        cur = "hand2" if enabled else ""
        w.config(bg=bg, cursor=cur)
        for c in w.winfo_children():
            c.config(bg=bg, fg=col, cursor=cur)

    def _reg(self, widget, full_text, icon_size=16, orig_size=10):
        """Regista Button no Modo Botão. Tooltip activo apenas quando Modo Botão está ligado."""
        _parts = full_text.strip().split()
        icon = (_parts[0] if _parts and any(ord(c) > 127 for c in _parts[0])
                else _parts[-1] if _parts and any(ord(c) > 127 for c in _parts[-1])
                else (_parts[0] if _parts else full_text))
        try: orig_padx = int(widget.cget("padx"))
        except: orig_padx = 8
        self._icon_widgets.append((widget, full_text, icon, orig_padx, True, ("Segoe UI", orig_size), icon_size))
        add_tip(widget, full_text)
        if self._s.get("icons_only", "false") == "true":
            widget.config(text=icon, font=("Segoe UI", icon_size))

    def _reg_lbl(self, widget, full_text):
        """Regista Label no Modo Botão. Tooltip activo apenas quando Modo Botão está ligado."""
        _parts = full_text.strip().split()
        icon = (_parts[0] if _parts and any(ord(c) > 127 for c in _parts[0])
                else _parts[-1] if _parts and any(ord(c) > 127 for c in _parts[-1])
                else (_parts[0] if _parts else full_text))
        self._icon_widgets.append((widget, full_text, icon, 0, False, ("Segoe UI", 10)))
        add_tip(widget, full_text)
        if self._s.get("icons_only", "false") == "true":
            widget.config(text=icon, font=("Segoe UI", 16))

    def _reg_fixed(self, widget, full_text):
        """Regista botão do grupo botoesEspecificos.
        Tooltip adicionado normalmente, mas NÃO entra em _icon_widgets
        — nunca afectado por _apply_icon_mode() nem por futuras settings do Modo Botão.
        """
        add_tip(widget, full_text)

    def _reg_radio(self, frame, full_text):
        """Regista o label interno de um mkradio_c."""
        for child in frame.winfo_children():
            if isinstance(child, tk.Label):
                self._reg_lbl(child, full_text); return

    def _reg_cb(self, widget, full_text):
        """Regista Checkbutton no Modo Botão. Tooltip activo apenas quando Modo Botão está ligado."""
        _parts = full_text.strip().split()
        icon = (_parts[0] if _parts and any(ord(c) > 127 for c in _parts[0])
                else _parts[-1] if _parts and any(ord(c) > 127 for c in _parts[-1])
                else (_parts[0] if _parts else full_text))
        self._icon_widgets.append((widget, full_text, icon, 0, False, ("Segoe UI", 10)))
        add_tip(widget, full_text)
        if self._s.get("icons_only", "false") == "true":
            widget.config(text=icon, font=("Segoe UI", 16))


    def _get_sb_active(self):
        """Retorna o índice da aba activa."""
        try: return self.nb.index(self.nb.select())
        except: return 0

    def _update_sb_active(self, *_):
        """Actualiza o destaque do botão activo na sidebar e o header em Style 2."""
        active  = self._get_sb_active()
        colors  = getattr(self, "_sb_colors", [C["accent"]]*4)
        _transp = self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY
        for i, (fr, lbl) in enumerate(self._sb_btns):
            c = colors[i] if i < len(colors) else C["accent"]
            if i == active:
                # Seleccionado — fundo sempre visível (indica aba activa)
                fr.config(bg=_tint(c)); lbl.config(bg=_tint(c), fg=c)
            else:
                # Não seleccionado — transparente ou tint conforme modo
                if _transp: fr.config(bg=C["bg2"]); lbl.config(bg=C["bg2"], fg=c)
                else:       fr.config(bg=_tint(c)); lbl.config(bg=_tint(c), fg=c)
        # Actualizar header com nome da aba activa
        if _ICONS_ONLY and hasattr(self, "_hdr_var"):
            _tab_names = ["tabs.import", "tabs.compare", "tabs.editor", "tabs.merge"]
            _name = T(_tab_names[active]).strip() if active < len(_tab_names) else ""
            self._hdr_var.set(f"LocresTools {VERSION}  —  {_name}")

    def _update_tab_layout(self, icons_only):
        """Alterna entre tabs no topo (normal) e sidebar à esquerda (Modo Botão)."""
        if icons_only:
            # Header → nome da aba
            if hasattr(self, "_hdr_var"): self._update_sb_active()
            self.nb.configure(style="NoTabs.TNotebook")
            self._side_bar.pack(side="left", fill="y")
            if not hasattr(self, "_nb_sep") or not self._nb_sep.winfo_exists():
                self._nb_sep = tk.Frame(self._nb_container, bg=C["bg4"], width=1)
            self._nb_sep.pack(side="left", fill="y")
            self.nb.pack_forget()
            self.nb.pack(side="left", fill="both", expand=True)
            self._update_sb_active()
        else:
            self.nb.configure(style="TNotebook")
            # Header → restaurar valor padrão
            if hasattr(self, "_hdr_var"): self._hdr_var.set(f"LocresTools {VERSION}")
            self._side_bar.pack_forget()
            if hasattr(self, "_nb_sep") and self._nb_sep.winfo_exists():
                self._nb_sep.pack_forget()
            self.nb.pack_forget()
            self.nb.pack(fill="both", expand=True)

    def _ed_setup_toolbar_extras(self, icons_only):
        """Cria/recria os extras da toolbar do Editor (search + filtros)
        conforme o modo: Modo Botão → tbr (toolbar 1) | Normal → sb (toolbar 2)."""
        # Destruir extras anteriores se existirem
        if hasattr(self, "_ed_extras_widgets"):
            for w in self._ed_extras_widgets:
                try: w.destroy()
                except: pass
        self._ed_extras_widgets = []

        tbr = getattr(self, "_ed_tbr", None)
        sb  = getattr(self, "_ed_sb",  None)
        if not tbr or not sb: return

        # Botão fixo "Reordenar" + divider à esquerda:
        # em Style 2 ficam ocultos para evitar duplicação com o botão extra da direita.
        _fix_btn = getattr(self, "_ed_reorder_fixed_btn", None)
        _fix_div = getattr(self, "_ed_reorder_fixed_div", None)
        if icons_only:
            for _w in (_fix_div, _fix_btn):
                if _w and _w.winfo_exists() and _w.winfo_manager():
                    _w.pack_forget()
        else:
            if _fix_div and _fix_div.winfo_exists() and not _fix_div.winfo_manager():
                _fix_div.pack(side="left", fill="y", padx=8, pady=2)
            if _fix_btn and _fix_btn.winfo_exists() and not _fix_btn.winfo_manager():
                _fix_btn.pack(side="left", padx=3)

        if icons_only:
            # Modo Botão: divider + search + replace + divider + radios na tbr
            d = tk.Frame(tbr, bg=C["bg4"], width=1)
            d.pack(side="left", fill="y", padx=8, pady=2)
            _b = mkbtn_c(tbr, T("editor.search_btn"), self._ed_open_search, C["accent"], px=10)
            _b.pack(side="left", padx=(0, 3)); self._reg(_b, T("editor.search_btn")); self._reg_transp_btn(_b, C["accent"])
            _b_rep = mkbtn_c(tbr, T("editor.replace_btn"), self._ed_open_replace, C["orange"], px=10)
            _b_rep.pack(side="left", padx=(0, 3)); self._reg(_b_rep, T("editor.replace_btn")); self._reg_transp_btn(_b_rep, C["orange"])
            self._ed_search_btn = _b
            self._ed_replace_btn = _b_rep
            _d_rep = tk.Frame(tbr, bg=C["bg4"], width=1)
            _d_rep.pack(side="left", fill="y", padx=4, pady=2)
            # Reordenar + divider — lado direito (packed antes dos radios para ficarem mais à direita)
            _br = mkbtn_c(tbr, T("editor.reorder_ref_btn"), self._ed_reorder_by_ref_btn, C["yellow"], px=10)
            _br.pack(side="right", padx=(3, 8)); self._reg(_br, T("editor.reorder_ref_btn")); self._reg_transp_btn(_br, C["yellow"])
            _br.config(state="disabled")  # desactivado até haver CSV de referência
            self._ed_btn_reorder = _br  # referência para _ed_update_btn_states
            _dr = tk.Frame(tbr, bg=C["bg4"], width=1)
            _dr.pack(side="right", fill="y", padx=0, pady=2)
            _radios = []
            for txt, val, col in [
                (T("editor.filter_all"),      "all",      C["blue"]),
                (T("editor.filter_modified"), "modified", C["yellow"]),
                (T("editor.filter_empty"),    "empty",    C["red"]),
            ]:
                _r = mkradio_c(tbr, txt, self._ed_fmode, val, col,
                               cmd=self._ed_filter, parent_bg=C["bg2"], px=7)
                _r.pack(side="right", padx=2, pady=3); self._reg_radio(_r, txt)
                self._reg_transp_radio(_r, col, self._ed_fmode, val)
                _radios.append(_r)
            self._ed_extras_widgets = [d, _b, _b_rep, _d_rep, _br, _dr] + _radios
        else:
            # Modo Normal: search + radios na sb (toolbar 2)
            _b = mkbtn_c(sb, T("editor.search_btn"), self._ed_open_search, C["accent"], px=10)
            _b.pack(side="left", padx=(8, 4), pady=4); self._reg(_b, T("editor.search_btn")); self._reg_transp_btn(_b, C["accent"])
            _b_rep = mkbtn_c(sb, T("editor.replace_btn"), self._ed_open_replace, C["orange"], px=10)
            _b_rep.pack(side="left", padx=(0, 4), pady=4); self._reg(_b_rep, T("editor.replace_btn")); self._reg_transp_btn(_b_rep, C["orange"])
            self._ed_search_btn = _b
            self._ed_replace_btn = _b_rep
            _d = tk.Frame(sb, bg=C["bg4"], width=1)
            _d.pack(side="left", fill="y", padx=4, pady=4)
            _radios = []
            for txt, val, col in [
                (T("editor.filter_all"),      "all",      C["blue"]),
                (T("editor.filter_modified"), "modified", C["yellow"]),
                (T("editor.filter_empty"),    "empty",    C["red"]),
            ]:
                _r = mkradio_c(sb, txt, self._ed_fmode, val, col,
                               cmd=self._ed_filter, parent_bg=C["bg2"], px=7)
                _r.pack(side="left", padx=2, pady=3); self._reg_radio(_r, txt)
                self._reg_transp_radio(_r, col, self._ed_fmode, val)
                _radios.append(_r)
            self._ed_extras_widgets = [_b, _b_rep, _d] + _radios

        self._ed_set_find_replace_enabled(bool(getattr(self, "_ed_rows", [])))

    def _ed_update_btn_states(self):
        """Actualiza estado inteligente de todos os botões do Editor."""
        has_rows   = bool(self._ed_rows)
        has_ref    = bool(getattr(self, "_ref_path_var", tk.StringVar()).get().strip())
        has_mod    = bool(getattr(self, "_ed_modified", {}))
        sel        = self.etree.selection() if hasattr(self, "etree") and self.etree.winfo_exists() else ()
        has_sel    = len(sel) >= 1
        sel_mod    = bool(sel) and sel[0] in getattr(self, "_ed_modified", {})
        for btn, active in [
            (getattr(self, "_ed_btn_save_as",  None), has_rows),
            (getattr(self, "_ed_btn_undo_all", None), has_mod),
            (getattr(self, "_ed_btn_undo",     None), sel_mod),
            (getattr(self, "_ed_btn_exp_mod",  None), has_mod),
            (getattr(self, "_ed_btn_exp_sel",  None), has_sel),
            (getattr(self, "_ed_btn_reorder",  None), has_ref),
        ]:
            if btn and btn.winfo_exists():
                btn.config(state="normal" if active else "disabled")

    def _ed_set_find_replace_enabled(self, enabled):
        """Activa/desactiva os botões Procurar/Substituir do editor."""
        _state = "normal" if enabled else "disabled"
        for _b in (getattr(self, "_ed_search_btn", None), getattr(self, "_ed_replace_btn", None)):
            if not _b or not _b.winfo_exists(): continue
            try:
                _b.config(state=_state, disabledforeground=C["fg3"])
            except Exception:
                pass

    def _reg_transp_radio(self, fr, color, variable, value):
        """Regista Frame de mkradio_c no Modo Botão Transparente.
        - Normal: bg=C["bg2"], fg=C["fg3"]
        - Hover: bg=C["bg2"], fg=_lighten(color)
        - Seleccionado: bg=C["bg2"], fg=color (sem fundo, texto colorido)
        """
        lbl = next((w for w in fr.winfo_children() if isinstance(w, tk.Label)), None)
        orig_bg = _tint(color)
        self._transparent_widgets.append(([fr] + ([lbl] if lbl else []), orig_bg))
        def _is_transp():
            return self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY
        def _t_enter(_):
            if _is_transp():
                fr.config(bg=C["bg2"])
                if lbl: lbl.config(bg=C["bg2"], fg=_lighten(color))
        def _t_leave(_):
            if _is_transp():
                sel = variable.get() == value
                fr.config(bg=C["bg2"])
                if lbl: lbl.config(bg=C["bg2"], fg=color if sel else C["fg3"])
        def _t_upd(*_):
            if _is_transp():
                sel = variable.get() == value
                fr.config(bg=C["bg2"])
                if lbl: lbl.config(bg=C["bg2"], fg=color if sel else C["fg3"])
        variable.trace_add("write", _t_upd)
        for w in ([fr] + ([lbl] if lbl else [])):
            w.bind("<Enter>", _t_enter, add=True)
            w.bind("<Leave>", _t_leave, add=True)
        # Aplicar estado inicial
        _t_upd()

    def _reg_transp_btn(self, widget, color):
        """Regista tk.Button no Modo Botão Transparente.
        Substitui os bindings de hover para verificar o estado do modo.
        """
        orig_bg = _tint(color)
        self._transparent_widgets.append(([widget], orig_bg))
        if self._s.get("no_btn_bg","false") == "true" and _ICONS_ONLY:
            widget.config(bg=C["bg2"])
        def _t_enter(_):
            if widget.cget("state") == "disabled": return
            if self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY:
                widget.config(bg=C["bg2"], fg=_lighten(color))
            else:
                widget.config(bg=color, fg=C["bg"])
        def _t_leave(_):
            if widget.cget("state") == "disabled": return
            if self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY:
                widget.config(bg=C["bg2"], fg=color)
            else:
                widget.config(bg=_tint(color), fg=color)
        # add=True — não remove bindings do add_tip; handler transparente é chamado por último
        widget.bind("<Enter>", _t_enter, add=True)
        widget.bind("<Leave>", _t_leave, add=True)

    def _reg_transp(self, widgets, orig_bg):
        """Regista lista de widgets no Modo Botão Transparente.
        widgets  : lista de tk widgets (Frame+Label de um botão)
        orig_bg  : cor de fundo original (antes de transparência)
        """
        self._transparent_widgets.append((widgets, orig_bg))
        if self._s.get("no_btn_bg", "false") == "true":
            for w in widgets:
                try: w.config(bg=C["bg2"])
                except: pass

    def _apply_transparent_mode(self, enabled):
        """Liga/desliga Modo Botão Transparente — só tem efeito em Style 2.
        Em Style 1, reverte sempre para orig_bg independentemente do valor.
        """
        icons_only = _ICONS_ONLY
        self._s["no_btn_bg"] = "true" if enabled else "false"
        _effective = enabled and icons_only
        for widgets, orig_bg in self._transparent_widgets:
            for w in widgets:
                try: w.config(bg=C["bg2"] if _effective else orig_bg)
                except: pass
        # Actualizar sidebar — respeita estado activo
        if hasattr(self, "_sb_btns"): self._update_sb_active()
        # Grupos de botões — layout diferente por estilo
        for _inn, _b1, _b2 in [
            (getattr(self,"_itool_inn",None), getattr(self,"_itool_b1",None), getattr(self,"_itool_b2",None)),
            (getattr(self,"_ctool_inn",None), getattr(self,"_ctool_b1",None), getattr(self,"_ctool_b2",None)),
            (getattr(self,"_mtool_inn",None), getattr(self,"_mtool_b1",None), getattr(self,"_mtool_b2",None)),
        ]:
            if not (_inn and _b1 and _b2): continue
            if not (_inn.winfo_exists() and _b1.winfo_exists() and _b2.winfo_exists()): continue
            # Regra única: Style 2 usa o mesmo sizing/layout de botões do Style 1.
            _inn.pack_configure(pady=6)
            _b1.pack_configure(fill="both", expand=True, pady=(0, 1))
            _b2.pack_configure(fill="both", expand=True, pady=(1, 0))
        # Forçar actualização do _ref_pos_cb se existir
        if hasattr(self, "_ref_pos_cb") and self._ref_pos_cb.winfo_exists():
            _transp = enabled and icons_only
            self._ref_pos_cb.config(
                bg=C["bg2"], selectcolor=C["bg2"] if _transp else C["accent"],
                activebackground=C["bg2"] if _transp else C["accent"])

    def _apply_icon_mode(self, icons_only):
        """Aplica modo só ícones a todos os widgets registados."""
        global _ICONS_ONLY
        _ICONS_ONLY = icons_only
        self._s["icons_only"] = "true" if icons_only else "false"
        save_settings(self._s)
        self._update_tab_layout(icons_only)
        if hasattr(self, "_ed_tbr"): self._ed_setup_toolbar_extras(icons_only)
        # Subopções do Style 2 — aplicar se Style 2 activo, reverter se não
        self._apply_transparent_mode(self._s.get("no_btn_bg", "false") == "true")

        # Checkbutton "Inserir nas posições" — posição diferente por estilo
        if hasattr(self, "_ref_pos_cb") and self._ref_pos_cb.winfo_exists():
            _px = (0, 90) if icons_only else (0, 190)
            self._ref_pos_cb.grid_configure(padx=_px)
        # Botões ✕ — fill=y só em Modo Botão
        # Botões ✕ — sticky="ns" já garante mesma altura no grid; nada a fazer aqui
        for entry in self._icon_widgets:
            widget, full_text, icon = entry[0], entry[1], entry[2]
            orig_font  = entry[5] if len(entry) > 5 else ("Segoe UI", 10)
            icon_size  = entry[6] if len(entry) > 6 else 16
            try:
                if widget.winfo_exists():
                    if _ICONS_ONLY:
                        widget.config(text=icon, font=("Segoe UI", icon_size))
                    else:
                        widget.config(text=full_text, font=orig_font)
            except Exception:
                pass

    def _open_settings(self, reopen_geo=None):
        if self._settings_win and self._settings_win.winfo_exists():
            self._settings_win.lift(); return
        self._set_info_btn_enabled(False)   # desactiva Info enquanto Definições está aberto
        win = tk.Toplevel(self)
        self._settings_win = win
        win.protocol("WM_DELETE_WINDOW", lambda: (
            setattr(self, "_settings_win", None),
            self._set_info_btn_enabled(True),   # reactiva Info ao fechar
            win.destroy()))
        win.title(T("settings.window_title"))
        win.configure(bg=C["bg"])
        win.resizable(False, False)
        win.overrideredirect(True)           # retirar barra
        win.transient(self)                  # filho da principal — fecha com ela
        win.attributes("-topmost", True)     # sempre à frente, mas principal interactiva
        _ico = os.path.join(ASSETS, "Data", "LocresToolsIcon.ico")
        _ico2 = getattr(self, "_app_icon", "") or _ico
        if _ico2 and os.path.isfile(_ico2):
            try: win.iconbitmap(_ico2)
            except: pass
        self.update_idletasks()
        if reopen_geo:
            _geo = reopen_geo.replace("+", "x").split("x")
            _sx = int(_geo[2]) if len(_geo) > 2 else 200
            _sy = int(_geo[3]) if len(_geo) > 3 else 200
            win.geometry(reopen_geo)
        else:
            _sx = self.winfo_x() + self.winfo_width()  // 2 - 240
            _sy = self.winfo_y() + self.winfo_height() // 2 - 120
            win.geometry(f"420x1+{_sx}+{_sy}")  # altura mínima para reqheight correcto

        # Header
        tk.Frame(win, bg=C["accent"], height=3).pack(fill="x")
        _hdr_fr = tk.Frame(win, bg=C["bg"])
        _hdr_fr.pack(fill="x")
        # Ícone igual ao botão de Definições da janela principal
        _settings_icon = T("app.settings_btn").split()[0]  # extrai só o ícone 🛠
        _lbl_icon = tk.Label(_hdr_fr, text=_settings_icon,
                 font=("Segoe UI", 16), bg=C["bg"], fg=C["accent"],
                 padx=12, pady=8)
        _lbl_icon.pack(side="left")
        _lbl_title = tk.Label(_hdr_fr, text=T("settings.window_title"),
                 font=("Segoe UI", 11, "bold"), bg=C["bg"], fg=C["accent"],
                 anchor="w", pady=10)
        _lbl_title.pack(side="left")
        tk.Frame(win, bg=C["bg3"], height=1).pack(fill="x")

        # Permitir arrastar a janela ao clicar no cabeçalho (retirar barra)
        def _start_drag(e):
            win._drag_x = e.x_root - win.winfo_x()
            win._drag_y = e.y_root - win.winfo_y()
        def _do_drag(e):
            win.geometry(f"+{e.x_root - win._drag_x}+{e.y_root - win._drag_y}")
        for _w in (_hdr_fr, _lbl_icon, _lbl_title):
            _w.bind("<Button-1>", _start_drag)
            _w.bind("<B1-Motion>", _do_drag)

        # Bottom buttons — packed FIRST to reserve space
        bf = tk.Frame(win, bg=C["bg2"], pady=8)
        bf.pack(side="bottom", fill="x")
        tk.Frame(win, bg=C["bg3"], height=1).pack(side="bottom", fill="x")

        # Conteúdo com painéis
        inner = tk.Frame(win, bg=C["bg"], padx=14, pady=8)
        inner.pack(fill="x")  # sem expand — tamanho natural do conteúdo

        def section(title, color=None):
            col = color or C["accent"]
            fr = tk.Frame(inner, bg=C["bg2"]); fr.pack(fill="x", pady=(0, 8))
            tk.Frame(fr, bg=col, height=2).pack(fill="x")
            tk.Label(fr, text=title, font=("Segoe UI", 9, "bold"),
                     bg=C["bg2"], fg=col, padx=10, pady=3).pack(anchor="w")
            body = tk.Frame(fr, bg=C["bg2"], padx=12, pady=6)
            body.pack(fill="x"); body.columnconfigure(1, weight=1)
            return body

        # ── Aparência
        # Refresh themes from folder every time settings opens
        global THEMES; THEMES = load_themes()
        lang_var  = tk.StringVar(); theme_var = tk.StringVar()
        cur_lang  = next((n for n, cv in LANGS.items()
                          if cv == self._s.get("lang", "pt")), list(LANGS)[0])
        cur_theme = next((n for n, cv in THEMES.items()
                          if cv == self._s.get("theme", "Gruvbox Dark")), list(THEMES)[0])
        lang_var.set(cur_lang); theme_var.set(cur_theme)
        s1 = section(T("settings.section_appearance"))
        for r, lbl, var, choices in [
            (0, T("settings.lang_label"),  lang_var,  list(LANGS.keys())),
            (1, T("settings.theme_label"), theme_var, list(THEMES.keys())),
        ]:
            tk.Label(s1, text=lbl, font=("Segoe UI", 9, "bold"),
                     bg=C["bg2"], fg=C["fg2"]).grid(row=r, column=0, sticky="w", pady=2)
            ttk.Combobox(s1, textvariable=var, values=choices,
                         state="readonly", width=24, font=("Segoe UI", 9)).grid(
                             row=r, column=1, sticky="w", padx=(10, 0), pady=2)

        # Style 1 / Style 2 — IntVar para radiobuttons (0=Style1, 1=Style2)
        _style_int     = tk.IntVar(value=1 if self._s.get("icons_only","false")=="true" else 0)
        icons_only_var = tk.BooleanVar(value=self._s.get("icons_only","false")=="true")
        no_btn_bg_var  = tk.BooleanVar(value=self._s.get("no_btn_bg","false")=="true")
        def _sync_style(*_): icons_only_var.set(_style_int.get() == 1)
        _style_int.trace_add("write", _sync_style)
        tk.Label(s1, text=T("settings.icons_only_label"), font=("Segoe UI", 9, "bold"),
                 bg=C["bg2"], fg=C["fg2"]).grid(row=2, column=0, sticky="w", pady=2)
        _s_fr = tk.Frame(s1, bg=C["bg2"]); _s_fr.grid(row=2, column=1, sticky="w", padx=(10,0))
        tk.Radiobutton(_s_fr, text=T("settings.style1_cb"),
                       variable=_style_int, value=0,
                       font=("Segoe UI", 9), bg=C["bg2"], fg=C["fg2"],
                       selectcolor=C["bg3"], activebackground=C["bg2"],
                       cursor="hand2").pack(anchor="w", pady=(0,2))
        tk.Radiobutton(_s_fr, text=T("settings.icons_only_cb"),
                       variable=_style_int, value=1,
                       font=("Segoe UI", 9), bg=C["bg2"], fg=C["fg2"],
                       selectcolor=C["bg3"], activebackground=C["bg2"],
                       cursor="hand2").pack(anchor="w")
        _no_bg_cb = tk.Checkbutton(s1, text=T("settings.no_btn_bg_cb"),
                       variable=no_btn_bg_var,
                       font=("Segoe UI", 9), bg=C["bg2"], fg=C["fg2"],
                       selectcolor=C["bg3"], activebackground=C["bg2"],
                       cursor="hand2", state="normal" if _style_int.get()==1 else "disabled")
        _no_bg_cb.grid(row=3, column=1, sticky="w", padx=(20, 0))
        def _upd_no_bg_state(*_):
            _no_bg_cb.config(state="normal" if _style_int.get()==1 else "disabled")
        _style_int.trace_add("write", _upd_no_bg_state)

        # ── Funcionalidades
        discord_var = tk.BooleanVar(value=self._s.get("discord_rpc", "true") == "true")
        s2 = section(T("settings.section_features"), C["blue"])
        tk.Checkbutton(s2, text=T("settings.discord_rpc"),
                       variable=discord_var,
                       font=("Segoe UI", 9), bg=C["bg2"], fg=C["fg2"],
                       selectcolor=C["bg3"], activebackground=C["bg2"],
                       cursor="hand2").grid(row=0, column=0, columnspan=2, sticky="w")

        # ── Actualizações
        s3 = section(T("settings.section_updates"), C["green"])
        # Versão instalada
        tk.Label(s3, text=T("settings.update_installed"), font=("Segoe UI", 9),
                 bg=C["bg2"], fg=C["fg3"]).grid(row=0, column=0, sticky="w")
        tk.Label(s3, text=VERSION, font=("Segoe UI", 9, "bold"),
                 bg=C["bg2"], fg=C["green"]).grid(row=0, column=1, sticky="w", padx=(8,0))
        # Versão disponível
        tk.Label(s3, text=T("settings.update_available_lbl"), font=("Segoe UI", 9),
                 bg=C["bg2"], fg=C["fg3"]).grid(row=1, column=0, sticky="w")
        avail_lbl = tk.Label(s3, text="—", font=("Segoe UI", 9, "bold"),
                             bg=C["bg2"], fg=C["fg3"])
        avail_lbl.grid(row=1, column=1, sticky="w", padx=(8, 0))
        # Status da verificação
        upd_lbl = tk.Label(s3, text="", font=("Segoe UI", 9),
                           bg=C["bg2"], fg=C["fg3"])
        upd_lbl.grid(row=2, column=0, columnspan=2, sticky="w", pady=(4,0))

        import tkinter.ttk as _ttk2
        pb_var = tk.DoubleVar(value=0)
        pb     = _ttk2.Progressbar(s3, variable=pb_var, maximum=100,
                                   style="Themed.Horizontal.TProgressbar")
        pb.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(6, 2))

        def _download_and_update(asset_url):
            import threading, urllib.request as _ur, tempfile, zipfile, subprocess as _sp
            upd_lbl.config(text=T("settings.update_downloading"), fg=C["cyan"])
            check_btn.config(state="disabled")
            pb.grid()
            win.update()

            def _dl():
                try:
                    tmp = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
                    tmp_path = tmp.name; tmp.close()
                    req = _ur.Request(asset_url, headers={"User-Agent":"LocresTools"})
                    with _ur.urlopen(req) as r:
                        total = int(r.headers.get("Content-Length", 1) or 1)
                        done  = 0
                        with open(tmp_path, "wb") as f:
                            while True:
                                chunk = r.read(8192)
                                if not chunk: break
                                f.write(chunk); done += len(chunk)
                                win.after(0, lambda p=done/total*100: pb_var.set(p))

                    # Extract
                    extract_dir = tempfile.mkdtemp(prefix="locresupd_")
                    with zipfile.ZipFile(tmp_path, "r") as zf:
                        zf.extractall(extract_dir)
                    os.unlink(tmp_path)

                    # Handle possible top-level subfolder in ZIP
                    entries = os.listdir(extract_dir)
                    content_dir = extract_dir
                    if len(entries) == 1 and os.path.isdir(
                            os.path.join(extract_dir, entries[0])):
                        content_dir = os.path.join(extract_dir, entries[0])

                    # Target dir — BASE é sempre a raiz do app (Lang/, Themes/, etc.)
                    target_dir = BASE  # contém Lang/, Themes/, Settings.ini
                    if getattr(sys, "frozen", False):
                        try:
                            import ctypes as _ct
                            _buf = _ct.create_unicode_buffer(32768)
                            _ct.windll.kernel32.GetModuleFileNameW(None, _buf, 32768)
                            exe = _buf.value
                        except Exception:
                            exe = os.path.abspath(sys.argv[0])
                    else:
                        py_exe = sys.executable
                        script = os.path.abspath(__file__)
                        exe    = py_exe

                    # Batch script: wait → copy → restart → cleanup
                    err_log = os.path.join(tempfile.gettempdir(), "locrestools_upd_error.txt")
                    lines = [
                        "@echo off",
                        "setlocal",
                        "timeout /t 4 /nobreak > nul",
                        'xcopy /E /I /Y "' + content_dir + '\\*" "' + target_dir + '\\"',
                        "if %errorlevel% neq 0 (",
                        '  echo [ERROR] xcopy failed >> "' + err_log + '"',
                        ")",
                        'rd /s /q "' + extract_dir + '" > nul 2>&1',
                        'del "%~f0"',
                    ]
                    bat = "\r\n".join(lines) + "\r\n"
                    bat_path = os.path.join(tempfile.gettempdir(), "locrestools_upd.bat")
                    with open(bat_path, "w") as bf2:
                        bf2.write(bat)

                    def _restart():
                        import subprocess as _sp2
                        _sp2.Popen(["cmd", "/c", bat_path],
                                   creationflags=_sp2.CREATE_NO_WINDOW)
                        messagebox.showinfo(
                            T("settings.update_ready_title"),
                            T("settings.update_restart_msg"))
                        sys.exit(0)
                    win.after(0, _restart)
                except Exception as ex:
                    win.after(0, lambda: upd_lbl.config(
                        text=T("settings.update_error"), fg=C["red"]))

            threading.Thread(target=_dl, daemon=True).start()

        def _check_update():
            import urllib.request as _ur2, json as _js
            upd_lbl.config(text=T("settings.update_checking"), fg=C["fg3"])
            avail_lbl.config(text="...", fg=C["fg3"])
            win.update_idletasks()
            try:
                GITHUB_REPO = "DarkEsteves/LocresTools"
                url = f"https://api.github.com/repos/{GITHUB_REPO}/releases"
                req = _ur2.Request(url, headers={"User-Agent": "LocresTools"})
                with _ur2.urlopen(req, timeout=8) as r:
                    releases = _js.loads(r.read())

                def _pv(v):
                    try: return tuple(int(x) for x in v.strip().split("."))
                    except: return (0,)

                _cur  = _pv(VERSION.lstrip("v"))
                _valid, _all = [], []

                for _rel in releases:
                    if _rel.get("draft") or _rel.get("prerelease"): continue
                    _tag = _rel.get("tag_name", "")
                    _m = (re.search(r"LocresTools[-.]v(\d+\.\d+(?:\.\d+)?)", _tag)
                          or re.search(r"(?:^|[^\d])(\d+\.\d+(?:\.\d+)?)(?:[^\d]|$)", _tag)
                          or re.match(r"(\d+\.\d+(?:\.\d+)?)$", _tag))
                    if not _m: continue
                    _vs, _vt = _m.group(1), _pv(_m.group(1))
                    _all.append((_vt, _vs, _rel))
                    if _vt > _cur: _valid.append((_vt, _vs, _rel))

                if _all:
                    _all.sort(reverse=True)
                    _tv, _ts, _ = _all[0]
                    avail_lbl.config(text=f"v{_ts}",
                                     fg=C["yellow"] if _tv > _cur else C["green"])
                    avail_lbl.update()
                else:
                    avail_lbl.config(text="—", fg=C["fg3"])

                if not _valid:
                    upd_lbl.config(text=T("settings.update_latest"), fg=C["green"])
                else:
                    _valid.sort(reverse=True)
                    _lver, _ldata = _valid[0][1], _valid[0][2]
                    _asset = next(
                        (a["browser_download_url"] for a in _ldata.get("assets", [])
                         if a["name"].endswith(".zip") and
                            re.match(r"LocresTools[-.]v", a["name"])), None)
                    upd_lbl.config(text=T("settings.update_available", ver=_lver), fg=C["yellow"])
                    _cmd = (lambda u=_asset: _download_and_update(u)) if _asset else (
                        lambda: __import__("webbrowser").open(
                            f"https://github.com/{GITHUB_REPO}/releases/latest"))
                    check_btn.config(
                        text=T("settings.update_download"), command=_cmd,
                        bg=_tint(C["yellow"]), fg=C["yellow"],
                        activebackground=C["yellow"], activeforeground=C["bg"])
                    check_btn.bind("<Enter>", lambda _: check_btn.config(bg=C["yellow"], fg=C["bg"]))
                    check_btn.bind("<Leave>", lambda _: check_btn.config(bg=_tint(C["yellow"]), fg=C["yellow"]))
            except Exception as _err:
                avail_lbl.config(text=str(_err)[:35], fg=C["red"])
                upd_lbl.config(text=T("settings.update_error"), fg=C["red"])

        # Botão de verificação (armazenado para poder ser morfado em download)
        check_btn = mkbtn(s3, T("settings.update_btn"), _check_update,
                          bg=C["bg3"], fg=C["green"], px=10)
        check_btn.grid(row=4, column=0, columnspan=2, ipady=3, pady=(6,0))

        # ── Detecção de alterações não guardadas ───────────────────────────
        _init_lang       = lang_var.get()
        _init_theme      = theme_var.get()
        _init_discord    = discord_var.get()
        _init_style      = _style_int.get()
        _init_no_btn_bg  = no_btn_bg_var.get()

        def _check_dirty(*_):
            changed = (lang_var.get()      != _init_lang or
                       theme_var.get()     != _init_theme or
                       discord_var.get()   != _init_discord or
                       _style_int.get()    != _init_style or
                       no_btn_bg_var.get() != _init_no_btn_bg)
            save_btn_w.config(state="normal" if changed else "disabled")

        lang_var.trace_add("write",     _check_dirty)
        theme_var.trace_add("write",    _check_dirty)
        discord_var.trace_add("write",  _check_dirty)
        _style_int.trace_add("write",   _check_dirty)
        no_btn_bg_var.trace_add("write", _check_dirty)

        def _save():
            self._s["lang"]        = LANGS.get(lang_var.get(),   "pt")
            self._s["theme"]       = THEMES.get(theme_var.get(), "Gruvbox Dark")
            self._s["discord_rpc"] = "true" if discord_var.get() else "false"
            self._s["icons_only"]  = "true" if _style_int.get() == 1 else "false"
            self._s["no_btn_bg"]   = "true" if no_btn_bg_var.get() else "false"
            # _apply_icon_mode já aplica também o transparente com base em self._s["no_btn_bg"].
            self._apply_icon_mode(_style_int.get() == 1)
            save_settings(self._s)
            load_lang(self._s["lang"])
            load_theme(self._s["theme"])
            if discord_var.get(): self._rpc.enable()
            else: self._rpc.disable()
            geo = win.geometry()
            win.destroy(); self._rebuild(); self._open_settings(geo)
            # aviso removido — o botão inativo já serve de feedback

        def _mk_settings_footer_btn(parent, text, cmd, bg_key, hover_key, click_key, px):
            _fg = C["settings_btn_fg"]
            _bg = C[bg_key]
            _bh = C[hover_key]
            _bc = C[click_key]
            _b = tk.Button(parent, text=text, command=cmd,
                           font=("Segoe UI", 9), bg=_bg, fg=_fg,
                           disabledforeground=_fg,
                           relief="flat", padx=px, cursor="hand2", bd=0,
                           activebackground=_bc, activeforeground=_fg)
            _b.bind("<Enter>", lambda _e: _b.config(bg=_bh) if _b.cget("state") != "disabled" else None)
            _b.bind("<Leave>", lambda _e: _b.config(bg=_bg) if _b.cget("state") != "disabled" else None)
            return _b

        save_btn_w = _mk_settings_footer_btn(
            bf, T("settings.save_btn"), _save,
            "settings_apply_bg", "settings_apply_hover_bg", "settings_apply_click_bg", px=14)
        save_btn_w.pack(side="left", padx=(14, 8), ipady=3)
        save_btn_w.config(state="disabled")   # activa só quando houver mudanças
        _mk_settings_footer_btn(
            bf, T("settings.exit_btn"), win.destroy,
            "settings_exit_bg", "settings_exit_hover_bg", "settings_exit_click_bg", px=12
        ).pack(side="right", padx=(8, 14), ipady=3)
        # Ajusta altura automaticamente ao conteúdo — depois bloqueia
        win.update()
        def _fit():
            win.update_idletasks()
            req_h = win.winfo_reqheight()
            req_w = 420
            win.geometry(f"{req_w}x{req_h}+{_sx}+{_sy}")
            win.resizable(False, False)
            win.minsize(req_w, req_h)
            win.maxsize(req_w, req_h)
        win.after(10, _fit)
        # Garantir que fica em primeiro plano (overrideredirect pode perder
        # o topmost/foco após sucessivas aberturas/fechos)
        def _ensure_front():
            win.attributes("-topmost", True)
            win.lift()
            win.focus_force()
        win.after(20, _ensure_front)
    # ════════════════════════════════════════════════════════════════════
    # TAB 4 — MERGE LOCRES
    # ════════════════════════════════════════════════════════════════════
    def _build_merge(self, p):
        p.configure(style="TFrame")
        self.vm_a   = tk.StringVar()
        self.vm_b   = tk.StringVar()
        self._mg_data = []   # [(key, src, tgt, is_new), ...]

        wrap = tk.Frame(p, bg=C["bg"])
        wrap.pack(fill="both", expand=True, padx=0, pady=(6, 8))
        wrap.columnconfigure(0, weight=1)
        wrap.columnconfigure(1, minsize=90)
        wrap.rowconfigure(0, minsize=0)
        wrap.rowconfigure(1, minsize=0)

        def file_card_m(row_num, icon, label_key, var, browse_cmd, color=None):
            color = color or C["accent"]
            fr = tk.Frame(wrap, bg=C["bg2"]); fr.grid(row=row_num, column=0, sticky="ew", pady=(0,4))
            fr.columnconfigure(2, weight=1)
            tk.Frame(fr, bg=color, width=4).grid(row=0, column=0, rowspan=2, sticky="ns")
            tk.Label(fr, text=icon, font=("Segoe UI", 13), bg=C["bg2"], fg=color).grid(
                row=0, column=1, padx=(10,6), pady=(8,0), sticky="w")
            tk.Label(fr, text=T(label_key), font=("Segoe UI", 9, "bold"),
                     bg=C["bg2"], fg=color).grid(row=0, column=2, columnspan=2, sticky="w", pady=(8,0))
            tk.Entry(fr, textvariable=var, font=("Consolas", 9),
                     bg=C["bg3"], fg=C["fg"], insertbackground=C["fg"],
                     relief="flat", bd=3).grid(row=1, column=1, columnspan=2, sticky="ew",
                                               padx=(10,4), pady=(2,8))
            _b = mkbtn_c(fr, T("merge.browse_btn"), browse_cmd, color, px=8); _b.grid(row=1, column=3, padx=(0,4), pady=(2,8)); self._reg(_b, T("merge.browse_btn")); self._reg_transp_btn(_b, color)
            # clonarX — limpa o entry e a tabela das entradas desse ficheiro
            def _clear_var(v=var):
                v.set("")
                if hasattr(self, "mtree") and self.mtree.winfo_exists():
                    for iid in self.mtree.get_children(): self.mtree.delete(iid)
                self._mg_data = []  # limpar dados internos da análise
            _bx = mkbtn_c(fr, "✕", _clear_var, C["red"], px=6)
            _bx.grid(row=1, column=4, padx=(0,8), pady=(2,8), sticky="ns"); self._reg_transp_btn(_bx, C["red"])

        file_card_m(0, "📦", "merge.section_a", self.vm_a, self._m_ba, C["accent"])
        file_card_m(1, "📦", "merge.section_b", self.vm_b, self._m_bb, C["blue"])

        # mtool — botões Analisar+Guardar na coluna direita
        mtool = tk.Frame(wrap, bg=C["bg2"])
        mtool.grid(row=0, column=1, rowspan=2, sticky="nsew", padx=(6, 0))
        tk.Frame(mtool, bg=C["accent"], height=2).pack(fill="x")
        mtool_inn = tk.Frame(mtool, bg=C["bg2"], pady=6)
        mtool_inn.pack(fill="both", expand=True, padx=6, pady=6)
        self._mtool_inn = mtool_inn
        _bm1 = mkbtn_c(mtool_inn, T("merge.run_btn"), self._m_run, C["accent"], px=16, fsize=12)
        _bm1.pack(fill="both", expand=True, pady=(0,1))
        self._reg(_bm1, T("merge.run_btn"), icon_size=24, orig_size=12); self._reg_transp_btn(_bm1, C["accent"])
        self._mtool_b1 = _bm1
        _bm2 = mkbtn_c(mtool_inn, T("merge.save_btn"), self._m_save, C["blue"], px=16, fsize=12)
        _bm2.pack(fill="both", expand=True, pady=(1,0))
        self._reg(_bm2, T("merge.save_btn"), icon_size=24, orig_size=12); self._reg_transp_btn(_bm2, C["blue"])
        self._mtool_b2 = _bm2

        # Barra de botões acima da tabela (substitui a antiga status bar)
        self.vm_status = tk.StringVar(value=T("merge.status_init"))
        sb = tk.Frame(wrap, bg=C["bg2"]); sb.grid(row=2, column=0, columnspan=2, sticky="ew")
        tk.Frame(sb, bg=C["bg3"], height=1).pack(fill="x")
        self._mg_btn_bar_top = tk.Frame(sb, bg=C["bg2"], pady=6)
        self._mg_btn_bar_top.pack(fill="x", padx=6)
        tk.Label(self._mg_btn_bar_top, textvariable=self.vm_status,
                 font=("Segoe UI", 9), bg=C["bg2"], fg=C["fg3"],
                 anchor="e").pack(side="right")

        # Treeview — dentro de frame titulado "LOCRES modificado"
        mtbl = tk.Frame(wrap, bg=C["bg2"]); mtbl.grid(row=3, column=0, columnspan=2, sticky="nsew")
        wrap.rowconfigure(3, weight=1)
        tk.Frame(mtbl, bg=C["accent"], height=2).pack(fill="x")
        mtbl_hdr = tk.Frame(mtbl, bg=C["bg2"]); mtbl_hdr.pack(fill="x")
        tk.Label(mtbl_hdr, text="📦", font=("Segoe UI", 13),
                 bg=C["bg2"], fg=C["accent"]).pack(side="left", padx=(8, 4), pady=3)
        tk.Label(mtbl_hdr, text=T("merge.table_title"), font=("Segoe UI", 9, "bold"),
                 bg=C["bg2"], fg=C["accent"]).pack(side="left", pady=3)
        # Barra de botões (para futuras adições)
        self._mg_btn_bar = tk.Frame(mtbl_hdr, bg=C["bg2"])
        self._mg_btn_bar.pack(side="right", padx=6)
        # (botões futuros: mkbtn_c(self._mg_btn_bar, ...).pack(side="left", padx=3))
        tf = tk.Frame(mtbl, bg=C["bg"]); tf.pack(fill="both", expand=True)
        self.mtree = ttk.Treeview(
            tf, columns=("key", "src", "tgt"),
            show="headings", style="LT.Treeview", selectmode="browse")
        for col, tkey, w, stretch in [
            ("key", "compare.col_key",    330, True),
            ("src", "compare.col_source", 280, True),
            ("tgt", "compare.col_target", 280, True),
        ]:
            self.mtree.heading(col, text=T(tkey), anchor="w")
            self.mtree.column(col, width=w, minwidth=60, stretch=stretch)
        self.mtree.tag_configure("new",    foreground=C["bg"],  background=C["blue"])
        self.mtree.tag_configure("normal", foreground=C["fg"])
        self.mtree.tag_configure("even",   background=C["bg_row"])
        vsb = ttk.Scrollbar(tf, orient="vertical",   command=self.mtree.yview)
        hsb = ttk.Scrollbar(tf, orient="horizontal", command=self.mtree.xview)
        self.mtree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.mtree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tf.columnconfigure(0, weight=1); tf.rowconfigure(0, weight=1)

        # Menu de contexto — Merge
        self._m_ctx_menu = tk.Menu(self, tearoff=0,
            bg=C["bg3"], fg=C["fg"], activebackground=C["bg4"],
            activeforeground=C["accent"], font=("Segoe UI", 10), bd=0, relief="flat")
        self._m_ctx_menu.add_command(label=T("ctx.list_options"),
            command=lambda: self._show_list_options("merge"))
        self.mtree.bind("<Button-3>", self._m_ctx_popup)

    def _m_ctx_popup(self, event):
        if not self.mtree.get_children(): return
        try: self._m_ctx_menu.tk_popup(event.x_root, event.y_root)
        finally: self._m_ctx_menu.grab_release()

    def _i_ctx_popup(self, event):
        if not self._i_locres_tree.get_children(): return
        try: self._i_ctx_menu.tk_popup(event.x_root, event.y_root)
        finally: self._i_ctx_menu.grab_release()

    def _m_ba(self):
        p = filedialog.askopenfilename(
            filetypes=[("Locres", "*.locres"), ("Todos", "*.*")])
        if p: self.vm_a.set(p)

    def _m_bb(self):
        p = filedialog.askopenfilename(
            filetypes=[("Locres", "*.locres"), ("Todos", "*.*")])
        if p: self.vm_b.set(p)

    def _m_run(self):
        pa = self.vm_a.get().strip(); pb = self.vm_b.get().strip()
        if not os.path.isfile(pa):
            messagebox.showerror("", T("merge.err_a")); return
        if not os.path.isfile(pb):
            messagebox.showerror("", T("merge.err_b")); return
        _ok, _msg = _validate_locres(pa)
        if not _ok: messagebox.showerror(T("merge.err_a"), _msg); return
        _ok, _msg = _validate_locres(pb)
        if not _ok: messagebox.showerror(T("merge.err_b"), _msg); return
        try:
            lf_a = LocresFile(); lf_a.read(pa)
            lf_b = LocresFile(); lf_b.read(pb)
        except Exception as ex:
            _log("erro", f"LOCRES_LOAD | {ex}", _tb.format_exc())
            messagebox.showerror("", str(ex)); return

        # Build dicts: {ns/key: translation}
        dict_a = {}
        for ns in lf_a:
            for e in ns: dict_a[f"{ns.name}/{e.key}"] = e.translation
        dict_b = {}
        for ns in lf_b:
            for e in ns: dict_b[f"{ns.name}/{e.key}"] = e.translation

        # Order follows B: all entries in B order, then A-only appended
        self._mg_data = []
        seen = set()
        for ns in lf_b:
            for e in ns:
                k = f"{ns.name}/{e.key}"
                seen.add(k)
                src = dict_a.get(k, "")
                tgt = e.translation
                is_new = k not in dict_a
                self._mg_data.append((k, src, tgt if is_new else "", is_new))
        # Entries in A not in B (keep at end)
        for ns in lf_a:
            for e in ns:
                k = f"{ns.name}/{e.key}"
                if k not in seen:
                    self._mg_data.append((k, e.translation, "", False))

        # Populate treeview
        for i in self.mtree.get_children(): self.mtree.delete(i)
        new_count = 0
        for idx, (k, src, tgt, is_new) in enumerate(self._mg_data):
            tag = "new" if is_new else "normal"
            if idx % 2 == 0: tag = (tag, "even")
            self.mtree.insert("", "end", values=(k, src, tgt), tags=tag)
            if is_new: new_count += 1
        total = len(self._mg_data)
        _slog("MERGE ANALYSE", f"{os.path.basename(pa)} + {os.path.basename(pb)}", f"{total} entradas / {new_count} novas")
        self.vm_status.set(T("merge.status_result", total=total, new=new_count))

    def _m_save(self):
        if not self._mg_data:
            messagebox.showwarning("", T("merge.err_no_data")); return
        pb = self.vm_b.get().strip()
        if not os.path.isfile(pb):
            messagebox.showerror("", T("merge.err_b")); return
        out = filedialog.asksaveasfilename(
            defaultextension=".locres",
            initialfile="merged.locres",
            filetypes=[("Locres","*.locres"),("Todos","*.*")])
        if not out: return
        _ok, _msg = _validate_locres(pb)
        if not _ok: messagebox.showerror(T("merge.err_b"), _msg); return
        try:
            lf_b = LocresFile(); lf_b.read(pb)
        except Exception as ex:
            _log("erro", f"LOCRES_SAVE | {ex}", _tb.format_exc())
            messagebox.showerror("", str(ex)); return

        # Build replacement map: key → target (from treeview)
        replace = {}
        for iid in self.mtree.get_children():
            vals = self.mtree.item(iid, "values")
            k, src, tgt = vals[0], vals[1], vals[2]
            if tgt: replace[k] = tgt   # entries with target override source
            elif src: replace[k] = src  # entries with only source keep source

        # Apply to lf_b: update existing + add A-only entries
        # First, build set of B keys for quick lookup
        b_keys = set()
        for ns in lf_b:
            for e in ns:
                k = f"{ns.name}/{e.key}"
                b_keys.add(k)
                if k in replace:
                    e.translation = replace[k]

        # Add A-only entries (appended at end in correct namespace)
        pa = self.vm_a.get().strip()
        if os.path.isfile(pa):
            lf_a = LocresFile(); lf_a.read(pa)
            # Build ns map from lf_b
            ns_map = {ns.name: ns for ns in lf_b}
            for ns_a in lf_a:
                for e_a in ns_a:
                    k = f"{ns_a.name}/{e_a.key}"
                    if k not in b_keys:
                        # Add to matching namespace or create new
                        if ns_a.name in ns_map:
                            ns_map[ns_a.name].strings.append(e_a)
                        else:
                            # Create new namespace in lf_b
                            from pylocres import LocresNamespace
                            new_ns = LocresNamespace(ns_a.name)
                            new_ns.strings.append(e_a)
                            lf_b.namespaces.append(new_ns)
                            ns_map[ns_a.name] = new_ns

        lf_b.write(out)
        _slog("MERGE SAVE", out)
        messagebox.showinfo(T("merge.done_title"), T("merge.done_msg") + f"\n\n{out}")

    # ════════════════════════════════════════════════════════════════════
    # TAB 1 — IMPORTAR
    # ════════════════════════════════════════════════════════════════════
    def _build_import(self, p):
        p.configure(style="TFrame")
        self.vi_locres  = tk.StringVar()
        self.vi_csv     = tk.StringVar()
        self.vi_out     = tk.StringVar()

        wrap = tk.Frame(p, bg=C["bg"])
        wrap.pack(fill="both", expand=True, padx=0, pady=(6, 8))
        wrap.columnconfigure(0, weight=1)
        wrap.columnconfigure(1, minsize=90)
        wrap.rowconfigure(0, minsize=0)
        wrap.rowconfigure(1, minsize=0)  # coluna dos botões de acção

        def file_card(row_num, icon, label_key, var, browse_cmd, color=None, btn_key="import.open_locres"):
            color = color or C["accent"]
            fr = tk.Frame(wrap, bg=C["bg2"], relief="flat")
            fr.grid(row=row_num, column=0, sticky="ew", pady=(0, 6))
            fr.columnconfigure(2, weight=1)
            tk.Frame(fr, bg=color, width=4).grid(row=0, column=0, rowspan=2, sticky="ns")
            tk.Label(fr, text=icon, font=("Segoe UI", 13), bg=C["bg2"], fg=color).grid(
                row=0, column=1, padx=(10, 6), pady=(8, 0), sticky="w")
            tk.Label(fr, text=T(label_key), font=("Segoe UI", 9, "bold"),
                     bg=C["bg2"], fg=color, anchor="w").grid(
                row=0, column=2, columnspan=2, sticky="w", pady=(8, 0))
            tk.Entry(fr, textvariable=var, font=("Consolas", 9),
                     bg=C["bg3"], fg=C["fg"], insertbackground=C["fg"],
                     relief="flat", bd=3).grid(
                row=1, column=1, columnspan=2, sticky="ew", padx=(10, 4), pady=(2, 8))
            _b = mkbtn_c(fr, T(btn_key), browse_cmd, color, px=8); _b.grid(row=1, column=3, padx=(0, 4), pady=(2, 8)); self._reg(_b, T(btn_key)); self._reg_transp_btn(_b, color)
            if label_key == "import.section2": self._i_btn_csv = _b; _b.config(state="disabled")
            # clonarX — limpa o entry e as entradas do ficheiro deste frame
            def _i_clear(v=var, lk=label_key):
                v.set("")
                # frame 1 (LOCRES): limpa a tabela de visualização
                if lk == "import.section1" and hasattr(self, "_i_locres_tree") and self._i_locres_tree.winfo_exists():
                    for iid in self._i_locres_tree.get_children(): self._i_locres_tree.delete(iid)
            _bx = mkbtn_c(fr, "✕", _i_clear, C["red"], px=6)
            _bx.grid(row=1, column=4, padx=(0, 8), pady=(2, 8), sticky="ns"); self._reg_transp_btn(_bx, C["red"])

        file_card(0, "📦", "import.section1", self.vi_locres, self._i_bl, C["accent"], "import.open_locres")
        file_card(1, "📊", "import.section2", self.vi_csv,    self._i_bc, C["blue"],   "import.open_csv")
        file_card(2, "💾", "import.section3", self.vi_out,    self._i_bo, C["green"],  "import.save_locres")

        # Botões de acção — coluna direita ao lado dos cards (permanente)
        itool = tk.Frame(wrap, bg=C["bg2"])
        itool.grid(row=0, column=1, rowspan=3, sticky="nsew", padx=(6, 0))
        wrap.columnconfigure(1, minsize=90)
        tk.Frame(itool, bg=C["accent"], height=2).pack(fill="x")
        itool_inn = tk.Frame(itool, bg=C["bg2"], pady=6)
        itool_inn.pack(fill="both", padx=6, expand=True, pady=6)
        self._itool_inn = itool_inn
        _b1 = mkbtn_c(itool_inn, T("import.run_btn"), self._i_run, C["accent"], px=16, fsize=12)
        _b1 = mkbtn_c(itool_inn, T("import.run_btn"), self._i_run, C["accent"], px=16, fsize=12)
        _b1.pack(fill="both", expand=True, pady=(0, 1))
        self._reg(_b1, T("import.run_btn"), icon_size=32, orig_size=12); self._reg_transp_btn(_b1, C["accent"])
        self._itool_b1 = _b1
        _b2 = mkbtn_c(itool_inn, T("import.export_csv_btn"), self._i_export_csv, C["blue"], px=16, fsize=12)
        _b2.pack(fill="both", expand=True, pady=(1, 0))
        self._reg(_b2, T("import.export_csv_btn"), icon_size=24, orig_size=12); self._reg_transp_btn(_b2, C["blue"])
        self._itool_b2 = _b2
        # PanedWindow: tabela LOCRES (cima) + log (baixo)
        pw_i = tk.PanedWindow(wrap, orient="vertical", bg=C["bg4"],
                              sashwidth=5, sashrelief="flat", bd=0)
        pw_i.grid(row=3, column=0, columnspan=2, sticky="nsew")
        wrap.rowconfigure(3, weight=1)

        # Painel 1 — Tabela LOCRES
        loc_fr = tk.Frame(pw_i, bg=C["bg2"])
        tk.Frame(loc_fr, bg=C["accent"], height=2).pack(fill="x")
        loc_hdr = tk.Frame(loc_fr, bg=C["bg2"]); loc_hdr.pack(fill="x")
        tk.Label(loc_hdr, text="📦", font=("Segoe UI", 13),
                 bg=C["bg2"], fg=C["accent"]).pack(side="left", padx=(8, 4), pady=3)
        tk.Label(loc_hdr, text=T("import.locres_table_title"), font=("Segoe UI", 9, "bold"),
                 bg=C["bg2"], fg=C["accent"]).pack(side="left", pady=3)
        # Contadores à direita
        self._i_count_total = tk.StringVar(value="")
        self._i_count_new   = tk.StringVar(value="")
        _cnt_fr = tk.Frame(loc_hdr, bg=C["bg2"])
        _cnt_fr.pack(side="right", padx=(0, 10))
        tk.Label(_cnt_fr, textvariable=self._i_count_total,
                 font=("Segoe UI", 9), bg=C["bg2"], fg=C["fg3"]).pack(side="left")
        tk.Label(_cnt_fr, textvariable=self._i_count_new,
                 font=("Segoe UI", 9, "bold"), bg=C["bg2"], fg=C["orange"]).pack(side="left", padx=(8, 0))
        lt = tk.Frame(loc_fr, bg=C["bg"]); lt.pack(fill="both", expand=True)
        self._i_locres_tree = ttk.Treeview(
            lt, columns=("key", "src", "tgt"), show="headings",
            style="IL.Treeview", selectmode="extended")
        self._i_locres_tree.heading("key", text=T("editor.col_key"),    anchor="w")
        self._i_locres_tree.heading("src", text=T("editor.col_source"), anchor="w")
        self._i_locres_tree.heading("tgt", text=T("editor.col_target"), anchor="w")
        self._i_locres_tree.column("key", width=240, minwidth=60)
        self._i_locres_tree.column("src", width=320, minwidth=60)
        self._i_locres_tree.column("tgt", width=320, minwidth=60)
        self._i_locres_tree.tag_configure("even",       background=C["bg_row"])
        self._i_locres_tree.tag_configure("translated",     foreground=C["orange"], background="#2a1800")
        self._i_locres_tree.tag_configure("translated_sel", foreground=C["bg"],     background=C["orange"])
        _lt_vsb = ttk.Scrollbar(lt, orient="vertical",   command=self._i_locres_tree.yview)
        _lt_hsb = ttk.Scrollbar(lt, orient="horizontal", command=self._i_locres_tree.xview)
        self._i_locres_tree.configure(yscrollcommand=_lt_vsb.set, xscrollcommand=_lt_hsb.set)
        self._i_locres_tree.grid(row=0, column=0, sticky="nsew")
        _lt_vsb.grid(row=0, column=1, sticky="ns")
        _lt_hsb.grid(row=1, column=0, sticky="ew")
        lt.columnconfigure(0, weight=1); lt.rowconfigure(0, weight=1)
        # Menu de contexto — Importar
        self._i_ctx_menu = tk.Menu(self, tearoff=0,
            bg=C["bg3"], fg=C["fg"], activebackground=C["bg4"],
            activeforeground=C["accent"], font=("Segoe UI", 10), bd=0, relief="flat")
        self._i_ctx_menu.add_command(label=T("ctx.list_options"),
            command=lambda: self._show_list_options("import"))
        self._i_locres_tree.bind("<Button-3>", self._i_ctx_popup)
        self._i_key_to_iid      = {}   # key → iid
        self._i_translated_iids = set()   # iids com tradução (laranja, fixos)
        # Auto-refresh quando ficheiros mudam
        def _on_locres_change(*_):
            has = bool(self.vi_locres.get().strip())
            if hasattr(self, "_i_btn_csv") and self._i_btn_csv.winfo_exists():
                self._i_btn_csv.config(state="normal" if has else "disabled")
            self.after(300, self._i_refresh_locres)
        self.vi_locres.trace_add("write", _on_locres_change)
        self.vi_csv.trace_add("write",    lambda *_: self.after(300, self._i_update_csv_overlay))
        # Impede desseleção das entradas traduzidas
        self._i_locres_tree.bind("<<TreeviewSelect>>", self._i_on_locres_select)
        pw_i.add(loc_fr, stretch="always", minsize=80)

        # Painel 2 — Log
        log_fr = tk.Frame(pw_i, bg=C["bg"])
        lhdr = tk.Frame(log_fr, bg=C["bg3"])
        lhdr.pack(fill="x")
        tk.Label(lhdr, text="●", font=("Segoe UI", 9),
                 bg=C["bg3"], fg=C["green"]).pack(side="left", padx=(10, 4), pady=3)
        tk.Label(lhdr, text=T("import.log_label"),
                 font=("Segoe UI", 9, "bold"),
                 bg=C["bg3"], fg=C["fg2"]).pack(side="left", pady=3)
        self.ilog = scrolledtext.ScrolledText(
            log_fr, font=("Consolas", 9), bg=C["bg2"], fg=C["green"],
            insertbackground=C["fg"], relief="flat", bd=0, height=6)
        self.ilog.pack(fill="both", expand=True)
        pw_i.add(log_fr, stretch="always", minsize=60)

    def _i_bl(self):
        p = filedialog.askopenfilename(
            filetypes=[("Locres", "*.locres"), ("Todos", "*.*")])
        if p:
            self.vi_locres.set(p)
            if not self.vi_out.get():
                b, e = os.path.splitext(p); self.vi_out.set(b + "_PT" + e)
            if not _ICONS_ONLY: self._hdr_var.set(f"LocresTools {VERSION}  —  {p}")


    def _i_refresh_locres(self):
        """Carrega ficheiro LOCRES na tabela da aba Importar."""
        tree = getattr(self, '_i_locres_tree', None)
        if tree is None or not tree.winfo_exists(): return
        tree.delete(*tree.get_children())
        self._i_key_to_iid      = {}   # key → iid (apenas entradas do LOCRES original)
        self._i_original_tags   = {}   # iid → tag original (even/odd) para reset
        self._i_translated_iids = set()
        self._i_new_iids        = set()   # iids das linhas novas vindas do CSV
        path = self.vi_locres.get().strip()
        if not os.path.isfile(path): return
        try:
            import tempfile, csv as _csv
            with tempfile.NamedTemporaryFile(suffix=".csv", delete=False,
                                            dir=os.path.join(BASE, "Data")) as _t:
                _tmp = _t.name
            locres_to_csv(path, _tmp, lambda *_: None)
            with open(_tmp, encoding="utf-8-sig") as _f:
                reader = _csv.DictReader(_f)
                i = 0
                for row in reader:
                    key = row.get("key", ""); src = row.get("source", "")
                    tag = ("even",) if i % 2 == 0 else ()
                    iid = tree.insert("", "end", values=(key, src, ""), tags=tag)
                    self._i_key_to_iid[key]    = iid
                    self._i_original_tags[iid] = tag
                    i += 1
            try: os.unlink(_tmp)
            except: pass
        except Exception as _ex:
            _log("erro", f"LOCRES_REFRESH | {_ex}", _tb.format_exc())
        # Actualiza contador total
        n = len(self._i_key_to_iid)
        if hasattr(self, "_i_count_total"):
            self._i_count_total.set(f"Entradas: {n}" if n else "")
            self._i_count_new.set("")
        self._i_apply_csv_order()
        self._i_update_csv_overlay()

    def _i_apply_csv_order(self):
        """Reordena a tabela da aba Importar pela ordem do CSV.
        Usa detach + reattach para garantir ordem correcta.
        """
        tree = getattr(self, "_i_locres_tree", None)
        if tree is None or not tree.winfo_exists(): return
        csv_path = self.vi_csv.get().strip()
        if not os.path.isfile(csv_path): return
        try:
            import csv as _csv2
            with open(csv_path, encoding="utf-8-sig", newline="") as _f:
                csv_keys = [r.get("key","").strip() for r in _csv2.DictReader(_f) if r.get("key","").strip()]
            # Mapa combinado: LOCRES + entradas novas do CSV
            key_to_iid = {**getattr(self, "_i_key_to_iid", {}),
                          **getattr(self, "_i_new_key_to_iid", {})}
            # Ordem final: exactamente a ordem do CSV (inclui novas)
            ordered     = [key_to_iid[k] for k in csv_keys if k in key_to_iid and tree.exists(key_to_iid[k])]
            in_order    = set(ordered)
            remaining   = [iid for iid in tree.get_children() if iid not in in_order]
            final_order = ordered + remaining
            # Detach todos + reattach na ordem correcta (mais eficiente que move)
            for iid in list(tree.get_children()):
                tree.detach(iid)
            for iid in final_order:
                tree.reattach(iid, "", "end")
        except Exception: pass

    def _i_update_csv_overlay(self):
        """Quando CSV é carregado:
           - preenche Target nas entradas EXISTENTES (só se o CSV tiver tradução)
           - INSERE entradas NOVAS na posição relativa que têm no CSV (tag laranja)
        """
        tree = getattr(self, '_i_locres_tree', None)
        if tree is None or not tree.winfo_exists(): return

        # ── Reset overlay anterior ───────────────────────────────────────
        for iid in getattr(self, '_i_new_iids', set()):
            try: tree.delete(iid)
            except: pass
        self._i_new_iids        = set()
        self._i_new_key_to_iid  = {}
        self._i_translated_iids = set()
        for iid, orig_tag in getattr(self, '_i_original_tags', {}).items():
            try:
                vals = tree.item(iid, "values")
                tree.item(iid, values=(vals[0], vals[1], ""), tags=orig_tag)
            except: pass

        csv_path = self.vi_csv.get().strip()
        if not os.path.isfile(csv_path): return

        try:
            import csv as _csv
            key_to_iid   = getattr(self, '_i_key_to_iid', {})
            orig_tags    = getattr(self, '_i_original_tags', {})
            last_ref_iid = None

            with open(csv_path, encoding="utf-8-sig") as _f:
                for row in _csv.DictReader(_f):
                    key     = row.get("key", "")
                    src_val = row.get("source", "")
                    tgt     = row.get("target", "")

                    iid = key_to_iid.get(key)
                    if iid:
                        # Existente: preenche Target só se o CSV tiver tradução
                        if tgt.strip():
                            orig = orig_tags.get(iid, ())
                            vals = tree.item(iid, "values")
                            tree.item(iid, values=(vals[0], vals[1], tgt), tags=orig)
                            self._i_translated_iids.add(iid)
                        last_ref_iid = iid
                    else:
                        # Nova: insere APÓS a última entry de referência vista no CSV
                        if tgt.strip() or src_val.strip():
                            pos = 0 if last_ref_iid is None else tree.index(last_ref_iid) + 1
                            new_iid = tree.insert(
                                "", pos,
                                values=(key, src_val, tgt),
                                tags=("translated",))
                            self._i_new_iids.add(new_iid)
                            self._i_new_key_to_iid[key] = new_iid
                            last_ref_iid = new_iid

            # Scroll até à primeira entrada nova (laranja)
            if self._i_new_iids:
                all_iids = tree.get_children()
                first = next((i for i in all_iids if i in self._i_new_iids), None)
                if first:
                    tree.see(first)
            # Actualiza contador de novas
            if hasattr(self, "_i_count_new"):
                nn = len(self._i_new_iids)
                self._i_count_new.set(f"  Novas: {nn}" if nn else "")
        except Exception: pass
        # Reordenar pela ordem do CSV após overlay completo
        self._i_apply_csv_order()
    def _i_on_locres_select(self, _event=None):
        """Mantém cor laranja nas entradas novas mesmo quando seleccionadas."""
        tree = self._i_locres_tree
        if not tree.winfo_exists(): return
        selected = set(tree.selection())
        # Verificar todos os items com tag translated ou translated_sel
        for iid in tree.get_children():
            tags = tree.item(iid, "tags")
            if "translated" not in tags and "translated_sel" not in tags: continue
            new_tags = [t for t in tags if t not in ("translated", "translated_sel")]
            new_tags.append("translated_sel" if iid in selected else "translated")
            tree.item(iid, tags=tuple(new_tags))

    def _i_bc(self):
        p = filedialog.askopenfilename(
            filetypes=[("CSV", "*.csv"), ("Todos", "*.*")])
        if p: self.vi_csv.set(p)

    def _i_bo(self):
        _src = self.vi_locres.get().strip()
        _init = os.path.splitext(os.path.basename(_src))[0] + "_PT.locres" if _src else "output_PT.locres"
        p = filedialog.asksaveasfilename(
            defaultextension=".locres",
            initialfile=_init,
            filetypes=[("Locres", "*.locres"), ("Todos", "*.*")])
        if p: self.vi_out.set(p)

    def _i_export_csv(self):
        l = self.vi_locres.get().strip()
        self.ilog.delete("1.0", tk.END)
        if not os.path.isfile(l):
            messagebox.showerror("", T("import.err_locres")); return
        _init_csv = os.path.splitext(os.path.basename(l))[0] + ".csv" if l else "export.csv"
        o = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile=_init_csv,
            filetypes=[("CSV", "*.csv"), ("Todos", "*.*")])
        if not o: return
        try:
            ok = locres_to_csv(l, o, self._ilog)
            if ok: messagebox.showinfo(T("import.done_title"),
                                       T("import.export_csv_done") + f"\n\n{o}")
        except Exception as ex:
            self._ilog(f"\nERRO: {ex}")
            self._ilog(_tb.format_exc())
            messagebox.showerror("", str(ex))

    def _ilog(self, m):
        self.ilog.insert(tk.END, m + "\n")
        self.ilog.see(tk.END); self.update_idletasks()

    def _i_run(self):
        l = self.vi_locres.get().strip()
        c = self.vi_csv.get().strip()
        o = self.vi_out.get().strip()
        self.ilog.delete("1.0", tk.END)
        if not os.path.isfile(l):
            messagebox.showerror("", T("import.err_locres")); return
        _ok, _msg = _validate_locres(l)
        if not _ok:
            messagebox.showerror(T("import.err_locres"), _msg); return
        if not os.path.isfile(c):
            messagebox.showerror("", T("import.err_csv")); return
        if not o:
            messagebox.showerror("", T("import.err_out")); return
        # Dual logger — escreve no painel ilog E no ficheiro de sessão
        _session_lines = []
        def _dual_log(msg):
            self._ilog(msg)
            _session_lines.append(msg)

        _slog("GERAR LOCRES", f"{os.path.basename(l)} + {os.path.basename(c)} → {os.path.basename(o)}")
        try:
            ok = import_csv_into_locres(l, c, o, _dual_log)
            detail = "\n".join(_session_lines)
            if ok:
                _slog("GERAR LOCRES", o, "OK", detail)
                messagebox.showinfo(T("import.done_title"), T("import.done_msg") + f"\n\n{o}")
            else:
                _slog("GERAR LOCRES", o, "FALHOU", detail)
        except Exception as ex:
            detail = "\n".join(_session_lines) + f"\nERRO: {ex}\n" + _tb.format_exc()
            _slog("GERAR LOCRES", o, "ERRO", detail)
            _log("erro", f"GERAR_LOCRES | {os.path.basename(o)} | {ex}", _tb.format_exc(),
                 f"GERAR_LOCRES | {os.path.basename(o)} | {ex}", _tb.format_exc())
            self._ilog(f"\nERRO: {ex}")
            self._ilog(_tb.format_exc())
            messagebox.showerror("", str(ex))

    # ════════════════════════════════════════════════════════════════════
    # TAB 2 — COMPARAR
    # ════════════════════════════════════════════════════════════════════
    def _build_compare(self, parent):
        parent.configure(style="TFrame")
        top_wrap = tk.Frame(parent, bg=C["bg"])
        top_wrap.pack(fill="x", padx=0, pady=(6, 0))
        top_wrap.columnconfigure(0, weight=1)
        top_wrap.columnconfigure(1, minsize=90)

        # Frames CSV A / B — directamente no top_wrap, igual à Merge
        self.vc_a = tk.StringVar(); self.vc_b = tk.StringVar()
        for _crow, (var, lkey, icon, color, bkey) in enumerate([
            (self.vc_a, "compare.csv_a_label", "📄", C["red"],  "compare.browse_a"),
            (self.vc_b, "compare.csv_b_label", "📊", C["blue"], "compare.browse_b"),
        ]):
            fr = tk.Frame(top_wrap, bg=C["bg2"])
            fr.grid(row=_crow, column=0, sticky="ew", pady=(0, 4))
            fr.columnconfigure(2, weight=1)
            tk.Frame(fr, bg=color, width=4).grid(row=0, column=0, rowspan=2, sticky="ns")
            tk.Label(fr, text=icon, font=("Segoe UI", 13), bg=C["bg2"], fg=color).grid(
                row=0, column=1, padx=(10, 6), pady=(8, 0), sticky="w")
            tk.Label(fr, text=T(lkey), font=("Segoe UI", 9, "bold"), bg=C["bg2"], fg=color).grid(
                row=0, column=2, columnspan=2, sticky="w", pady=(8, 0))
            _r = tk.Frame(fr, bg=C["bg2"])
            _r.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(10, 4), pady=(2, 8))
            tk.Entry(_r, textvariable=var, font=("Consolas", 9),
                     bg=C["bg3"], fg=C["fg"], insertbackground=C["fg"],
                     relief="flat", bd=3).pack(side="left", fill="x", expand=True)
            _v = var; _c = color
            _b = mkbtn_c(_r, T(bkey), lambda v=_v: self._c_browse(v), _c, px=8); _b.pack(side="left", padx=(6, 0)); self._reg(_b, T(bkey)); self._reg_transp_btn(_b, _c)
            # clonarX — limpa o entry e as entradas da tabela
            def _c_clear(v=var):
                v.set("")
                # Limpar tabela, _cmp_data e desactivar radiobuttons
                if hasattr(self, "ctree") and self.ctree.winfo_exists():
                    for iid in self.ctree.get_children(): self.ctree.delete(iid)
                self._cmp_data = []
                self.vc_mode.set("all")
                self._c_set_filter_enabled(False)
            _bx = mkbtn_c(_r, "✕", _c_clear, C["red"], px=6); _bx.pack(side="left", padx=(4, 0), fill="y"); self._reg_transp_btn(_bx, C["red"])

        # ctool — coluna direita
        ctool = tk.Frame(top_wrap, bg=C["bg2"])
        ctool.grid(row=0, column=1, rowspan=2, sticky="nsew", padx=(6, 0))
        tk.Frame(ctool, bg=C["accent"], height=2).pack(fill="x")
        ctool_inn = tk.Frame(ctool, bg=C["bg2"], pady=6)
        ctool_inn.pack(fill="both", expand=True, padx=6, pady=6)
        self._ctool_inn = ctool_inn
        _bc1 = mkbtn_c(ctool_inn, T("compare.run_btn"), self._c_run, C["red"], px=16, fsize=12)
        _bc1.pack(fill="both", expand=True, pady=(0,1))
        self._reg(_bc1, T("compare.run_btn"), icon_size=24, orig_size=12); self._reg_transp_btn(_bc1, C["red"])
        self._ctool_b1 = _bc1
        _bc2 = mkbtn_c(ctool_inn, T("compare.export_btn"), self._c_export, C["blue"], px=16, fsize=12)
        _bc2.pack(fill="both", expand=True, pady=(1,0))
        self._reg(_bc2, T("compare.export_btn"), icon_size=24, orig_size=12); self._reg_transp_btn(_bc2, C["blue"])
        self._ctool_b2 = _bc2

        # Status bar — largura total, igual à Merge
        self.vc_status = tk.StringVar(value=T("compare.status_init"))
        sb = tk.Frame(parent, bg=C["bg2"]); sb.pack(fill="x")
        tk.Frame(sb, bg=C["bg3"], height=1).pack(fill="x")
        self._cmp_btn_bar = tk.Frame(sb, bg=C["bg2"], pady=6)
        self._cmp_btn_bar.pack(fill="x", padx=6)
        tk.Label(self._cmp_btn_bar, textvariable=self.vc_status,
                 font=("Segoe UI", 9), bg=C["bg2"], fg=C["fg3"],
                 anchor="e").pack(side="right")

        # Treeview
        ctbl = tk.Frame(parent, bg=C["bg2"])
        # pack do ctbl feito no final, após os side="bottom"
        tk.Frame(ctbl, bg=C["red"], height=2).pack(fill="x")
        ctbl_hdr = tk.Frame(ctbl, bg=C["bg2"]); ctbl_hdr.pack(fill="x")
        tk.Label(ctbl_hdr, text="📄", font=("Segoe UI", 13),
                 bg=C["bg2"], fg=C["red"]).pack(side="left", padx=(8,4), pady=3)
        tk.Label(ctbl_hdr, text=T("compare.table_title"), font=("Segoe UI", 9, "bold"),
                 bg=C["bg2"], fg=C["red"]).pack(side="left", pady=3)
        tf = tk.Frame(ctbl, bg=C["bg"])
        tf.pack(fill="both", expand=True)
        self.ctree = ttk.Treeview(
            tf, columns=("key", "source", "target"),
            show="headings", style="LT.Treeview", selectmode="browse")
        for col, tkey, w, stretch in [
            ("key",    "compare.col_key",    330, True),
            ("source", "compare.col_source", 245, True),
            ("target", "compare.col_target", 245, True),
        ]:
            self.ctree.heading(col, text=T(tkey), anchor="w")
            self.ctree.column(col, width=w, minwidth=60, stretch=stretch)
        self.ctree.tag_configure("only_a",    foreground=C["red"])
        self.ctree.tag_configure("only_b",    foreground=C["blue"])
        self.ctree.tag_configure("different", foreground=C["yellow"])
        self.ctree.tag_configure("even",      background=C["bg_row"])
        vsb = ttk.Scrollbar(tf, orient="vertical",   command=self.ctree.yview)
        hsb = ttk.Scrollbar(tf, orient="horizontal",  command=self.ctree.xview)
        self.ctree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.ctree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tf.columnconfigure(0, weight=1); tf.rowconfigure(0, weight=1)
        self._cmp_inline_entry = None
        self.ctree.bind("<Double-1>",        self._c_on_double)
        self.ctree.bind("<Button-3>",        self._c_ctx_popup)
        self.ctree.bind("<<TreeviewSelect>>", self._c_on_select)
        # Context menu — igual ao editor
        self._c_ctx_menu = tk.Menu(self, tearoff=0,
            bg=C["bg3"], fg=C["fg"], activebackground=C["bg4"],
            activeforeground=C["accent"], font=("Segoe UI", 10), bd=0, relief="flat")
        self._c_ctx_menu.add_command(label=T("editor.ctx_copy_key"),
            command=self._c_copy_key)
        self._c_ctx_menu.add_command(label=T("editor.ctx_copy_src"),
            command=lambda: self._c_copy_col(1))
        self._c_ctx_menu.add_command(label=T("editor.ctx_copy_tgt"),
            command=lambda: self._c_copy_col(2))
        self._c_ctx_menu.add_separator()
        self._c_ctx_menu.add_command(label=T("editor.ctx_clear_src"),
            command=lambda: self._c_clear_col(1))
        self._c_ctx_menu.add_command(label=T("editor.ctx_clear_tgt"),
            command=lambda: self._c_clear_col(2))
        self._c_ctx_menu.add_separator()
        self._c_ctx_menu.add_command(label=T("ctx.list_options"),
            command=lambda: self._show_list_options("compare"))

        # Ctrl+C / Ctrl+T hotkeys on ctree
        self.ctree.bind("<Control-c>", self._c_ctrl_c)
        self.ctree.bind("<Control-t>", self._c_ctrl_t)

        # Hotkeys bar — igual ao editor
        cmp_shortcuts = [
            ("2× Click",   "editor.hk_edit",       C["cyan"]),
            ("Enter",      "editor.hk_confirm",    C["green"]),
            ("Esc",        "editor.hk_cancel",     C["red"]),
            ("Tab",        "editor.hk_next_col",   C["fg"]),
            ("Ctrl + C",   "editor.hk_copy_key",   C["accent"]),
            ("Ctrl + T",   "editor.hk_src_to_tgt", C["yellow"]),
        ]
        self.vc_mode = tk.StringVar(value="all")
        self.vc_search = tk.StringVar()

        # ── Hotkeys — colapsável, entre os botões e a tabela ────────────
        _hk_cmp_outer = tk.Frame(parent, bg=C["bg3"])
        _hk_cmp_outer.pack(side="bottom", fill="x")
        _hk_cmp_open = [self._s.get("hk_cmp_open", "1") == "1"]
        _hk_cmp_hdr = tk.Frame(_hk_cmp_outer, bg=C["bg3"], cursor="hand2")
        _hk_cmp_hdr.pack(fill="x")
        _hk_cmp_arrow = tk.Label(_hk_cmp_hdr,
                                  text="▾" if _hk_cmp_open[0] else "▸",
                                  font=("Segoe UI", 9, "bold"), bg=C["bg3"], fg=C["fg3"])
        _hk_cmp_arrow.pack(side="left", padx=(8, 4), pady=2)
        tk.Label(_hk_cmp_hdr, text="Hotkeys Info",
                 font=("Segoe UI", 8), bg=C["bg3"], fg=C["fg3"]).pack(side="left")
        hk = tk.Frame(_hk_cmp_outer, bg=C["bg3"], padx=12, pady=6)
        if _hk_cmp_open[0]: hk.pack(fill="x")
        hk_cols = 3; hk_rpc = -(-len(cmp_shortcuts) // hk_cols)
        for ci in range(hk_cols):
            col_fr = tk.Frame(hk, bg=C["bg3"]); col_fr.pack(side="left", fill="x", expand=True,
                                                              padx=(0 if ci == 0 else 12, 0))
            for ri in range(hk_rpc):
                idx = ci * hk_rpc + ri
                if idx >= len(cmp_shortcuts): break
                key, tkey, color = cmp_shortcuts[idx]
                row_fr = tk.Frame(col_fr, bg=C["bg3"]); row_fr.pack(fill="x", pady=1)
                tk.Label(row_fr, text=key, font=("Consolas", 9, "bold"),
                         bg=_tint(color), fg=color,
                         padx=6, pady=1, width=10, anchor="center").pack(side="left")
                tk.Label(row_fr, text=T(tkey), font=("Segoe UI", 9),
                         bg=C["bg3"], fg=C["fg3"],
                         padx=8, anchor="w").pack(side="left", fill="x")
        def _toggle_hk_cmp(_=None):
            if _hk_cmp_open[0]: hk.pack_forget(); _hk_cmp_arrow.config(text="▸")
            else:               hk.pack(fill="x"); _hk_cmp_arrow.config(text="▾")
            _hk_cmp_open[0] = not _hk_cmp_open[0]
            self._s["hk_cmp_open"] = "1" if _hk_cmp_open[0] else "0"
            save_settings(self._s)
        _hk_cmp_hdr.bind("<Button-1>", _toggle_hk_cmp)
        _hk_cmp_arrow.bind("<Button-1>", _toggle_hk_cmp)

        # ── Filtros (radiobuttons) — entre hotkeys e tabela ───────────────
        filter_bar = tk.Frame(parent, bg=C["bg2"])
        filter_bar.pack(side="bottom", fill="x")
        tk.Frame(filter_bar, bg=C["bg3"], height=1).pack(fill="x")
        fb_inn = tk.Frame(filter_bar, bg=C["bg2"]); fb_inn.pack(fill="x", padx=10, pady=5)
        tk.Label(fb_inn, text=T("compare.show_label"),
                 font=("Segoe UI", 10, "bold"), bg=C["bg2"], fg=C["fg3"]).pack(side="left", padx=(0, 6))
        self._c_filter_radios = []
        for label, val, col in [
            (T("compare.filter_only_a"), "missing_in_b", C["red"]),
            (T("compare.filter_only_b"), "missing_in_a", C["blue"]),
            (T("compare.filter_diff"),   "different",    C["yellow"]),
            (T("compare.filter_all"),    "all",          C["green"]),
        ]:
            _r = mkradio_c(fb_inn, label, self.vc_mode, val, col, parent_bg=C["bg2"], px=6, cmd=self._c_filter)
            _r.pack(side="left", padx=2)
            self._reg_radio(_r, label); self._reg_transp_radio(_r, col, self.vc_mode, val)
            # Desactivar o Frame e o Label interno
            fr_w = _r; lbl_w = fr_w.winfo_children()[0] if fr_w.winfo_children() else None
            self._c_filter_radios.append((fr_w, lbl_w, col))

        # Inicializar radiobuttons como disabled; "Tudo" seleccionado por default
        self.vc_mode.set("all")
        self._c_set_filter_enabled(False)

        # ctbl packed por último para não esconder os side="bottom"
        ctbl.pack(fill="both", expand=True)

        self._cmp_data = []

    def _c_on_double(self, event):
        region = self.ctree.identify_region(event.x, event.y)
        if region != "cell": return
        col  = self.ctree.identify_column(event.x)   # "#1"=key, "#2"=src, "#3"=tgt
        item = self.ctree.identify_row(event.y)
        if not item: return
        cidx = int(col[1:]) - 1   # 0=key, 1=src, 2=tgt
        if cidx == 0:
            # Key — readonly entry (select/copy only)
            self._c_inline_edit(item, col, cidx, readonly=True)
        else:
            self._c_inline_edit(item, col, cidx, readonly=False)

    def _c_inline_edit(self, item, col, cidx, readonly=False):
        """Inline entry sobre célula do Compare — readonly para key, editável para src/tgt."""
        if self._cmp_inline_entry and self._cmp_inline_entry.winfo_exists():
            self._cmp_inline_entry.destroy()
        bbox = self.ctree.bbox(item, col)
        if not bbox: return
        x, y, w, h = bbox
        vals = self.ctree.item(item, "values")
        val  = vals[cidx] if cidx < len(vals) else ""
        var  = tk.StringVar(value=val)
        e = tk.Entry(self.ctree, textvariable=var,
                     font=("Consolas", 9),
                     bg=C["bg4"] if readonly else C["bg3"],
                     fg=C["fg"], relief="flat", bd=1,
                     insertbackground=C["fg"],
                     selectbackground=C["accent"], selectforeground=C["bg"])
        e.place(x=x, y=y, width=w, height=h)
        e.select_range(0, tk.END)
        e.focus_set()
        self._cmp_inline_entry = e
        if readonly:
            e.config(state="normal")
            e.bind("<Key>", lambda ev: "break" if ev.keysym not in
                   ("Left","Right","Home","End","c","a","Control_L","Control_R","Escape","Return") else None)
            e.bind("<Return>",   lambda _: e.destroy())
            e.bind("<Escape>",   lambda _: e.destroy())
            e.bind("<FocusOut>", lambda _: e.destroy())
        else:
            def _commit(ev=None):
                new_val = var.get()
                v = list(self.ctree.item(item, "values"))
                v[cidx] = new_val
                self.ctree.item(item, values=tuple(v))
                # Update _cmp_data
                all_iids = self.ctree.get_children()
                try:
                    row_idx = list(all_iids).index(item)
                    if row_idx < len(self._cmp_data):
                        lst = list(self._cmp_data[row_idx])
                        # _cmp_data = [(sit, key, src, tgt)]
                        # cidx 1=src → index 2; cidx 2=tgt → index 3
                        lst[cidx + 1] = new_val
                        self._cmp_data[row_idx] = tuple(lst)
                except (ValueError, IndexError): pass
                e.destroy()
            e.bind("<Return>",   _commit)
            e.bind("<Escape>",   lambda _: e.destroy())
            e.bind("<FocusOut>", _commit)
            e.bind("<Tab>",      lambda ev: (_commit(), "break"))

    def _c_ctx_popup(self, event):
        if not self.ctree.get_children(): return
        iid = self.ctree.identify_row(event.y)
        if iid:
            self.ctree.selection_set(iid)
            self._c_ctx_menu.tk_popup(event.x_root, event.y_root)

    def _c_copy_col(self, col_idx):
        """col_idx: 0=key, 1=src, 2=tgt dentro dos values do ctree."""
        sel = self.ctree.selection()
        if not sel: return
        vals = self.ctree.item(sel[0], "values")
        if col_idx < len(vals):
            self.clipboard_clear()
            self.clipboard_append(vals[col_idx])

    def _c_ctrl_c(self, event):
        sel = self.ctree.selection()
        if not sel: return
        self.clipboard_clear()
        self.clipboard_append(self.ctree.item(sel[0], "values")[0])

    def _c_ctrl_t(self, event):
        """Source → Target na linha seleccionada do Compare."""
        sel = self.ctree.selection()
        if not sel: return
        iid  = sel[0]
        vals = list(self.ctree.item(iid, "values"))
        if len(vals) >= 3:
            vals[2] = vals[1]
            self.ctree.item(iid, values=tuple(vals))
            all_iids = list(self.ctree.get_children())
            try:
                ri = all_iids.index(iid)
                if ri < len(self._cmp_data):
                    lst = list(self._cmp_data[ri]); lst[3] = lst[2]
                    self._cmp_data[ri] = tuple(lst)
            except (ValueError, IndexError): pass

    def _c_clear_col(self, col_idx):
        """Limpa Source (1) ou Target (2) na linha seleccionada do Compare."""
        sel = self.ctree.selection()
        if not sel: return
        iid  = sel[0]
        vals = list(self.ctree.item(iid, "values"))
        if col_idx < len(vals):
            vals[col_idx] = ""
            self.ctree.item(iid, values=tuple(vals))
            all_iids = list(self.ctree.get_children())
            try:
                ri = all_iids.index(iid)
                if ri < len(self._cmp_data):
                    lst = list(self._cmp_data[ri])
                    lst[col_idx + 1] = ""   # (sit, key, src, tgt) → +1
                    self._cmp_data[ri] = tuple(lst)
            except (ValueError, IndexError): pass

    def _ed_reorder_by_ref(self):
        if not self._ed_rows: return
        kc = self._ed_col_key
        if self._ed_insert_at_ref.get() and self._ref_rows:
            ref_order = {str(r.get(self._ref_col_key,"") or ""): i
                         for i, r in enumerate(self._ref_rows)}
            in_ref  = sorted([r for r in self._ed_rows if r.get(kc,"") in ref_order],
                             key=lambda r: ref_order.get(r.get(kc,""), 999999))
            not_ref = [r for r in self._ed_rows if r.get(kc,"") not in ref_order]
            self._ed_rows = in_ref + not_ref
        else:
            orig_order = {k: i for i, k in enumerate(
                getattr(self, "_ed_orig_key_order", []))}
            in_orig  = sorted([r for r in self._ed_rows if r.get(kc,"") in orig_order],
                              key=lambda r: orig_order.get(r.get(kc,""), 999999))
            not_orig = [r for r in self._ed_rows if r.get(kc,"") not in orig_order]
            self._ed_rows = in_orig + not_orig
        self._ed_pop_all(); self._ed_upd()

    def _c_import_to_editor(self):
        if not self._ed_rows:
            messagebox.showerror("", T("editor.err_no_file")); return
        path = filedialog.askopenfilename(
            filetypes=[("CSV", "*.csv"), ("Todos", "*.*")])
        if not path: return
        self._ed_cmp_path.set(path)
        cmp_rows, _ = _read_dict(path)
        if not cmp_rows:
            messagebox.showerror("", T("editor.err_empty")); return
        key_to_idx = {str(r.get(self._ed_col_key, "")): i
                      for i, r in enumerate(self._ed_rows)}
        if not hasattr(self, "_ed_cmp_added_keys"): self._ed_cmp_added_keys = set()
        added = 0; updated = 0; new_entries = []
        for key, row in cmp_rows.items():
            src = str(row.get("source", "") or "").strip()
            tgt = str(row.get("target", "") or "").strip()
            if key in key_to_idx:
                idx = key_to_idx[key]
                self._ed_rows[idx][self._ed_col_src] = src
                if tgt: self._ed_rows[idx][self._ed_col_tgt] = tgt
                updated += 1
            else:
                new_entries.append({self._ed_col_key: key,
                                    self._ed_col_src: src, self._ed_col_tgt: tgt})
                self._ed_cmp_added_keys.add(key)
                added += 1
        self._ed_rows.extend(new_entries)
        self._ed_fmode.set("all"); self._ed_pop_all()
        if added > 0 and self._ed_all_iids: self.etree.see(self._ed_all_iids[-1])
        self._ed_upd()
        messagebox.showinfo("", T("editor.import_done", added=added, updated=updated))

    def _c_browse(self, var):
        p = filedialog.askopenfilename(
            filetypes=[("CSV", "*.csv"), ("Todos", "*.*")])
        if p: var.set(p)

    def _c_set_filter_enabled(self, enabled):
        """Activa/desactiva os radiobuttons de filtro da aba Comparar."""
        if not hasattr(self, "_c_filter_radios"): return
        for fr_w, lbl_w, col in self._c_filter_radios:
            if not fr_w.winfo_exists(): continue
            state = "normal" if enabled else "disabled"
            fg    = col if enabled else C["fg3"]
            fr_w.config(cursor="hand2" if enabled else "")
            if lbl_w and lbl_w.winfo_exists():
                lbl_w.config(state=state, fg=fg)

    def _c_run(self):
        a = self.vc_a.get().strip(); b = self.vc_b.get().strip()
        if not os.path.isfile(a):
            messagebox.showerror("", T("compare.err_csv_a")); return
        _ok, _msg = _validate_csv(a)
        if not _ok:
            messagebox.showerror(T("editor.save_error_title"), f"{T('import.csv_invalid')}\n\n{_msg}"); return
        if not os.path.isfile(b):
            messagebox.showerror("", T("compare.err_csv_b")); return
        _ok, _msg = _validate_csv(b)
        if not _ok:
            messagebox.showerror(T("editor.save_error_title"), f"{T('import.csv_invalid')}\n\n{_msg}"); return
        self.vc_status.set(T("compare.status_compare")); self.update_idletasks()
        _slog("COMPARE", f"{os.path.basename(a)} ↔ {os.path.basename(b)}")
        # Sempre "all" para guardar o dataset completo — filtro aplicado por _c_get_filtered
        data, st = compare_csvs(a, b, "all")
        self._cmp_data = data
        self.vc_search.set("")
        self.vc_mode.set("all")  # reset ao radiobutton default
        self._c_populate(data)
        self._c_set_filter_enabled(True)
        self.vc_status.set(T("compare.status_result",
            a=st["only_a"], b=st["only_b"], d=st["different"], t=len(data)))

    def _c_populate(self, data):
        for i in self.ctree.get_children(): self.ctree.delete(i)
        ta  = T("compare.tag_only_a")
        tb2 = T("compare.tag_only_b")
        td  = T("compare.tag_diff")
        tm  = {ta: "only_a", tb2: "only_b", td: "different"}
        for i, (sit, key, a, b) in enumerate(data):
            tags = (tm.get(sit, "different"),) + (("even",) if i % 2 == 0 else ())
            self.ctree.insert("", "end", values=(key, a, b), tags=tags)

    def _c_get_filtered(self):
        """Retorna _cmp_data filtrado por vc_mode e vc_search.
        Usado por _c_filter (tabela) e _c_export (exportar).
        """
        q    = self.vc_search.get().lower().strip()
        mode = self.vc_mode.get()
        tag_map = {
            "missing_in_b": T("compare.tag_only_a"),
            "missing_in_a": T("compare.tag_only_b"),
            "different":    T("compare.tag_diff"),
        }
        return [(s, k, a, b) for s, k, a, b in self._cmp_data
                if (mode == "all" or s == tag_map.get(mode, ""))
                and (not q or any(q in x.lower() for x in (s, k, a, b)))]

    def _c_filter(self):
        f = self._c_get_filtered()
        self._c_populate(f)
        self.vc_status.set(T("compare.status_filter",
            q=self.vc_search.get().lower().strip(), v=len(f), t=len(self._cmp_data)))

    def _c_on_select(self, _):
        if self._cmp_inline_entry and self._cmp_inline_entry.winfo_exists():
            self._cmp_inline_entry.destroy()

    def _c_copy_key(self):
        sel = self.ctree.selection()
        if not sel: return
        self.clipboard_clear()
        self.clipboard_append(self.ctree.item(sel[0], "values")[0])
    def _c_export(self):
        if not self._cmp_data:
            messagebox.showwarning("", T("compare.export_warn")); return
        data = self._c_get_filtered()
        if not data:
            messagebox.showwarning("", T("compare.export_warn")); return
        out = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile="comparacao.csv",
            filetypes=[("CSV", "*.csv"), ("Todos", "*.*")])
        if not out: return
        with open(out, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["key", "source", "target"])
            w.writeheader()
            for sit, key, a, b in data:
                w.writerow({"key": key, "source": a, "target": b})
        messagebox.showinfo("", T("compare.export_done", n=len(data)))

    # ════════════════════════════════════════════════════════════════════
    # TAB 3 — EDITOR CSV
    # ════════════════════════════════════════════════════════════════════
    def _build_editor(self, parent):
        parent.configure(style="TFrame")
        self._ed_path      = None
        self._ed_path_var  = tk.StringVar()
        self._ed_cmp_path  = tk.StringVar()
        self._ref_path_var = tk.StringVar()
        self._ref_sync     = tk.BooleanVar(value=True)
        self._sync_master  = tk.StringVar(value="editor")  # tabela que conduz a sincronização
        self._ref_right_pane = None
        self._ref_tree     = None
        self._sync_lr = False  # direita → esquerda (ref → editor)
        self._sync_rl = False  # esquerda → direita (editor → ref)
        self._syncing = False  # guarda única da sincronização editor↔referência
        self._settings_win = None   # previne múltiplas janelas de Definições
        self._info_win     = None   # previne múltiplas janelas de Info
        self._ref_all_iids = []
        self._ed_rows      = []
        self._ed_modified  = {}
        self._ed_col_key   = "key"
        self._ed_col_src   = "source"
        self._ed_col_tgt   = "target"
        self._ed_all_iids  = []
        self._ed_sel_iid   = None

        # PanedWindow raiz — esquerda = editor completo, direita = referência (opcional)
        self._pw = tk.PanedWindow(parent, orient="horizontal",
                                   bg=C["bg4"], sashwidth=5,
                                   sashrelief="flat", bd=0)

        # PanedWindow (hotkeys movidas para dentro de _ed_left_pane)
        self._pw.pack(fill="both", expand=True)
        self._ed_left_pane = tk.Frame(self._pw, bg=C["bg"])
        self._pw.add(self._ed_left_pane, stretch="always", minsize=300)
        self._ref_right_pane = None

        # Imagens transparentes para altura variável por row (PhotoImage hack)
        self._row_imgs = {}
        for n in range(1, 11):
            img = tk.PhotoImage(width=1, height=28 * n)
            self._row_imgs[n] = img
            # tags configuradas depois de criar etree

        # ── File cards ─────────────────────────────────────────────────
        top = tk.Frame(self._ed_left_pane, bg=C["bg"]); top.pack(fill="x", padx=0, pady=(6, 0))

        self._ed_insert_at_ref = tk.BooleanVar(value=False)
        self._ed_insert_at_ref.trace_add("write", lambda *_: self._ed_reorder_by_ref())

        # Card 1 — CSV carregado
        fr1 = tk.Frame(top, bg=C["bg2"]); fr1.pack(fill="x", pady=(0, 4))
        fr1.columnconfigure(2, weight=1)
        tk.Frame(fr1, bg=C["accent"], width=4).grid(row=0, column=0, rowspan=2, sticky="ns")
        tk.Label(fr1, text="📂", font=("Segoe UI", 13), bg=C["bg2"], fg=C["accent"]).grid(
            row=0, column=1, padx=(10, 6), pady=(8, 0), sticky="w")
        tk.Label(fr1, text=T("editor.card_csv_label"), font=("Segoe UI", 9, "bold"),
                 bg=C["bg2"], fg=C["accent"]).grid(row=0, column=2, columnspan=2, sticky="w", pady=(8, 0))
        tk.Entry(fr1, textvariable=self._ed_path_var, font=("Consolas", 9),
                 bg=C["bg3"], fg=C["fg"], insertbackground=C["fg"], relief="flat", bd=3).grid(
            row=1, column=1, columnspan=2, sticky="ew", padx=(10, 4), pady=(2, 8))
        _b = mkbtn_c(fr1, T("editor.open_btn"), self._ed_open, C["accent"], px=8); _b.grid(row=1, column=3, padx=(0, 4), pady=(2, 8)); self._reg(_b, T("editor.open_btn")); self._reg_transp_btn(_b, C["accent"])
        self._btn_x_csv = mkbtn_c(fr1, "✕", self._ed_clear_csv, C["red"], px=6)
        self._btn_x_csv.grid(row=1, column=4, padx=(0, 8), pady=(2, 8), sticky="ns"); self._reg_transp_btn(self._btn_x_csv, C["red"])
        # Card 2 — CSV de comparação + botão X para limpar
        self._ed_cmp_added_keys = set()
        fr2 = tk.Frame(top, bg=C["bg2"]); fr2.pack(fill="x", pady=(0, 4))
        fr2.columnconfigure(2, weight=1)
        tk.Frame(fr2, bg=C["blue"], width=4).grid(row=0, column=0, rowspan=2, sticky="ns")
        tk.Label(fr2, text="🔍", font=("Segoe UI", 13), bg=C["bg2"], fg=C["blue"]).grid(
            row=0, column=1, padx=(10, 6), pady=(8, 0), sticky="w")
        _hdr2 = tk.Frame(fr2, bg=C["bg2"]); _hdr2.grid(row=0, column=2, columnspan=2, sticky="ew", pady=(8,0))
        _hdr2.columnconfigure(1, weight=1)  # col1 expande — checkbox mantém margem direita
        tk.Label(_hdr2, text=T("editor.card_cmp_label"), font=("Segoe UI", 9, "bold"),
                 bg=C["bg2"], fg=C["blue"]).grid(row=0, column=0, sticky="w")
        self._ref_pos_cb = tk.Checkbutton(
            _hdr2, text=T("editor.insert_at_ref"),
            variable=self._ed_insert_at_ref,
            indicatoron=0, font=("Segoe UI", 10, "bold"),
            bg=C["bg2"], fg=C["fg3"],
            selectcolor=C["accent"],
            activebackground=C["accent"], activeforeground=C["bg"],
            disabledforeground=C["fg3"],
            cursor="hand2", state="disabled",
            relief="flat", bd=0, padx=12, pady=4)
        self._ref_pos_cb.grid(row=0, column=1, sticky="e", padx=(0, 90))
        _cb_orig = str(self._ref_pos_cb.cget("bg"))
        self._reg_transp([self._ref_pos_cb, _hdr2], _cb_orig)
        self._reg_cb(self._ref_pos_cb, T("editor.insert_at_ref"))
        add_tip(self._ref_pos_cb, T("editor.insert_at_ref"), triggers=[_hdr2])
        def _upd_pos_color(*_):
            if self._ref_pos_cb.cget("state") == "disabled":
                self._ref_pos_cb.config(bg=C["bg2"], fg=C["fg3"], selectcolor=C["bg2"]); return
            checked = self._ed_insert_at_ref.get()
            _transp = self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY
            if _transp:
                self._ref_pos_cb.config(
                    bg=C["bg2"], activebackground=C["bg2"],
                    selectcolor=C["bg2"],
                    fg=_lighten(C["accent"]) if checked else C["fg3"])
            else:
                self._ref_pos_cb.config(
                    bg=C["accent"] if checked else C["bg2"],
                    fg=C["bg"]     if checked else C["fg3"],
                    selectcolor=C["accent"], activebackground=C["accent"])
        self._ed_insert_at_ref.trace_add("write", _upd_pos_color)
        r2 = tk.Frame(fr2, bg=C["bg2"])
        r2.grid(row=1, column=1, columnspan=3, sticky="ew", padx=(10, 8), pady=(2, 8))
        r2.columnconfigure(0, weight=1)
        tk.Entry(r2, textvariable=self._ed_cmp_path, font=("Consolas", 9),
                 bg=C["bg3"], fg=C["fg"], insertbackground=C["fg"],
                 relief="flat", bd=3).grid(row=0, column=0, sticky="ew")
        self._btn_import_cmp = mkbtn_c(r2, T("compare.import_editor_btn"), self._c_import_to_editor, C["blue"], px=8)
        self._btn_import_cmp.grid(row=0, column=1, padx=(6, 0), sticky="ns"); self._reg(self._btn_import_cmp, T("compare.import_editor_btn")); self._reg_transp_btn(self._btn_import_cmp, C["blue"])
        self._btn_x_cmp = mkbtn_c(r2, "✕", self._ed_clear_cmp, C["red"], px=6)
        self._btn_x_cmp.grid(row=0, column=2, padx=(4, 0), sticky="ns"); self._reg_transp_btn(self._btn_x_cmp, C["red"])

        # Ref card
        ref_fr = tk.Frame(top, bg=C["bg2"]); ref_fr.pack(fill="x", pady=(0, 4))
        ref_fr.columnconfigure(2, weight=1)
        tk.Frame(ref_fr, bg=C["green"], width=4).grid(row=0, column=0, rowspan=2, sticky="ns")
        tk.Label(ref_fr, text="📋", font=("Segoe UI", 13), bg=C["bg2"], fg=C["green"]).grid(
            row=0, column=1, padx=(10, 6), pady=(8, 0), sticky="w")
        tk.Label(ref_fr, text=T("editor.card_ref_label"),
                 font=("Segoe UI", 9, "bold"), bg=C["bg2"], fg=C["green"]).grid(
            row=0, column=2, columnspan=2, sticky="w", pady=(8, 0))
        ref_r2 = tk.Frame(ref_fr, bg=C["bg2"])
        ref_r2.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(10, 4), pady=(2, 8))
        ref_r2.columnconfigure(0, weight=1)
        tk.Entry(ref_r2, textvariable=self._ref_path_var, font=("Consolas", 9),
                 bg=C["bg3"], fg=C["fg"], insertbackground=C["fg"],
                 relief="flat", bd=3).grid(row=0, column=0, sticky="ew")
        self._btn_open_ref = mkbtn_c(ref_r2, T("import.open_csv"), self._ref_open, C["green"], px=8)
        self._btn_open_ref.grid(row=0, column=1, padx=(6, 0), sticky="ns"); self._reg(self._btn_open_ref, T("import.open_csv")); self._reg_transp_btn(self._btn_open_ref, C["green"])
        self._btn_x_ref = mkbtn_c(ref_r2, "✕", self._clear_ref, C["red"], px=6)
        self._btn_x_ref.grid(row=0, column=2, padx=(4, 0), sticky="ns"); self._reg_transp_btn(self._btn_x_ref, C["red"])

        self._ed_fmode = tk.StringVar(value="all")
        self._ed_tbr_divider = None
        self._ed_search   = tk.StringVar()
        self._search_dlg  = None
        self._replace_dlg = None
        self._ed_search.trace_add("write", lambda *_: self._ed_filter())
        self._ed_status = tk.StringVar(value=T("editor.status_init"))

        # Edit panel — created but NOT packed yet (packed after hk_ed)
        ep = tk.Frame(self._ed_left_pane, bg=C["bg2"])
        self._ed_key_var = tk.StringVar()  # criado aqui para ser usado no key strip abaixo

        # Hotkeys bar — packed FIRST so it goes to absolute bottom
        _ed_shortcuts = [
            ("↑ ↓",        "editor.hk_navigate",  C["fg"]),
            ("2× Click",   "editor.hk_edit",       C["cyan"]),
            ("Enter",      "editor.hk_confirm",    C["green"]),
            ("Esc",        "editor.hk_cancel",     C["red"]),
            ("Tab",        "editor.hk_next_col",   C["fg"]),
            ("Ctrl + Z",   "editor.hk_undo",       C["orange"]),
            ("Ctrl + C",   "editor.hk_copy_key",   C["accent"]),
            ("Ctrl + T",   "editor.hk_src_to_tgt", C["yellow"]),
            ("Ctrl + V",   "editor.hk_paste",      C["fg"]),
        ]
        ep.pack(side="bottom", fill="x")   # ep sits ABOVE hotkeys
        hk_ed = tk.Frame(self._ed_left_pane, bg=C["bg3"])
        hk_ed.pack(side="bottom", fill="x")
        # ── Cabeçalho colapsável dos hotkeys ──
        _hk_ed_open = [self._s.get("hk_ed_open", "1") == "1"]
        _hk_hdr = tk.Frame(hk_ed, bg=C["bg3"], cursor="hand2")
        _hk_hdr.pack(fill="x")
        _hk_arrow = tk.Label(_hk_hdr, text="▾" if _hk_ed_open[0] else "▸",
                             font=("Segoe UI", 9, "bold"), bg=C["bg3"], fg=C["fg3"])
        _hk_arrow.pack(side="left", padx=(8, 4), pady=2)
        tk.Label(_hk_hdr, text="Hotkeys Info",
                 font=("Segoe UI", 8), bg=C["bg3"], fg=C["fg3"]).pack(side="left")
        hk_body = tk.Frame(hk_ed, bg=C["bg3"], padx=12, pady=6)
        if _hk_ed_open[0]:
            hk_body.pack(fill="x")
        _hk_cols = 3; _hk_rpc = -(-len(_ed_shortcuts) // _hk_cols)
        for _ci in range(_hk_cols):
            _cf = tk.Frame(hk_body, bg=C["bg3"])
            _cf.pack(side="left", fill="x", expand=True,
                     padx=(0 if _ci == 0 else 12, 0))
            for _ri in range(_hk_rpc):
                _idx = _ci * _hk_rpc + _ri
                if _idx >= len(_ed_shortcuts): break
                _key, _tkey, _col = _ed_shortcuts[_idx]
                _rf = tk.Frame(_cf, bg=C["bg3"]); _rf.pack(fill="x", pady=1)
                tk.Label(_rf, text=_key, font=("Consolas", 9, "bold"),
                         bg=_tint(_col), fg=_col,
                         padx=6, pady=1, width=10, anchor="center").pack(side="left")
                tk.Label(_rf, text=T(_tkey), font=("Segoe UI", 9),
                         bg=C["bg3"], fg=C["fg3"],
                         padx=8, anchor="w").pack(side="left", fill="x")
        def _toggle_hk(_=None):
            if _hk_ed_open[0]: hk_body.pack_forget(); _hk_arrow.config(text="▸")
            else:              hk_body.pack(fill="x"); _hk_arrow.config(text="▾")
            _hk_ed_open[0] = not _hk_ed_open[0]
            self._s["hk_ed_open"] = "1" if _hk_ed_open[0] else "0"
            save_settings(self._s)
        _hk_hdr.bind("<Button-1>", _toggle_hk)
        _hk_arrow.bind("<Button-1>", _toggle_hk)

        # Barra de Key — posicionada entre hotkeys e tabela (mostra a key seleccionada)
        ks = tk.Frame(self._ed_left_pane, bg=C["bg2"])
        ks.pack(side="bottom", fill="x")
        tk.Frame(ks, bg=C["accent"], height=2).pack(fill="x")
        ks_row = tk.Frame(ks, bg=C["bg2"], padx=10, pady=4); ks_row.pack(fill="x")
        tk.Label(ks_row, text=T("editor.key_label"), font=("Segoe UI", 9, "bold"),
                 bg=C["bg2"], fg=C["fg3"]).pack(side="left")
        tk.Entry(ks_row, textvariable=self._ed_key_var, font=("Consolas", 9),
                 bg=C["bg2"], fg=C["accent"], relief="flat", bd=0,
                 state="readonly", readonlybackground=C["bg2"]).pack(
                     side="left", fill="x", expand=True, padx=(6, 0))

        # Treeview — dentro de um frame titulado "CSV carregado"
        etbl = tk.Frame(self._ed_left_pane, bg=C["bg2"])
        etbl.pack(fill="both", expand=True)
        tk.Frame(etbl, bg=C["accent"], height=2).pack(fill="x")
        etbl_hdr = tk.Frame(etbl, bg=C["bg2"]); etbl_hdr.pack(fill="x")
        tk.Label(etbl_hdr, text="📂", font=("Segoe UI", 13),
                 bg=C["bg2"], fg=C["accent"]).pack(side="left", padx=(8,4), pady=3)
        tk.Label(etbl_hdr, text=T("editor.table_csv_title"), font=("Segoe UI", 9, "bold"),
                 bg=C["bg2"], fg=C["accent"]).pack(side="left", pady=3)
        # ── Grupo de barras (toolbar + status) — dentro do frame CSV carregado ──
        tk.Frame(etbl, bg=C["bg3"], height=1).pack(fill="x")
        tbr = tk.Frame(etbl, bg=C["bg2"], pady=5); tbr.pack(fill="x", padx=6)
        self._ed_tbr = tbr
        # Botões inicialmente disabled — _ed_update_btn_states activa quando necessário
        self._ed_btn_save_as  = mkbtn_c(tbr, T("editor.save_as_btn"), self._ed_save_as, C["blue"], px=10); self._ed_btn_save_as.pack(side="left", padx=(0, 3)); self._reg(self._ed_btn_save_as, T("editor.save_as_btn")); self._reg_transp_btn(self._ed_btn_save_as, C["blue"])
        tk.Frame(tbr, bg=C["bg4"], width=1).pack(side="left", fill="y", padx=8, pady=2)
        self._ed_btn_undo     = mkbtn_c(tbr, T("editor.reset_row_tbar"), self._ed_reset_row, C["orange"], px=10); self._ed_btn_undo.pack(side="left", padx=3); self._reg(self._ed_btn_undo, T("editor.reset_row_tbar")); self._reg_transp_btn(self._ed_btn_undo, C["orange"])
        self._ed_btn_undo_all = mkbtn_c(tbr, T("editor.reset_all_btn"),  self._ed_reset_all, C["red"],    px=10); self._ed_btn_undo_all.pack(side="left", padx=3); self._reg(self._ed_btn_undo_all, T("editor.reset_all_btn")); self._reg_transp_btn(self._ed_btn_undo_all, C["red"])
        self.after(50, self._ed_update_btn_states)  # estado inicial: tudo disabled
        tk.Frame(tbr, bg=C["bg4"], width=1).pack(side="left", fill="y", padx=8, pady=2)
        self._ed_btn_exp_mod = mkbtn_c(tbr, T("editor.export_mod_btn"), self._ed_export_modified, C["yellow"], px=10); self._ed_btn_exp_mod.pack(side="left", padx=3); self._reg(self._ed_btn_exp_mod, T("editor.export_mod_btn")); self._reg_transp_btn(self._ed_btn_exp_mod, C["yellow"])
        self._ed_btn_exp_sel = mkbtn_c(tbr, T("editor.export_sel_btn"), self._ed_export_selected,  C["green"],  px=10); self._ed_btn_exp_sel.pack(side="left", padx=3); self._reg(self._ed_btn_exp_sel, T("editor.export_sel_btn")); self._reg_transp_btn(self._ed_btn_exp_sel, C["green"])
        _d_fix = tk.Frame(tbr, bg=C["bg4"], width=1); _d_fix.pack(side="left", fill="y", padx=8, pady=2)
        self._ed_reorder_fixed_div = _d_fix
        self._ed_reorder_fixed_btn = _b
        # Barra de status — dentro do grupo de barras
        sb = tk.Frame(etbl, bg=C["bg2"]); sb.pack(fill="x")
        tk.Frame(sb, bg=C["bg3"], height=1).pack(fill="x")
        sb = tk.Frame(etbl, bg=C["bg2"]); sb.pack(fill="x")
        self._ed_sb = sb
        tk.Label(sb, textvariable=self._ed_status,
                 font=("Segoe UI", 9), bg=C["bg2"],
                 fg=C["fg3"], anchor="e", padx=10, pady=4).pack(side="right")
        self._ed_setup_toolbar_extras(_ICONS_ONLY)

        tf = tk.Frame(etbl, bg=C["bg"]); tf.pack(fill="both", expand=True)
        self.etree = ttk.Treeview(
            tf, columns=("i", "key", "src", "tgt"),
            show="headings", style="ED.Treeview", selectmode="extended")
        for col, tkey, w, anc, stretch in [
            ("i",   "editor.col_num",    52,  "center", False),
            ("key", "editor.col_key",   300,  "w",      True),
            ("src", "editor.col_source",310,  "w",      True),
            ("tgt", "editor.col_target",310,  "w",      True),
        ]:
            self.etree.heading(col, text=T(tkey), anchor=anc)
            self.etree.column(col, width=w,
                              minwidth=40 if col == "i" else 80,
                              stretch=stretch, anchor=anc)
        self.etree.tag_configure("modified",   foreground=C["yellow"], background="#2a2a18")
        self.etree.tag_configure("empty",      foreground=C["red"],    background="#2a1818")
        self.etree.tag_configure("cmp_new",    foreground=C["cyan"],   background="#0a1e20")
        self.etree.tag_configure("even",       background=C["bg_row"])
        self.etree.tag_configure("normal",     foreground=C["fg"])
        # Configura imagens de altura por linha
        for n, img in self._row_imgs.items():
            self.etree.tag_configure(f"lines_{n}", image=img)
        vsb = ttk.Scrollbar(tf, orient="vertical",   command=self.etree.yview)
        hsb = ttk.Scrollbar(tf, orient="horizontal",  command=self.etree.xview)
        self.etree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.etree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tf.columnconfigure(0, weight=1); tf.rowconfigure(0, weight=1)

        # Edit panel contents (Key row removido — está no key strip acima dos hotkeys)
        tk.Frame(ep, bg=C["accent"], height=2).pack(fill="x")


        # Bindings
        self.etree.bind("<Double-1>",         self._ed_on_double)
        self.etree.bind("<<TreeviewSelect>>",  self._ed_on_select)
        self.etree.bind("<Escape>",            lambda _: self._ed_inline_cancel())
        self.etree.bind("<Up>",                self._ed_nav_up)
        self.etree.bind("<Down>",              self._ed_nav_down)
        self.etree.bind("<Button-3>",          self._ed_ctx)
        self.bind_all("<Control-z>",           lambda _: self._ed_reset_row())
        self.etree.bind("<Control-c>",         self._ed_ctrl_c)
        self.etree.bind("<Control-t>",         self._ed_ctrl_t)
        self._inline_entry = None

        # Context menu
        self._ctx = tk.Menu(self, tearoff=0,
                            bg=C["bg3"], fg=C["fg"],
                            activebackground=C["bg4"],
                            activeforeground=C["accent"],
                            font=("Segoe UI", 10), bd=0, relief="flat")
        self._ctx.add_command(label=T("editor.ctx_copy_key"),  command=self._ed_copy_key)
        self._ctx.add_command(label=T("editor.ctx_copy_src"),  command=lambda: self._ed_copy_col("source"))
        self._ctx.add_command(label=T("editor.ctx_copy_tgt"),  command=lambda: self._ed_copy_col("target"))
        self._ctx.add_separator()
        self._ctx.add_command(label=T("editor.ctx_reset_row"), command=self._ed_reset_row)
        self._ctx.add_command(label=T("editor.ctx_clear_src"), command=lambda: self._ed_clear_col("source"))
        self._ctx.add_command(label=T("editor.ctx_clear_tgt"), command=lambda: self._ed_clear_col("target"))
        self._ctx.add_separator()
        self._ctx.add_command(label=T("ctx.list_options"), command=lambda: self._show_list_options("editor"))

    # ── Reference CSV ──────────────────────────────────────────────────
    def _ref_open(self):
        p = filedialog.askopenfilename(
            filetypes=[("CSV", "*.csv"), ("Todos", "*.*")])
        if p: self._ref_load(p)

    def _ref_load(self, path):
        self._clear_ref(destroy_only=True)
        rows = []
        for enc in ["utf-8-sig", "utf-8", "cp1252", "latin-1"]:
            try:
                with open(path, encoding=enc, newline="") as f:
                    rows = list(csv.DictReader(f)); break
            except UnicodeDecodeError: continue
        if not rows: messagebox.showerror("", T("editor.err_open")); return
        cm = {c.lower().strip(): c for c in rows[0].keys()}
        self._ref_col_key = cm.get("key", "key")
        self._ref_col_src = cm.get("source", "source")
        self._ref_col_tgt = cm.get("target", "target")
        self._ref_rows = rows
        self._ref_path_var.set(path)
        if hasattr(self, "_ref_pos_cb"):
            checked = self._ed_insert_at_ref.get()
            self._ref_pos_cb.config(
                state="normal",
                bg=C["accent"] if checked else C["bg2"],
                fg=C["bg"]     if checked else C["fg3"])
        # Build right pane
        self._ref_right_pane = tk.Frame(self._pw, bg=C["bg"])
        self._pw.add(self._ref_right_pane, stretch="always", minsize=200)
        self._ref_build_pane()
        self._ref_pop_all()
        self.after(80, self._center_sash)
        self.after(100, self._ed_update_btn_states)

    def _center_sash(self):
        w = self._pw.winfo_width()
        if w > 10:
            self._pw.sash_place(0, w // 2, 0)

    def _ref_build_pane(self):
        p = self._ref_right_pane
        # Top padding to align with cards below the toolbar on the left
        tk.Frame(p, bg=C["bg"], height=6).pack(fill="x")
        # Header with title + sync toggle
        hdr = tk.Frame(p, bg=C["bg2"]); hdr.pack(fill="x")
        tk.Frame(hdr, bg=C["green"], height=2).pack(fill="x")
        hdr_inn = tk.Frame(hdr, bg=C["bg2"], padx=8, pady=5); hdr_inn.pack(fill="x")
        tk.Label(hdr_inn, text="📋", font=("Segoe UI", 13),
                 bg=C["bg2"], fg=C["green"]).pack(side="left", padx=(0, 6))
        tk.Label(hdr_inn, text=T("editor.ref_panel_title"),
                 font=("Segoe UI", 9, "bold"), bg=C["bg2"], fg=C["green"]).pack(side="left")
        # Search bar — button opens non-modal dialog (same system as editor)
        self._ref_search_var = tk.StringVar()
        self._ref_search_var.trace_add("write", lambda *_: self._ref_filter())
        self._ref_search_dlg = None
        # Barra de pesquisa/sincronização — aspecto idêntico ao botão Procurar
        sb = tk.Frame(p, bg=C["bg2"]); sb.pack(fill="x")
        tk.Frame(sb, bg=C["bg3"], height=1).pack(fill="x")
        sb_inn = tk.Frame(sb, bg=C["bg2"], pady=6); sb_inn.pack(fill="x", padx=6)
        _b = mkbtn_c(sb_inn, T("editor.search_btn"), self._ref_open_search, C["green"], px=8); _b.pack(side="left", padx=(0, 4)); self._reg(_b, T("editor.search_btn")); self._reg_transp_btn(_b, C["green"])
        tk.Frame(sb_inn, bg=C["bg4"], width=1).pack(side="left", fill="y", padx=6, pady=3)
        # Sincronizar — toggle com aspecto mkbtn_c
        _stint = _tint(C["blue"])
        _sync_fr = tk.Frame(sb_inn, bg=C["bg2"], cursor="hand2")
        _sync_fr.pack(side="left", padx=2)
        _sync_lbl = tk.Label(_sync_fr, text=f"  {T('editor.ref_sync_label')}  ",
                             font=("Segoe UI", 10), bg=C["bg2"], fg=C["fg3"], padx=8)
        _sync_lbl.pack(fill="both", expand=True)
        def _upd_sync(*_):
            sel = self._ref_sync.get()
            _transp = self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY
            if _transp:
                _sync_fr.config(bg=C["bg2"])
                _sync_lbl.config(bg=C["bg2"], fg=C["blue"] if sel else C["fg3"])
            else:
                _sync_fr.config(bg=_stint if sel else C["bg2"])
                _sync_lbl.config(bg=_stint if sel else C["bg2"], fg=C["blue"] if sel else C["fg3"])
        def _click_sync(_=None):
            self._ref_sync.set(not self._ref_sync.get())
        self._ref_sync.trace_add("write", _upd_sync)
        self._reg_lbl(_sync_lbl, T("editor.ref_sync_label"))
        add_tip(_sync_lbl, T("editor.ref_sync_label"), triggers=[_sync_fr, _sync_lbl])
        for _rw in (_sync_fr, _sync_lbl):
            _rw.bind("<Button-1>", _click_sync)
            _rw.bind("<Enter>", lambda _, f=_sync_fr, l=_sync_lbl: (
                f.config(bg=C["blue"] if self._ref_sync.get() else C["bg4"]),
                l.config(bg=C["blue"] if self._ref_sync.get() else C["bg4"],
                         fg=C["bg"] if self._ref_sync.get() else C["fg"])), add=True)
            _rw.bind("<Leave>", lambda *_: _upd_sync(), add=True)
        _upd_sync()
        # Modo Transparente — sync toggle
        self._reg_transp([_sync_fr, _sync_lbl], _stint)
        def _sync_t_enter(_):
            if self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY:
                _sync_fr.config(bg=C["bg2"])
                _sync_lbl.config(bg=C["bg2"], fg=_lighten(C["blue"]))
        def _sync_t_leave(_):
            if self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY:
                sel = self._ref_sync.get()
                _sync_fr.config(bg=C["bg2"])
                _sync_lbl.config(bg=C["bg2"], fg=C["blue"] if sel else C["fg3"])
        for _rw in (_sync_fr, _sync_lbl):
            _rw.bind("<Enter>", _sync_t_enter, add=True)
            _rw.bind("<Leave>", _sync_t_leave, add=True)
        tk.Frame(sb_inn, bg=C["bg4"], width=1).pack(side="left", fill="y", padx=6, pady=3)
        # Direcção — botões custom com guard de sync (mesma cor, sem efeito quando desactivados)
        _dir_col = C["accent"]   # ambos usam a mesma cor
        def _make_dir_btn(label_key, value):
            fr = tk.Frame(sb_inn, bg=C["bg3"], cursor="")
            lbl = tk.Label(fr, text=f"  {T(label_key)}  ",
                           font=("Segoe UI", 10, "bold"),
                           bg=C["bg3"], fg=C["fg3"], padx=7)
            lbl.pack(fill="both", expand=True)
            self._reg_lbl(lbl, T(label_key))
            add_tip(lbl, T(label_key), triggers=[fr, lbl])
            self._reg_transp([fr, lbl], _tint(_dir_col))
            def _sel(*_):
                if not self._ref_sync.get(): return
                self._sync_master.set(value)
            def _enter(*_):
                if not self._ref_sync.get(): return
                _transp = self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY
                if self._sync_master.get() != value:
                    if _transp: fr.config(bg=C["bg2"]); lbl.config(bg=C["bg2"], fg=_lighten(_dir_col))
                    else:       fr.config(bg=_dir_col); lbl.config(bg=_dir_col, fg=C["bg"])
            def _leave(*_):
                if not self._ref_sync.get(): return
                _transp = self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY
                sel = self._sync_master.get() == value
                if _transp:
                    fr.config(bg=C["bg2"]); lbl.config(bg=C["bg2"], fg=_dir_col if sel else C["fg3"])
                else:
                    bg = _dir_col if sel else _tint(_dir_col)
                    fgc = C["bg"] if sel else _dir_col
                    fr.config(bg=bg); lbl.config(bg=bg, fg=fgc)
            for w in (fr, lbl):
                w.bind("<Button-1>", _sel)
                w.bind("<Enter>",    _enter, add=True)
                w.bind("<Leave>",    _leave, add=True)
            return fr
        _rad_ed  = _make_dir_btn("editor.sync_dir_editor", "editor")
        _rad_ed.pack(side="left", padx=2, pady=3)
        _rad_ref = _make_dir_btn("editor.sync_dir_ref", "ref")
        _rad_ref.pack(side="left", padx=2, pady=3)
        def _upd_radios(*_):
            enabled = self._ref_sync.get()
            _transp = self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY
            for _rf, _val in [(_rad_ed, "editor"), (_rad_ref, "ref")]:
                if enabled:
                    sel = self._sync_master.get() == _val
                    if _transp:
                        _bg = C["bg2"]
                        _fg = _dir_col if sel else C["fg3"]
                    else:
                        _bg = _dir_col if sel else _tint(_dir_col)
                        _fg = C["bg"] if sel else _dir_col
                    _rf.config(cursor="hand2", bg=_bg)
                    for _c in _rf.winfo_children(): _c.config(cursor="hand2", bg=_bg, fg=_fg)
                else:
                    _transp2 = self._s.get("no_btn_bg","false")=="true" and _ICONS_ONLY
                    _rbg = C["bg2"] if _transp2 else C["bg3"]
                    _rf.config(cursor="", bg=_rbg)
                    for _c in _rf.winfo_children(): _c.config(cursor="", bg=_rbg, fg=C["fg3"])
        self._ref_sync.trace_add("write", _upd_radios)
        self._sync_master.trace_add("write", lambda *_: _upd_radios())
        _upd_radios()
        # Treeview
        tf = tk.Frame(p, bg=C["bg"]); tf.pack(fill="both", expand=True)
        self._ref_tree = ttk.Treeview(
            tf, columns=("i", "key", "src", "tgt"),
            show="headings", style="REF.Treeview", selectmode="browse")
        for col, tkey, w, anc, stretch in [
            ("i",   "editor.col_num",    45,  "center", False),
            ("key", "editor.col_key",   220,  "w",      True),
            ("src", "editor.col_source",200,  "w",      True),
            ("tgt", "editor.col_target",200,  "w",      True),
        ]:
            self._ref_tree.heading(col, text=T(tkey), anchor=anc)
            self._ref_tree.column(col, width=w, minwidth=30, stretch=stretch, anchor=anc)
        self._ref_tree.tag_configure("even",    background=C["bg_row"])
        self._ref_tree.tag_configure("normal",  foreground=C["fg"])
        for n, img in self._row_imgs.items():
            self._ref_tree.tag_configure(f"lines_{n}", image=img)
        vsb = ttk.Scrollbar(tf, orient="vertical",   command=self._ref_tree.yview)
        hsb = ttk.Scrollbar(tf, orient="horizontal",  command=self._ref_tree.xview)
        self._ref_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self._ref_tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tf.columnconfigure(0, weight=1); tf.rowconfigure(0, weight=1)
        self._ref_tree.bind("<Double-1>",          self._ref_on_double)
        self._ref_tree.bind("<Button-3>",          self._ref_ctx)
        self._ref_tree.bind("<<TreeviewSelect>>",  self._ref_sync_to_editor)
        # Right-click menu
        self._ref_ctx_menu = tk.Menu(self, tearoff=0,
            bg=C["bg3"], fg=C["fg"], activebackground=C["bg4"],
            activeforeground=C["accent"], font=("Segoe UI", 10))
        self._ref_ctx_menu.add_command(label=T("editor.ctx_copy_key"),
            command=lambda: self._ref_copy_col(1))
        self._ref_ctx_menu.add_command(label=T("editor.ctx_copy_src"),
            command=lambda: self._ref_copy_col(2))
        self._ref_ctx_menu.add_command(label=T("editor.ctx_copy_tgt"),
            command=lambda: self._ref_copy_col(3))
        self._ref_ctx_menu.add_separator()
        self._ref_ctx_menu.add_command(label=T("ctx.list_options"),
            command=lambda: self._show_list_options("ref"))

    def _ref_pop_all(self, rows=None):
        if not self._ref_tree: return
        if not hasattr(self, '_ref_col_key'): return  # Ensure columns are set
        for i in self._ref_tree.get_children(): self._ref_tree.delete(i)
        self._ref_all_iids = []
        src_col = self._ref_col_src; tgt_col = self._ref_col_tgt
        key_col = self._ref_col_key
        data = rows if rows is not None else self._ref_rows
        for idx, row in enumerate(data, 1):
            key = str(row.get(key_col, "") or "")
            src = str(row.get(src_col, "") or "")
            tgt = str(row.get(tgt_col, "") or "")
            n = max(len(src.split('\n')), len(tgt.split('\n')), 1)
            tags = (f"lines_{min(n,10)}",) + (("even",) if idx % 2 == 0 else ("normal",))
            iid = self._ref_tree.insert("", "end",
                values=(idx, key, src, tgt), tags=tags)
            self._ref_all_iids.append(iid)

    def _ref_filter(self):
        if not self._ref_tree or not hasattr(self, "_ref_search_var"): return
        q = self._ref_search_var.get().lower().strip()
        if not q:
            self._ref_pop_all(); return
        key_col = self._ref_col_key
        src_col = self._ref_col_src; tgt_col = self._ref_col_tgt
        filtered = [r for r in self._ref_rows
                    if q in str(r.get(key_col,"")).lower()
                    or q in str(r.get(src_col,"")).lower()
                    or q in str(r.get(tgt_col,"")).lower()]
        self._ref_pop_all(filtered)

    def _ref_on_double(self, event):
        """Show readonly inline entry — select/copy only."""
        if not self._ref_tree: return
        region = self._ref_tree.identify_region(event.x, event.y)
        if region != "cell": return
        col  = self._ref_tree.identify_column(event.x)
        item = self._ref_tree.identify_row(event.y)
        if not item: return
        cidx = int(col[1:]) - 1
        if cidx == 0: return
        bbox = self._ref_tree.bbox(item, col)
        if not bbox: return
        x, y, w, h = bbox
        vals = self._ref_tree.item(item, "values")
        val  = vals[cidx] if cidx < len(vals) else ""
        e = tk.Entry(self._ref_tree, font=("Consolas", 9),
                     bg=C["bg4"], fg=C["fg"], relief="flat", bd=1,
                     selectbackground=C["accent"])
        e.place(x=x, y=y, width=w, height=h)
        e.insert(0, val); e.select_range(0, tk.END); e.focus_set()
        e.bind("<Return>",   lambda _: e.destroy())
        e.bind("<Escape>",   lambda _: e.destroy())
        e.bind("<FocusOut>", lambda _: e.destroy())
        # Block typing but allow select/copy
        e.bind("<Key>", lambda ev: "break" if ev.keysym not in
               ("Left","Right","Home","End","a","c","Control_L","Control_R") else None)

    def _ref_ctx(self, event):
        try:
            if self._ref_tree is None or not self._ref_tree.get_children(): return
            iid = self._ref_tree.identify_row(event.y)
            if iid:
                self._sync_lr = True
                self._ref_tree.selection_set(iid)
                self._sync_lr = False
                self._ref_ctx_menu.tk_popup(event.x_root, event.y_root)
        except: pass

    def _ref_copy_col(self, col_idx):
        sel = self._ref_tree.selection()
        if not sel: return
        self.clipboard_clear()
        self.clipboard_append(self._ref_tree.item(sel[0], "values")[col_idx])

    def _sync_select(self, target, iids, key, master):
        """Selecciona/scrolla em 'target' a linha cujo key coincide.
        master = tabela que desencadeou ("editor" ou "ref"); só sincroniza
        se corresponder à direcção escolhida nos radiobuttons."""
        if self._syncing: return
        if not getattr(self, '_ref_sync', None) or not self._ref_sync.get(): return
        if getattr(self, '_sync_master', None) is None: return
        if self._sync_master.get() != master: return
        if target is None or not target.winfo_exists(): return
        if not iids: return
        try:
            for iid in iids:
                vals = target.item(iid, "values")
                if len(vals) > 1 and str(vals[1]).strip() == key:
                    if target.selection() == (iid,): return  # idempotente
                    self._syncing = True
                    try:
                        target.see(iid)
                        target.selection_set(iid)
                    finally:
                        self._syncing = False
                    return
        except Exception:
            _tb.print_exc()

    def _ref_sync_to_editor(self, event=None):
        """Referência → Editor: selecciona/scrolla a linha correspondente no editor."""
        try:
            if not self._ref_tree or not self._ref_tree.winfo_exists(): return
            sel = self._ref_tree.selection()
            if not sel: return
            vals = self._ref_tree.item(sel[0], "values")
            if len(vals) < 2: return
            key = str(vals[1]).strip()
            if key:
                self._sync_select(self.etree, getattr(self, '_ed_all_iids', None),
                                  key, master="ref")
        except Exception:
            _tb.print_exc()

    def _ed_reorder_by_ref_btn(self):
        """Reordena o CSV carregado pela ordem do CSV de referência (botão manual)."""
        if not self._ed_rows:
            messagebox.showerror("", T("editor.err_no_file")); return
        if not self._ref_rows:
            messagebox.showerror("", T("editor.err_no_ref")); return
        kc = self._ed_col_key
        ref_order = {str(r.get(self._ref_col_key, "") or ""): i
                     for i, r in enumerate(self._ref_rows)}
        in_ref  = sorted([r for r in self._ed_rows if r.get(kc, "") in ref_order],
                         key=lambda r: ref_order.get(r.get(kc, ""), 999999))
        not_ref = [r for r in self._ed_rows if r.get(kc, "") not in ref_order]
        self._ed_rows = in_ref + not_ref
        self._ed_pop_all(); self._ed_upd()
        messagebox.showinfo("", T("editor.reorder_done",
                                   n=len(in_ref), r=len(not_ref)))

    def _ref_sync_to_key(self, key):
        """Editor → Referência: selecciona/scrolla a linha com 'key' na tabela de referência."""
        self._sync_select(self._ref_tree, getattr(self, '_ref_all_iids', None),
                          key, master="editor")

    def _ref_open_search(self):
        if self._ref_search_dlg and self._ref_search_dlg.winfo_exists():
            self._ref_search_dlg.lift(); self._ref_search_dlg.focus_force(); return
        dlg = tk.Toplevel(self)
        self._ref_search_dlg = dlg
        dlg.title(T("editor.search_title") + " — " + T("editor.ref_panel_title"))
        dlg.configure(bg=C["bg2"])
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.attributes("-topmost", True)
        _ico = os.path.join(ASSETS, "Data", "LocresToolsIcon.ico")
        if os.path.isfile(_ico):
            try: dlg.iconbitmap(_ico)
            except: pass
        self.update_idletasks()
        x = self.winfo_x() + (self.winfo_width()  - 400) // 2 + 30
        y = self.winfo_y() + (self.winfo_height() - 210) // 2 + 30
        dlg.geometry(f"400x210+{x}+{y}")
        tk.Frame(dlg, bg=C["green"], height=2).pack(fill="x")
        sf = tk.Frame(dlg, bg=C["bg2"]); sf.pack(fill="x", padx=14, pady=(8, 4))
        tk.Label(sf, text=T("editor.search_label"),
                 font=("Segoe UI", 9, "bold"), bg=C["bg2"], fg=C["fg3"]).pack(anchor="w")
        self._ref_sv = tk.StringVar()
        srch = tk.Entry(sf, textvariable=self._ref_sv,
                        font=("Consolas", 10), bg=C["bg3"], fg=C["fg"],
                        insertbackground=C["fg"], relief="flat", bd=4)
        srch.pack(fill="x", pady=(4, 0)); srch.focus_set()
        self._ref_sc = tk.BooleanVar(value=False)
        self._ref_sw = tk.BooleanVar(value=False)
        self._ref_se = tk.BooleanVar(value=False)
        cf = tk.Frame(dlg, bg=C["bg2"]); cf.pack(fill="x", padx=14, pady=3)
        for var, tkey in [(self._ref_sc,"editor.search_match_case"),
                          (self._ref_sw,"editor.search_match_word"),
                          (self._ref_se,"editor.search_match_cell")]:
            tk.Checkbutton(cf, text=T(tkey), variable=var,
                           font=("Segoe UI", 9), bg=C["bg2"], fg=C["fg3"],
                           selectcolor=C["bg3"], activebackground=C["bg2"],
                           cursor="hand2").pack(anchor="w", pady=1)
        tk.Frame(dlg, bg=C["bg3"], height=1).pack(fill="x", pady=(2,0))
        bf = tk.Frame(dlg, bg=C["bg2"], pady=5); bf.pack(fill="x", padx=12)
        mkbtn_c(bf, T("editor.search_find_next"), self._ref_find_next, C["green"],  px=12).pack(side="left", padx=(0,5), ipady=4)
        mkbtn_c(bf, T("editor.search_find_all"),  self._ref_find_all,  C["blue"],   px=12).pack(side="left", padx=(0,5), ipady=4)
        mkbtn_c(bf, T("editor.search_clear"),     self._ref_search_clear, C["orange"], px=10).pack(side="left", padx=(0,5), ipady=4)
        mkbtn_c(bf, T("editor.search_close"),     dlg.destroy,         C["red"],    px=16).pack(side="right", ipady=4)
        srch.bind("<Return>", lambda _: self._ref_find_next())
        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)

    def _ref_search_match(self, iid):
        if not self._ref_tree: return True
        q = self._ref_sv.get() if hasattr(self, "_ref_sv") else ""
        if not q: return True
        c = self._ref_sc.get() if hasattr(self, "_ref_sc") else False
        w = self._ref_sw.get() if hasattr(self, "_ref_sw") else False
        e = self._ref_se.get() if hasattr(self, "_ref_se") else False
        q_c = q if c else q.lower()
        for v in self._ref_tree.item(iid, "values")[1:]:
            t = str(v); t_c = t if c else t.lower()
            if e:   hit = t_c == q_c
            elif w: hit = bool(re.search(r"(?<!\w)"+re.escape(q_c)+r"(?!\w)", t_c))
            else:   hit = q_c in t_c
            if hit: return True
        return False

    def _ref_find_next(self):
        if not self._ref_rows or not self._ref_tree: return
        visible = self._ref_tree.get_children()
        results = [i for i in visible if self._ref_search_match(i)]
        if not results: return
        sel = self._ref_tree.selection()
        cur = sel[0] if sel else None
        idx = (results.index(cur)+1) % len(results) if cur and cur in results else 0
        self._ref_tree.selection_set(results[idx])
        self._ref_tree.see(results[idx])

    def _ref_find_all(self):
        if not self._ref_rows or not self._ref_tree: return
        if not hasattr(self, "_ref_sv") or not self._ref_sv.get(): return
        results = [i for i in self._ref_all_iids if self._ref_search_match(i)]
        for i in self._ref_tree.get_children(): self._ref_tree.detach(i)
        for i in results: self._ref_tree.reattach(i, "", "end")
        if results:
            self._ref_tree.selection_set(results[0]); self._ref_tree.see(results[0])

    def _ref_search_clear(self):
        if not self._ref_rows: return
        self._ref_search_var.set(""); self._ref_filter()

    def _clear_ref(self, destroy_only=False):
        self.after(50, self._ed_update_btn_states)
        if not destroy_only:
            self._ref_path_var.set("")
            if hasattr(self, "_ref_pos_cb"):
                self._ref_pos_cb.config(state="disabled", bg=C["bg2"], fg=C["fg3"])
                self._ed_insert_at_ref.set(False)
        self._ref_rows = []; self._ref_all_iids = []
        self._ref_tree = None
        if hasattr(self, "_ref_search_dlg") and self._ref_search_dlg and self._ref_search_dlg.winfo_exists():
            self._ref_search_dlg.destroy()
        self._ref_search_dlg = None
        if self._ref_right_pane:
            try: self._pw.remove(self._ref_right_pane)
            except Exception: pass
            self._ref_right_pane.destroy()
            self._ref_right_pane = None

    # ── Editor helpers ─────────────────────────────────────────────────
    def _ed_retag_all(self):
        """Re-aplica tags a todas as rows do editor (após abrir/fechar referência)."""
        for iid in self._ed_all_iids:
            vals = self.etree.item(iid, "values")
            idx  = int(vals[0]) - 1
            row  = self._ed_rows[idx]
            src  = str(row.get(self._ed_col_src, "") or "")
            tgt  = str(row.get(self._ed_col_tgt, "") or "")
            mod  = iid in self._ed_modified
            self.etree.item(iid, tags=self._ed_tags(idx, src, tgt, mod))

    def _ed_clear_csv(self):
        """clonarX — comportamento:
        Limpar a tabela das entradas desse ficheiro e limpar o edit correspondente.
        Sem confirmação — acção imediata.
        """
        self._ed_path_var.set("")
        self._ed_path = ""
        self._ed_rows = []
        self._ed_pop_all()
        self.title(T("app.title"))
        self._ed_set_find_replace_enabled(False)

    def _ed_clear_cmp(self):
        """Limpa CSV de comparação e remove as entradas que ele adicionou."""
        self._ed_cmp_path.set("")
        if not getattr(self, "_ed_cmp_added_keys", None):
            return
        kc = self._ed_col_key
        remove = self._ed_cmp_added_keys
        self._ed_rows = [r for r in self._ed_rows if r.get(kc, "") not in remove]
        self._ed_cmp_added_keys = set()
        self._ed_pop_all()

    def _ed_open(self):
        path = filedialog.askopenfilename(
            filetypes=[("CSV", "*.csv"), ("Todos", "*.*")])
        if not path: return
        _ok, _msg = _validate_csv(path)
        if not _ok:
            messagebox.showerror(T("editor.save_error_title"), f"{T('import.csv_invalid')}\n\n{_msg}"); return
        rows = []
        for enc in ["utf-8-sig", "utf-8", "cp1252", "latin-1"]:
            try:
                with open(path, encoding=enc, newline="") as f:
                    rows = list(csv.DictReader(f)); break
            except UnicodeDecodeError: continue
        if not rows:
            messagebox.showerror("", T("editor.err_open")); return
        cm = {c.lower().strip(): c for c in rows[0].keys()}
        self._ed_col_key = cm.get("key",    "key")
        self._ed_col_src = cm.get("source", "source")
        self._ed_col_tgt = cm.get("target", "target")
        self._ed_path = path; self._ed_rows = rows; self._ed_modified = {}
        self._ed_orig_key_order = [r.get(self._ed_col_key, "") for r in rows]
        self._ed_path_var.set(path or "")
        self.title(T("app.title"))
        self._ed_pop_all()

    def _ed_pop_all(self):
        for i in self.etree.get_children(): self.etree.delete(i)
        self._ed_all_iids = []
        _cmp_added = getattr(self, "_ed_cmp_added_keys", set())
        for idx, row in enumerate(self._ed_rows, 1):
            src = str(row.get(self._ed_col_src, "") or "")
            tgt = str(row.get(self._ed_col_tgt, "") or "")
            key = str(row.get(self._ed_col_key, "") or "")
            tags = list(self._ed_tags(idx - 1, src, tgt, False))
            if key in _cmp_added: tags[0] = "cmp_new"   # nova entrada do CSV de comparação
            iid = self.etree.insert("", "end",
                values=(idx, key, src, tgt),
                tags=tuple(tags))
            self._ed_all_iids.append(iid)
        self._ed_upd()
        self._ed_set_find_replace_enabled(bool(self._ed_rows))

    def _ed_tags(self, idx, src, tgt, mod):
        if mod:                       base = "modified"
        elif not src and not tgt:     base = "empty"
        else:                         base = "normal"
        t = [base]
        if idx % 2 == 0: t.append("even")
        n = max(len(str(src).split("\n")), len(str(tgt).split("\n")), 1)
        t.append(f"lines_{min(n, 10)}")
        return tuple(t)

    def _ed_upd(self):
        tot = len(self._ed_rows)
        mod = len(self._ed_modified)
        emp = sum(1 for r in self._ed_rows
                  if not str(r.get(self._ed_col_src, "") or "").strip()
                  and not str(r.get(self._ed_col_tgt, "") or "").strip())
        self._ed_status.set(T("editor.status_info",
            t=tot, m=mod, e=emp,
            f=os.path.basename(self._ed_path or "—")))

    def _ed_save(self):
        if not self._ed_path: self._ed_save_as(); return
        self._ed_write(self._ed_path)

    def _ed_save_as(self):
        if not self._ed_rows:
            messagebox.showwarning("", T("editor.err_no_file")); return
        _init_ed = os.path.basename(self._ed_path) if self._ed_path else "traducao.csv"
        p = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile=_init_ed,
            filetypes=[("CSV", "*.csv"), ("Todos", "*.*")])
        if p: self._ed_path = p; self._ed_write(p)

    def _ed_check_errors(self):
        """Verifica erros críticos antes de guardar.
        Retorna lista de (num_linha, key, problema) ou [] se OK."""
        errors = []
        for iid in self.etree.get_children():
            vals = self.etree.item(iid, "values")
            if not vals: continue
            try:    num = int(vals[0])
            except: num = "?"
            row = self._ed_rows[num - 1] if isinstance(num, int) else {}
            key    = (row.get("key")    or "").strip()
            source = (row.get("source") or "").strip()

            # Erro 1: key vazia
            if not key:
                errors.append((num, key, "Key vazia"))
                continue

            # Erro 2: key contém separador ou newline (CSV malformado)
            for bad, label in [(",", "vírgula"), ("\t", "tabulação"), ("\n", "newline"), ("\r", "retorno")]:
                if bad in key:
                    errors.append((num, key[:40], f"Key contém {label} — CSV possivelmente malformado"))
                    break

            # Erro 3: key contém espaços e source está vazio → separador errado
            if " " in key and not source:
                errors.append((num, key[:40], "Key com espaços e source vazio — separador possivelmente errado"))

        return errors

    def _ed_write_error_log(self, path, errors):
        """Regista erros de CSV no log diário de erros."""
        corpo_en = f"File: {path}\nTotal: {len(errors)} error(s)\n\n"
        corpo_en += "\n".join(
            f"Line  {n:>5}: {p}" + (f"\n         Key: {k!r}" if k else "")
            for n, k, p in errors)
        corpo_pt = f"Ficheiro: {path}\nTotal: {len(errors)} erro(s)\n\n"
        corpo_pt += "\n".join(
            f"Linha {n:>5}: {p}" + (f"\n         Key: {k!r}" if k else "")
            for n, k, p in errors)
        return _log("erro",
            f"CSV_ERROR | {os.path.basename(path)} | {len(errors)} error(s)", corpo_en,
            f"CSV_ERROR | {os.path.basename(path)} | {len(errors)} erro(s)", corpo_pt)

    def _ed_write(self, path):
        # Verificar erros antes de guardar
        errors = self._ed_check_errors()
        if errors:
            log_path = self._ed_write_error_log(path, errors)
            lines_txt = "\n".join(
                f"  Linha {n}: {p}" + (f"\n         Key: {k!r}" if k else "")
                for n, k, p in errors[:10])
            if len(errors) > 10:
                lines_txt += f"\n  ... e mais {len(errors)-10} erros"
            messagebox.showerror(
                T("editor.save_error_title"),
                f"{T('editor.save_error_msg')} ({len(errors)} erro(s)):\n\n"
                f"{lines_txt}\n\n"
                f"Log gravado em:\n{log_path}")
            return  # bloqueia o save

        cols = list(self._ed_rows[0].keys())
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader(); w.writerows(self._ed_rows)
        _slog("SAVE CSV", path)
        messagebox.showinfo("", T("editor.save_done") + f"\n{path}")
        self.title(T("app.title"))
        self._ed_update_btn_states()

    def _ed_export_modified(self):
        if not self._ed_modified:
            messagebox.showwarning("", T("editor.export_mod_warn")); return
        p = filedialog.asksaveasfilename(
            defaultextension=".csv", initialfile="modificadas.csv",
            filetypes=[("CSV","*.csv"),("Todos","*.*")])
        if not p: return
        cols = list(self._ed_rows[0].keys())
        mod_rows = [self._ed_rows[int(self.etree.item(iid,"values")[0])-1]
                    for iid in self._ed_modified]
        with open(p, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(mod_rows)
        messagebox.showinfo("", T("editor.export_mod_done", n=len(mod_rows)))

    def _ed_export_selected(self):
        sel = self.etree.selection()
        if not sel:
            messagebox.showwarning("", T("editor.export_sel_warn")); return
        if not self._ed_rows:
            messagebox.showwarning("", T("editor.err_no_file")); return
        p = filedialog.asksaveasfilename(
            defaultextension=".csv", initialfile="seleccionadas.csv",
            filetypes=[("CSV","*.csv"),("Todos","*.*")])
        if not p: return
        cols = list(self._ed_rows[0].keys())
        rows = [self._ed_rows[int(self.etree.item(iid,"values")[0])-1] for iid in sel]
        with open(p, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
        messagebox.showinfo("", T("editor.export_sel_done", n=len(rows)))

    # ── Search dialog ──────────────────────────────────────────────────
    def _ed_open_search(self):
        if self._search_dlg and self._search_dlg.winfo_exists():
            self._search_dlg.lift(); self._search_dlg.focus_force(); return
        dlg = tk.Toplevel(self)
        self._search_dlg = dlg
        dlg.title(T("editor.search_title"))
        dlg.configure(bg=C["bg2"])
        dlg.resizable(False, False)
        dlg.transient(self)                  # associado à janela principal
        dlg.attributes("-topmost", True)     # fica à frente, mas principal continua interactiva
        self.update_idletasks()
        x = self.winfo_x() + (self.winfo_width()  - 420) // 2
        y = self.winfo_y() + (self.winfo_height() - 240) // 2
        dlg.geometry(f"400x210+{x}+{y}")
        _ico = os.path.join(ASSETS, "Data", "LocresToolsIcon.ico")
        if os.path.isfile(_ico):
            try: dlg.iconbitmap(_ico)
            except: pass

        tk.Frame(dlg, bg=C["accent"], height=2).pack(fill="x")

        sf = tk.Frame(dlg, bg=C["bg2"]); sf.pack(fill="x", padx=16, pady=(10, 4))
        tk.Label(sf, text=T("editor.search_label"),
                 font=("Segoe UI", 9, "bold"), bg=C["bg2"], fg=C["fg3"]).pack(anchor="w")
        self._search_var = tk.StringVar()
        srch = tk.Entry(sf, textvariable=self._search_var,
                        font=("Consolas", 10), bg=C["bg3"], fg=C["fg"],
                        insertbackground=C["fg"], relief="flat", bd=4)
        srch.pack(fill="x", pady=(4, 0))
        srch.focus_set()

        self._search_case = tk.BooleanVar(value=False)
        self._search_word = tk.BooleanVar(value=False)
        self._search_cell = tk.BooleanVar(value=False)
        cf = tk.Frame(dlg, bg=C["bg2"]); cf.pack(fill="x", padx=16, pady=4)
        for var, tkey in [
            (self._search_case, "editor.search_match_case"),
            (self._search_word, "editor.search_match_word"),
            (self._search_cell, "editor.search_match_cell"),
        ]:
            tk.Checkbutton(cf, text=T(tkey), variable=var,
                           font=("Segoe UI", 9), bg=C["bg2"], fg=C["fg3"],
                           selectcolor=C["bg3"], activebackground=C["bg2"],
                           cursor="hand2").pack(anchor="w", pady=1)

        tk.Frame(dlg, bg=C["bg3"], height=1).pack(fill="x", pady=(2, 0))
        bf = tk.Frame(dlg, bg=C["bg2"], pady=5); bf.pack(fill="x", padx=12)
        mkbtn_c(bf, T("editor.search_find_next"), self._ed_find_next,    C["accent"], px=12).pack(side="left", padx=(0,6), ipady=4)
        mkbtn_c(bf, T("editor.search_find_all"),  self._ed_find_all,     C["blue"],   px=12).pack(side="left", padx=(0,6), ipady=4)
        mkbtn_c(bf, T("editor.search_clear"),     self._ed_search_clear, C["orange"], px=10).pack(side="left", padx=(0,6), ipady=4)
        mkbtn_c(bf, T("editor.search_close"),     dlg.destroy,           C["red"],    px=16).pack(side="right", ipady=4)

        srch.bind("<Return>", lambda _: self._ed_find_next())
        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)

    def _ed_open_replace(self):
        if self._replace_dlg and self._replace_dlg.winfo_exists():
            self._replace_dlg.lift(); self._replace_dlg.focus_force(); return
        dlg = tk.Toplevel(self)
        self._replace_dlg = dlg
        dlg.title(T("editor.replace_title"))
        dlg.configure(bg=C["bg2"])
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.attributes("-topmost", True)
        self.update_idletasks()
        x = self.winfo_x() + (self.winfo_width()  - 440) // 2
        y = self.winfo_y() + (self.winfo_height() - 320) // 2
        dlg.geometry(f"420x300+{x}+{y}")
        _ico = os.path.join(ASSETS, "Data", "LocresToolsIcon.ico")
        if os.path.isfile(_ico):
            try: dlg.iconbitmap(_ico)
            except: pass

        tk.Frame(dlg, bg=C["orange"], height=2).pack(fill="x")

        _seed = ""
        if hasattr(self, "_search_var") and self._search_var:
            _seed = self._search_var.get().strip()
        self._replace_find_var = tk.StringVar(value=_seed)
        self._replace_with_var = tk.StringVar()

        sf = tk.Frame(dlg, bg=C["bg2"]); sf.pack(fill="x", padx=16, pady=(10, 4))
        tk.Label(sf, text=T("editor.replace_find_label"),
                 font=("Segoe UI", 9, "bold"), bg=C["bg2"], fg=C["fg3"]).pack(anchor="w")
        find_ent = tk.Entry(sf, textvariable=self._replace_find_var,
                            font=("Consolas", 10), bg=C["bg3"], fg=C["fg"],
                            insertbackground=C["fg"], relief="flat", bd=4)
        find_ent.pack(fill="x", pady=(4, 8))

        tk.Label(sf, text=T("editor.replace_with_label"),
                 font=("Segoe UI", 9, "bold"), bg=C["bg2"], fg=C["fg3"]).pack(anchor="w")
        rep_ent = tk.Entry(sf, textvariable=self._replace_with_var,
                           font=("Consolas", 10), bg=C["bg3"], fg=C["fg"],
                           insertbackground=C["fg"], relief="flat", bd=4)
        rep_ent.pack(fill="x", pady=(4, 0))
        find_ent.focus_set()
        find_ent.select_range(0, tk.END)

        self._replace_case = tk.BooleanVar(value=False)
        self._replace_word = tk.BooleanVar(value=False)
        self._replace_cell = tk.BooleanVar(value=False)
        cf = tk.Frame(dlg, bg=C["bg2"]); cf.pack(fill="x", padx=16, pady=4)
        for var, tkey in [
            (self._replace_case, "editor.search_match_case"),
            (self._replace_word, "editor.search_match_word"),
            (self._replace_cell, "editor.search_match_cell"),
        ]:
            tk.Checkbutton(cf, text=T(tkey), variable=var,
                           font=("Segoe UI", 9), bg=C["bg2"], fg=C["fg3"],
                           selectcolor=C["bg3"], activebackground=C["bg2"],
                           cursor="hand2").pack(anchor="w", pady=1)

        tk.Frame(dlg, bg=C["bg3"], height=1).pack(fill="x", pady=(2, 0))
        bf = tk.Frame(dlg, bg=C["bg2"], pady=5); bf.pack(fill="x", padx=12)
        mkbtn_c(bf, T("editor.replace_find_next"), self._ed_replace_find_next, C["accent"], px=10).pack(side="left", padx=(0,6), ipady=4)
        mkbtn_c(bf, T("editor.replace_next"), self._ed_replace_next, C["orange"], px=10).pack(side="left", padx=(0,6), ipady=4)
        mkbtn_c(bf, T("editor.replace_all"), self._ed_replace_all, C["blue"], px=10).pack(side="left", padx=(0,6), ipady=4)
        mkbtn_c(bf, T("editor.replace_clear"), self._ed_replace_clear, C["yellow"], px=10).pack(side="left", padx=(0,6), ipady=4)
        mkbtn_c(bf, T("editor.search_close"), dlg.destroy, C["red"], px=12).pack(side="right", ipady=4)

        find_ent.bind("<Return>", lambda _: self._ed_replace_find_next())
        rep_ent.bind("<Return>", lambda _: self._ed_replace_next())
        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)

    def _search_matches(self, iid, q=None, c=None, w=None, e=None):
        if q is None:
            q = self._search_var.get() if hasattr(self, "_search_var") else ""
        if not q: return True
        if c is None:
            case = getattr(self, "_search_case", None)
            c = case.get() if case else False
        if w is None:
            word = getattr(self, "_search_word", None)
            w = word.get() if word else False
        if e is None:
            cell = getattr(self, "_search_cell", None)
            e = cell.get() if cell else False
        q_c  = q if c else q.lower()
        for v in self.etree.item(iid, "values")[1:]:
            t = str(v); t_c = t if c else t.lower()
            if e:
                hit = t_c == q_c
            elif w:
                hit = bool(re.search(r"(?<!\w)" + re.escape(q_c) + r"(?!\w)", t_c))
            else:
                hit = q_c in t_c
            if hit: return True
        return False

    def _ed_next_match_iid(self, q, c=False, w=False, e=False):
        if not self._ed_rows: return None
        # Procura em TODAS as linhas, não só nas visíveis (filtro pode escondê-las)
        results = [i for i in self._ed_all_iids if self._search_matches(i, q=q, c=c, w=w, e=e)]
        if not results: return None
        sel = self.etree.selection()
        cur = sel[0] if sel else None
        idx = (results.index(cur) + 1) % len(results) if cur and cur in results else 0
        return results[idx]

    def _ed_replace_item_matches(self, iid, q, c=False, w=False, e=False):
        if not q: return True
        q_c  = q if c else q.lower()
        vals = self.etree.item(iid, "values")
        for v in vals[2:4]:
            t = str(v); t_c = t if c else t.lower()
            if e:
                hit = t_c == q_c
            elif w:
                hit = bool(re.search(r"(?<!\w)" + re.escape(q_c) + r"(?!\w)", t_c))
            else:
                hit = q_c in t_c
            if hit: return True
        return False

    def _ed_next_replace_match_iid(self, q, c=False, w=False, e=False):
        if not self._ed_rows: return None
        visible = self.etree.get_children()
        if not visible: return None
        results = [i for i in visible if self._ed_replace_item_matches(i, q, c, w, e)]
        if not results: return None
        sel = self.etree.selection()
        cur = sel[0] if sel else None
        idx = (results.index(cur) + 1) % len(results) if cur and cur in results else 0
        return results[idx]

    def _ed_find_next(self):
        q = self._search_var.get() if hasattr(self, "_search_var") else ""
        if not q: return
        case = getattr(self, "_search_case", None)
        word = getattr(self, "_search_word", None)
        cell = getattr(self, "_search_cell", None)
        c = case.get() if case else False
        w = word.get() if word else False
        e = cell.get() if cell else False
        iid = self._ed_next_match_iid(q, c, w, e)
        if not iid: return
        # Se a linha estiver oculta pelo filtro, reanexá-la para a poder seleccionar
        if iid not in self.etree.get_children():
            self.etree.reattach(iid, "", "end")
        self.etree.selection_set(iid)
        self.etree.focus(iid); self.etree.see(iid)

    def _ed_find_all(self):
        if not self._ed_rows: return
        if not hasattr(self, "_search_var") or not self._search_var.get(): return
        results = [i for i in self._ed_all_iids if self._search_matches(i)]
        for i in self.etree.get_children(): self.etree.detach(i)
        for i in results: self.etree.reattach(i, "", "end")
        if results:
            self.etree.selection_set(results[0]); self.etree.see(results[0])

    def _ed_search_clear(self):
        if not self._ed_rows: return
        if hasattr(self, "_search_var"): self._search_var.set("")
        self._ed_search.set(""); self._ed_filter()

    def _ed_replace_clear(self):
        if hasattr(self, "_replace_find_var"): self._replace_find_var.set("")
        if hasattr(self, "_replace_with_var"): self._replace_with_var.set("")

    def _ed_replace_text(self, text, needle, repl, case=False, word=False, cell=False, first_only=False):
        t = str(text)
        if not needle: return t, 0
        if cell:
            if case:
                return (repl, 1) if t == needle else (t, 0)
            return (repl, 1) if t.lower() == needle.lower() else (t, 0)
        pat = re.escape(needle)
        if word:
            pat = r"(?<!\w)" + pat + r"(?!\w)"
        flags = 0 if case else _re.IGNORECASE
        flags = 0 if case else re.IGNORECASE
        return re.subn(pat, lambda _m: repl, t, count=count, flags=flags)

    def _ed_replace_on_item(self, iid, needle, repl, case=False, word=False, cell=False, first_only=False):
        try:
            idx = self._ed_all_iids.index(iid)
        except ValueError:
            return 0
        vals = list(self.etree.item(iid, "values"))
        if len(vals) < 4: return 0
        src0 = str(vals[2]) if len(vals) > 2 else ""
        tgt0 = str(vals[3]) if len(vals) > 3 else ""
        if first_only:
            src1, n_src = self._ed_replace_text(src0, needle, repl, case, word, cell, first_only=True)
            if n_src:
                tgt1, n_tgt = tgt0, 0
            else:
                tgt1, n_tgt = self._ed_replace_text(tgt0, needle, repl, case, word, cell, first_only=True)
        else:
            src1, n_src = self._ed_replace_text(src0, needle, repl, case, word, cell, first_only=False)
            tgt1, n_tgt = self._ed_replace_text(tgt0, needle, repl, case, word, cell, first_only=False)
        total = n_src + n_tgt
        if total <= 0: return 0

        self._ed_rows[idx][self._ed_col_src] = src1
        self._ed_rows[idx][self._ed_col_tgt] = tgt1
        vals[2], vals[3] = src1, tgt1
        self._ed_modified[iid] = True
        self.etree.item(iid, values=tuple(vals),
                        tags=self._ed_tags(idx, src1, tgt1, True))
        return total

    def _ed_replace_find_next(self):
        if not self._ed_rows: return
        if not hasattr(self, "_replace_find_var"): return
        q = self._replace_find_var.get()
        if not q: return
        c = self._replace_case.get() if hasattr(self, "_replace_case") else False
        w = self._replace_word.get() if hasattr(self, "_replace_word") else False
        e = self._replace_cell.get() if hasattr(self, "_replace_cell") else False
        iid = self._ed_next_replace_match_iid(q, c, w, e)
        if not iid:
            messagebox.showinfo("", T("editor.replace_none")); return
        self.etree.selection_set(iid)
        self.etree.focus(iid); self.etree.see(iid)

    def _ed_replace_next(self):
        if not self._ed_rows: return
        if not hasattr(self, "_replace_find_var"): return
        q = self._replace_find_var.get()
        if not q: return
        repl = self._replace_with_var.get() if hasattr(self, "_replace_with_var") else ""
        c = self._replace_case.get() if hasattr(self, "_replace_case") else False
        w = self._replace_word.get() if hasattr(self, "_replace_word") else False
        e = self._replace_cell.get() if hasattr(self, "_replace_cell") else False

        iid = self._ed_next_replace_match_iid(q, c, w, e)
        if not iid:
            messagebox.showinfo("", T("editor.replace_none")); return
        self.etree.selection_set(iid)
        self.etree.focus(iid); self.etree.see(iid)

        n = self._ed_replace_on_item(iid, q, repl, c, w, e, first_only=True)
        if n <= 0:
            messagebox.showinfo("", T("editor.replace_none")); return
        self._ed_upd()

        nxt = self._ed_next_replace_match_iid(q, c, w, e)
        if nxt:
            self.etree.selection_set(nxt)
            self.etree.focus(nxt); self.etree.see(nxt)

    def _ed_replace_all(self):
        if not self._ed_rows: return
        if not hasattr(self, "_replace_find_var"): return
        q = self._replace_find_var.get()
        if not q: return
        repl = self._replace_with_var.get() if hasattr(self, "_replace_with_var") else ""
        c = self._replace_case.get() if hasattr(self, "_replace_case") else False
        w = self._replace_word.get() if hasattr(self, "_replace_word") else False
        e = self._replace_cell.get() if hasattr(self, "_replace_cell") else False

        total = 0
        rows_changed = 0
        first_iid = None
        for iid in self._ed_all_iids:
            n = self._ed_replace_on_item(iid, q, repl, c, w, e, first_only=False)
            if n > 0:
                total += n
                rows_changed += 1
                if not first_iid: first_iid = iid

        if total <= 0:
            messagebox.showinfo("", T("editor.replace_none")); return
        self._ed_upd()
        if first_iid:
            self.etree.selection_set(first_iid)
            self.etree.focus(first_iid); self.etree.see(first_iid)
        messagebox.showinfo("", T("editor.replace_done", n=total, r=rows_changed))

    def _ed_filter(self):
        q    = self._ed_search.get().lower().strip()
        mode = self._ed_fmode.get()
        for iid in self.etree.get_children(): self.etree.detach(iid)
        v = 0
        for iid in self._ed_all_iids:
            _, key, src, tgt = self.etree.item(iid, "values")
            im = iid in self._ed_modified
            ie = not src.strip() and not tgt.strip()
            if mode == "modified" and not im: continue
            if mode == "empty"    and not ie: continue
            if q and not any(q in x.lower() for x in (key, src, tgt)): continue
            self.etree.reattach(iid, "", "end"); v += 1
        self._ed_status.set(T("editor.status_filter",
            v=v, t=len(self._ed_rows),
            m=len(self._ed_modified), q=q))

    def _ed_on_select(self, _):
        self.after(10, self._ed_update_btn_states)
        try:
            sel = self.etree.selection()
            if not sel: return
            self._ed_sel_iid = sel[0]
            vals = self.etree.item(sel[0], "values")
            if not vals or len(vals) < 2: return
            key = str(vals[1]).strip()
            if hasattr(self, '_ed_key_var') and self._ed_key_var:
                self._ed_key_var.set(
                    f"({len(sel)} {T('editor.sel_count')})" if len(sel) > 1 else key)
            # Editor → Referência (só se o editor for a tabela mestre)
            if key:
                self._ref_sync_to_key(key)
        except Exception:
            _tb.print_exc()

    def _ed_on_double(self, event):
        region = self.etree.identify_region(event.x, event.y)
        if region != "cell": return
        col  = self.etree.identify_column(event.x)   # "#1".."#4"
        item = self.etree.identify_row(event.y)
        if not item: return
        cidx = int(col[1:]) - 1  # 0=i, 1=key, 2=src, 3=tgt
        if cidx == 0: return
        if cidx == 1:  # key — só copia
            self.clipboard_clear()
            self.clipboard_append(self.etree.item(item, "values")[1])
            return
        self._ed_show_inline(item, col, cidx)

    def _ed_show_inline(self, item, col, cidx):
        self._ed_inline_cancel()   # fecha editor anterior se existir
        bbox = self.etree.bbox(item, col)
        if not bbox: return
        x, y, w, h = bbox
        vals    = self.etree.item(item, "values")
        current = vals[cidx] if cidx < len(vals) else ""
        self._il_item  = item
        self._il_cidx  = cidx
        self._il_orig  = current
        self._il_var   = tk.StringVar(value=current)
        self._inline_entry = tk.Entry(
            self.etree, textvariable=self._il_var,
            font=("Consolas", 9), bg=C["bg4"], fg=C["fg"],
            insertbackground=C["fg"], relief="flat", bd=1,
            selectbackground=C["accent"], selectforeground=C["bg"])
        self._inline_entry.place(x=x, y=y, width=w, height=h)
        self._inline_entry.select_range(0, tk.END)
        self._inline_entry.focus_set()
        self._inline_entry.bind("<Return>",    lambda _: self._ed_inline_commit())
        self._inline_entry.bind("<Escape>",    lambda _: self._ed_inline_cancel())
        self._inline_entry.bind("<Tab>",       lambda e: (self._ed_inline_commit(move=1),  "break"))
        self._inline_entry.bind("<Shift-Tab>", lambda e: (self._ed_inline_commit(move=-1), "break"))
        self._inline_entry.bind("<FocusOut>",  lambda _: self._ed_inline_commit())

    def _ed_inline_commit(self, move=0):
        if not self._inline_entry or not self._inline_entry.winfo_exists(): return
        item  = self._il_item; cidx = self._il_cidx
        new   = self._il_var.get()
        vals  = list(self.etree.item(item, "values"))
        try:    idx = self._ed_all_iids.index(item)
        except ValueError: self._inline_entry.destroy(); self._inline_entry = None; return
        col_name = self._ed_col_src if cidx == 2 else self._ed_col_tgt
        self._ed_rows[idx][col_name] = new
        vals[cidx] = new
        if new != self._il_orig:
            self._ed_modified[item] = True
        elif item in self._ed_modified and new == self._il_orig:
            self._ed_modified.pop(item, None)
        src = str(self._ed_rows[idx].get(self._ed_col_src, "") or "")
        tgt = str(self._ed_rows[idx].get(self._ed_col_tgt, "") or "")
        self.etree.item(item, values=tuple(vals),
                        tags=self._ed_tags(idx, src, tgt, item in self._ed_modified))
        self._inline_entry.destroy(); self._inline_entry = None
        self._ed_upd()
        # Move para célula adjacente se Tab
        if move != 0:
            next_cidx = 3 if cidx == 2 else 2
            next_col  = f"#{next_cidx + 1}"
            if move == 1 and cidx == 3:  # Tab em tgt → próxima linha, src
                nxt = self.etree.next(item)
                if nxt:
                    self.etree.selection_set(nxt); self.etree.see(nxt)
                    self.after(10, lambda: self._ed_show_inline(nxt, "#3", 2))
                return
            self.after(10, lambda: self._ed_show_inline(item, next_col, next_cidx))

    def _ed_inline_cancel(self):
        if self._inline_entry and self._inline_entry.winfo_exists():
            self._inline_entry.destroy()
        self._inline_entry = None

    def _ed_ctrl_c(self, event):
        # Se inline editor activo, deixa Entry tratar
        if self._inline_entry and self._inline_entry.winfo_exists(): return
        sel = self.etree.selection()
        if not sel: return
        self.clipboard_clear()
        self.clipboard_append(self.etree.item(sel[0], "values")[1])  # copia key

    def _ed_ctrl_t(self, event):
        """Copia source → target na linha seleccionada."""
        sel = self.etree.selection()
        if not sel: return
        item = sel[0]
        try:   idx = self._ed_all_iids.index(item)
        except ValueError: return
        vals = list(self.etree.item(item, "values"))
        src  = str(vals[2]) if len(vals) > 2 else ""
        self._ed_rows[idx][self._ed_col_tgt] = src
        vals[3] = src
        self._ed_modified[item] = True
        self.etree.item(item, values=tuple(vals),
                        tags=self._ed_tags(idx, src, src, True))
        self._ed_upd()

    def _ed_apply(self):
        if self._inline_entry and self._inline_entry.winfo_exists():
            self._ed_inline_commit()
        else:
            self._ed_nav_down(None)

    def _ed_cancel(self):
        self._ed_inline_cancel()

    def _ed_reset_row(self):
        if not self._ed_sel_iid: return
        iid  = self._ed_sel_iid
        vals = self.etree.item(iid, "values")
        idx  = int(vals[0]) - 1
        src  = str(self._ed_rows[idx].get(self._ed_col_src, "") or "")
        tgt  = str(self._ed_rows[idx].get(self._ed_col_tgt, "") or "")
        self._ed_modified.pop(iid, None)
        self.etree.item(iid, values=(vals[0], vals[1], src, tgt),
                        tags=self._ed_tags(idx, src, tgt, False))
        self._ed_upd()
        self._ed_update_btn_states()

    def _ed_reset_all(self):
        if not self._ed_modified: return
        if not messagebox.askyesno("", T("editor.reset_confirm")): return
        self._ed_modified.clear()
        for iid in self._ed_all_iids:
            vals = self.etree.item(iid, "values")
            idx  = int(vals[0]) - 1
            src  = str(self._ed_rows[idx].get(self._ed_col_src, "") or "")
            tgt  = str(self._ed_rows[idx].get(self._ed_col_tgt, "") or "")
            self.etree.item(iid, tags=self._ed_tags(idx, src, tgt, False))
        self._ed_upd()
        self._ed_update_btn_states()

    def _ed_nav_up(self, _):
        sel = self.etree.selection()
        if not sel: return
        prev = self.etree.prev(sel[0])
        if prev:
            self.etree.selection_set(prev)
            self.etree.focus(prev)
            self.etree.see(prev)

    def _ed_nav_down(self, _):
        sel = self.etree.selection()
        if not sel: return
        nxt = self.etree.next(sel[0])
        if nxt:
            self.etree.selection_set(nxt)
            self.etree.focus(nxt)
            self.etree.see(nxt)

    def _ed_copy_key(self):
        if not self._ed_sel_iid: return
        self.clipboard_clear()
        self.clipboard_append(self.etree.item(self._ed_sel_iid, "values")[1])

    def _ed_copy_col(self, col):
        if not self._ed_sel_iid: return
        idx = {"source": 2, "target": 3}.get(col, 2)
        self.clipboard_clear()
        self.clipboard_append(self.etree.item(self._ed_sel_iid, "values")[idx])

    def _ed_clear_col(self, col):
        if not self._ed_sel_iid: return
        iid  = self._ed_sel_iid
        vals = list(self.etree.item(iid, "values"))
        idx  = int(vals[0]) - 1
        col_name = self._ed_col_src if col == "source" else self._ed_col_tgt
        col_idx  = 2 if col == "source" else 3
        self._ed_rows[idx][col_name] = ""
        vals[col_idx] = ""
        self._ed_modified[iid] = True
        src = str(self._ed_rows[idx].get(self._ed_col_src, "") or "")
        tgt = str(self._ed_rows[idx].get(self._ed_col_tgt, "") or "")
        self.etree.item(iid, values=tuple(vals),
                        tags=self._ed_tags(idx, src, tgt, True))
        self._ed_upd()

    def _ed_ctx(self, event):
        try:
            if not self.etree.get_children(): return
            iid = self.etree.identify_row(event.y)
            if iid:
                self.etree.selection_set((iid,))
                self._ctx.tk_popup(event.x_root, event.y_root)
        except: pass


# ── Arranque ──────────────────────────────────────────────────────────────────

# ─── Sistema de Logs centralizado ────────────────────────────────────────────
#
#  Estrutura:  Data/Logs/Erro/   erro_YYYY-MM-DD.log
#              Data/Logs/Aviso/  aviso_YYYY-MM-DD.log
#              Data/Logs/Info/   info_YYYY-MM-DD.log
#
#  Um ficheiro por dia por tipo — entradas appendadas.
#  Limite: 50 ficheiros por pasta (apaga o mais antigo ao ultrapassar).

# Mapeamento tipo → (pasta EN, nome PT, nome EN)
_LOG_TIPOS = {
    "erro":  ("Error",   "Erro",  "Error"),
    "aviso": ("Warning", "Aviso", "Warning"),
    "info":  ("Info",    "Info",  "Info"),
}
_LOG_MAX = 50

def _log(tipo, titulo_en, corpo_en="", titulo_pt="", corpo_pt=""):
    """Appenda uma entrada bilingue ao log diário do tipo indicado.
    tipo       : 'erro' | 'aviso' | 'info'
    titulo_en  : resumo em inglês
    corpo_en   : detalhe em inglês (traceback, lista de erros, etc.)
    titulo_pt  : resumo em português (opcional — se omitido usa titulo_en)
    corpo_pt   : detalhe em português (opcional)
    """
    import datetime
    tipo = tipo.lower()
    pasta_en, nome_pt, nome_en = _LOG_TIPOS.get(tipo, ("Info", "Info", "Info"))
    log_dir = os.path.join(BASE, "Data", "Logs", pasta_en)
    try:
        os.makedirs(log_dir, exist_ok=True)

        # Ficheiro do dia
        hoje = datetime.datetime.now().strftime("%Y-%m-%d")
        fpath = os.path.join(log_dir, f"{tipo}_{hoje}.log")

        # Cabeçalho do ficheiro (só na primeira escrita do dia)
        is_new = not os.path.isfile(fpath)
        hora = datetime.datetime.now().strftime("%H:%M:%S")

        with open(fpath, "a", encoding="utf-8") as f:
            if is_new:
                f.write(f"{'=' * 60}\n")
                f.write(f"LocresTools {VERSION} — {nome_en} Log / Log de {nome_pt}\n")
                f.write(f"Date / Data: {hoje}\n")
                f.write(f"{'=' * 60}\n\n")

            # Bloco EN
            f.write(f"[{hora}] [EN] {titulo_en}\n")
            if corpo_en:
                for linha in corpo_en.strip().splitlines():
                    f.write(f"  {linha}\n")
            f.write("\n")

            # Bloco PT
            t_pt = titulo_pt or titulo_en
            f.write(f"[{hora}] [PT] {t_pt}\n")
            if corpo_pt:
                for linha in corpo_pt.strip().splitlines():
                    f.write(f"  {linha}\n")
            elif corpo_en:
                for linha in corpo_en.strip().splitlines():
                    f.write(f"  {linha}\n")
            f.write(f"{'─' * 40}\n\n")

        # Limite de ficheiros por pasta
        ficheiros = sorted(
            [fn for fn in os.listdir(log_dir) if fn.endswith(".log")],
            key=lambda fn: os.path.getmtime(os.path.join(log_dir, fn)))
        while len(ficheiros) > _LOG_MAX:
            os.remove(os.path.join(log_dir, ficheiros.pop(0)))

        return fpath
    except Exception:
        return ""

import datetime, traceback as _tb

def _crash_handler(etype, value, tb):
    """Gera entrada no log de erro diário ao ocorrer um crash."""
    try:
        tb_text = "".join(_tb.format_exception(etype, value, tb))
        _log("erro",
             f"CRASH | {etype.__name__}: {value}", tb_text,
             f"ERRO CRÍTICO | {etype.__name__}: {value}", tb_text)
    except Exception:
        pass
    sys.__excepthook__(etype, value, tb)

sys.excepthook = _crash_handler

if __name__ == "__main__":
    s = load_settings()
    load_lang(s.get("lang", "pt"))
    load_theme(s.get("theme", "Gruvbox Dark"))
    rpc = RichPresence()
    if s.get("discord_rpc", "true") == "false":
        rpc.disable()   # respeita a preferência guardada
    try:
        app = App(s, rpc)
    except Exception:
        _crash_handler(*sys.exc_info())
        sys.exit(1)
    # Override tkinter callback exception handler — captura erros em callbacks
    def _tk_err(exc, val, tb):
        _crash_handler(exc, val, tb)
    app.report_callback_exception = _tk_err
    app.mainloop()
    rpc.close()
