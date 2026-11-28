"""
onixprotect_plugins.py
======================
Loader generico de plugins do OniXProtect — Fase 1 da roadmap
("Sistema de plugins", prova de conceito com o modulo SISTEMA em
Plugins/system/).

Contrato de um plugin (ver roadmap.md -> Sistema de plugins):

    Plugins/<nome>/
        plugin.json   manifesto: {name, title, version, api_version,
                      trusted, order, entry, routes}
        api.py        modulo python; define GET_ROUTES() -> {path: callable}
                      (opcional: on_app_started(ctx))
        ui.html       card da sidebar + modal (depois do marcador
                      <!--PLUGIN_MODAL-->) injectado no HTML da GUI
        ui.js         servido em /plugins/<nome>/ui.js e injectado no fim
                      do <body> (placeholder <!--ONIX_PLUGINS_SCRIPTS-->)

    Nomes antigos ainda aceite (fallback, um a um): backend.py, card.html
    (+ modal.html separado), script.js.

A GUI chama discover() + inject() uma vez no arranque. Apagar a pasta de
um plugin remove o card, as rotas e o script sem tocar no onixprotect_gui.py
(criterio de sucesso da prova de conceito).

Hooks: dicionario simples (decisao da roadmap — Pluggy so se houver
coordenacao real entre plugins). on_app_started(ctx) corre quando a app
esta no ar. ctx e um PluginContext limitado — nunca a GUI inteira.
"""

import importlib.util
import importlib.machinery
import json
from pathlib import Path

import psutil  # garante no bundle congelado (os backends dos plugins usam-se)

from OniXProtectLoader import verify_plugin as _verify_plugin_integrity

API_VERSION = 1
PUBLIC_KEY_FILENAME = "OniXProtect.pem"
PLACEHOLDER_CARDS = "<!--ONIX_PLUGINS_CARDS-->"
PLACEHOLDER_MODALS = "<!--ONIX_PLUGINS_MODALS-->"
PLACEHOLDER_SCRIPTS = "<!--ONIX_PLUGINS_SCRIPTS-->"
PLACEHOLDER_TERMINALS = "<!--ONIX_PLUGINS_TERMINALS-->"

# Marcador que separa o card do modal dentro de um ui.html. O modal vive no
# mesmo ficheiro (1 ficheiro em vez de 2): o .modal-overlay e position:fixed,
# logo funciona dentro da sidebar. Um modal.html separado continua a ser aceite
# -- plugins no formato antigo nao quebram.
PLUGIN_MODAL_MARKER = "<!--PLUGIN_MODAL-->"

# Marcador que separa a UI (card+modal) do terminal do plugin. O terminal e
# injectado na coluna dos terminais (fora do <main>), cada um no seu wrap --
# apagar a pasta do plugin remove card, rotas E terminal.
PLUGIN_TERMINAL_MARKER = "<!--PLUGIN_TERMINAL-->"

ROUTES = {}      # "/api/..." (GET) -> callable() -> dict (JSON)
ROUTES_POST = {} # "/api/..." (POST, recebe body dict) -> callable(data) -> dict
PLUGINS = []     # [{"name", "dir", "manifest", "backend"}]
_SCRIPTS = {}    # nome -> conteudo do script.js
_BOOT_LOG = []   # linhas para a GUI mostrar no terminal no arranque
CONTEXT = {}     # servicos do core postos a disposicao dos backends (pm, state_cfg, settings)


def set_context(d: dict):
    """A GUI injecta aqui os servicos do core ANTES do discover() — os
    backends recebem este dict no GET_ROUTES(ctx)/POST_ROUTES(ctx)."""
    CONTEXT.clear()
    CONTEXT.update(d or {})


def _read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8") if p.exists() else ""
    except Exception:
        return ""


def _first(d: Path, *names: str) -> Path:
    """Primeiro ficheiro existente entre os candidatos (novo -> antigo)."""
    for n in names:
        p = d / n
        if p.exists():
            return p
    # Fallback: se não encontrou nenhum, procurar versão .pyd do primeiro candidato
    for n in names:
        pyd_path = d / (Path(n).stem + ".pyd")
        if pyd_path.exists():
            return pyd_path
    return d / names[-1]  # nao existe: devolve o ultimo para _read dar ""


def _read_plugin_ui(d: Path) -> tuple:
    """Devolve (card_html, modal_html, terminal_html) de uma pasta de plugin.

    Formato actual (1 ficheiro): ui.html com tres secoes separadas por marcadores:
        card ... <!--PLUGIN_MODAL--> modal ... <!--PLUGIN_TERMINAL--> terminal
    Formato antigo (ainda aceite): card.html + modal.html separados (sem terminal).

    O modal e injectado fora do <main> e o terminal na coluna dos terminais --
    por isso sao separados aqui, mas podem viver no mesmo ficheiro (o modal e
    position:fixed e o terminal e um wrap normal da coluna)."""
    ui = _first(d, "ui.html", "card.html")
    raw = _read(ui)
    # terminal: depois do marcador (se existir)
    head, sep_t, terminal = raw.partition(PLUGIN_TERMINAL_MARKER)
    # modal: dentro do que sobra
    card, sep_m, inline_modal = head.partition(PLUGIN_MODAL_MARKER)
    if sep_m:
        return card.strip(), inline_modal.strip(), terminal.strip() if sep_t else ""
    return raw.strip(), _read(d / "modal.html").strip(), terminal.strip() if sep_t else ""


def discover(plugins_dir) -> list:
    """Percorre Plugins/<nome>/plugin.json, valida e carrega cada plugin."""
    global _BOOT_LOG
    ROUTES.clear()
    ROUTES_POST.clear()
    PLUGINS.clear()
    _SCRIPTS.clear()
    _BOOT_LOG = []
    plugins_dir = Path(plugins_dir)
    if not plugins_dir.is_dir():
        _BOOT_LOG.append("[!] Sem pasta de plugins — a app corre sem cards extra")
        return PLUGINS

    entries = []
    for d in sorted(plugins_dir.iterdir()):
        mf = d / "plugin.json"
        if not d.is_dir() or not mf.exists():
            continue
        try:
            manifest = json.loads(mf.read_text(encoding="utf-8"))
        except Exception as e:
            _BOOT_LOG.append(f"[!] plugin invalido ({d.name}): {e}")
            continue
        try:
            api_v = int(manifest.get("api_version", 0))
        except Exception:
            api_v = 0
        if api_v != API_VERSION:
            _BOOT_LOG.append(f"[!] plugin '{d.name}': api_version {api_v} incompativel (esperado {API_VERSION}) — ignorado")
            continue
        try:
            order = int(manifest.get("order", 100))
        except Exception:
            order = 100
        entries.append((order, d, manifest))

    for _order, d, manifest in sorted(entries, key=lambda t: (t[0], t[1].name)):
        name = str(manifest.get("name") or d.name)

        # Verificar integridade e assinatura antes de carregar
        pub_key_path = plugins_dir / PUBLIC_KEY_FILENAME
        if pub_key_path.exists():
            ok, msg = _verify_plugin_integrity(d, pub_key_path)
            if not ok:
                _BOOT_LOG.append(f"[!] plugin '{name}': SEGURANÇA — {msg} (plugin ignorado)")
                continue
        else:
            _BOOT_LOG.append(f"[!] plugin '{name}': chave pública em falta — verificação ignorada")

        backend = None
        be = _first(d, str(manifest.get("entry", "") or "api.py"), "api.py", "backend.py")
        if be.exists():
            try:
                if be.suffix == ".pyd":
                    # spec_from_file_location deteta .pyd e cria o spec com
                    # ExtensionFileLoader certo. O NOME do spec tem de ser o
                    # stem do ficheiro: o loader procura PyInit_<nome> dentro
                    # do .pyd (PyInit_api), e um nome arbitrario rebenta.
                    spec = importlib.util.spec_from_file_location(be.stem, be)
                    backend = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(backend)
                else:
                    spec = importlib.util.spec_from_file_location(f"onixplugin_{name}", be)
                    backend = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(backend)
            except Exception as e:
                _BOOT_LOG.append(f"[!] plugin '{name}': backend falhou ({e})")
                backend = None
        get_routes = getattr(backend, "GET_ROUTES", None) if backend else None
        if callable(get_routes):
            try:
                for path, fn in dict(get_routes(CONTEXT) or {}).items():
                    ROUTES[str(path)] = fn
            except Exception as e:
                _BOOT_LOG.append(f"[!] plugin '{name}': rotas falharam ({e})")
        post_routes = getattr(backend, "POST_ROUTES", None) if backend else None
        if callable(post_routes):
            try:
                for path, fn in dict(post_routes(CONTEXT) or {}).items():
                    ROUTES_POST[str(path)] = fn
            except Exception as e:
                _BOOT_LOG.append(f"[!] plugin '{name}': rotas POST falharam ({e})")
        card, modal, terminal = _read_plugin_ui(d)
        _SCRIPTS[name] = _read(_first(d, "ui.js", "script.js"))
        if card:
            PLUGINS.append({"name": name, "dir": str(d), "manifest": manifest,
                            "backend": backend, "card": card, "modal": modal,
                            "terminal": terminal})
        _BOOT_LOG.append(f"[+] plugin '{name}' v{manifest.get('version', '?')} carregado"
                         + ("" if card else " (sem card — card.html em falta)"))
    return PLUGINS


def inject(html: str) -> str:
    """Substitui os placeholders do HTML da GUI pelos fragmentos dos plugins.

    Usa o card/modal/terminal ja lidos no discover() -- nao volta a tocar no
    disco, para o HTML servido ser sempre o mesmo que foi validado no arranque.
    O terminal dos plugins que tenham um vem com o divisor entre eles; o
    terminal do SISTEMA e da app e fica no HTML base."""
    cards, modals, terminals, scripts = [], [], [], []
    for p in PLUGINS:
        cards.append(p["card"])
        modals.append(p["modal"])
        if p["terminal"]:
            terminals.append(p["terminal"])
            terminals.append('<div class="resize-handle" id="terminal-resize-handle" style="display:none"></div>')
        scripts.append(f'<script src="/plugins/{p["name"]}/ui.js"></script>')
    out = html
    out = out.replace(PLACEHOLDER_CARDS, "\n".join(cards))
    out = out.replace(PLACEHOLDER_MODALS, "\n".join(modals))
    out = out.replace(PLACEHOLDER_TERMINALS, "\n".join(terminals))
    out = out.replace(PLACEHOLDER_SCRIPTS, "\n".join(scripts))
    return out


def script_for(name: str) -> str:
    """Conteudo do script.js de um plugin (servido em /plugins/<nome>/script.js)."""
    return _SCRIPTS.get(name, "")


def boot_messages() -> list:
    """Linhas de boot para a GUI pôr no terminal da app."""
    return list(_BOOT_LOG)


def run_app_started():
    """Hook on_app_started(ctx) — chamado pela GUI quando tudo esta no ar."""
    for p in PLUGINS:
        fn = getattr(p["backend"], "on_app_started", None)
        if callable(fn):
            try:
                fn({"name": p["name"], "dir": p["dir"], "manifest": p["manifest"]})
            except Exception:
                pass
