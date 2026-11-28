#!/usr/bin/env python3
"""
OniXProtect — Servidor MCP
=====================================
Expoe a app (shield_gui.py) como um conjunto de "tools" MCP, para que
qualquer agente de IA compativel com MCP (Claude Desktop, Claude Code, etc.)
consiga controlar a app diretamente por linguagem natural.

Funciona como uma ponte fina: cada tool aqui chama a API HTTP que o
shield_gui.py ja expoe em http://127.0.0.1:8778 (a mesma que a janela da
app usa). Nao duplica logica nenhuma -- so traduz MCP <-> HTTP.

REQUISITOS:
    A app (shield_gui.pyw) tem de estar a correr. Se nao estiver, as tools
    devolvem um erro claro em vez de rebentar.

INSTALACAO:
    G:\\Python\\python.exe -m pip install mcp --break-system-packages

    (ou, se nao usares --break-system-packages no resto do projeto, so:
     G:\\Python\\python.exe -m pip install mcp)

REGISTAR NO CLAUDE DESKTOP:
    Edita claude_desktop_config.json (Definicoes -> Developer -> Edit Config)
    e acrescenta:

    {
      "mcpServers": {
        "discord-shield": {
          "command": "G:\\Python\\python.exe",
          "args": ["D:\\Projectos\\OniXProtect\\shield_mcp_server.py"]
        }
      }
    }

    Reinicia o Claude Desktop. As tools ficam disponiveis como
    "discord-shield: shield_status", etc.

REGISTAR NO CLAUDE CODE:
    claude mcp add discord-shield -- G:\\Python\\python.exe D:\\Projectos\\OniXProtect\\shield_mcp_server.py
"""

import json
import urllib.request
import urllib.error

from mcp.server.fastmcp import FastMCP

BASE_URL = "http://127.0.0.1:8778"
TIMEOUT = 10

mcp = FastMCP("discord-shield")


# ============================================================
# PONTE HTTP <-> MCP
# ============================================================
def _call(method: str, path: str, body: dict | None = None) -> dict:
    """Chama a API HTTP da app. Devolve sempre um dict -- nunca rebenta,
    para o agente de IA conseguir ler o erro em vez de a tool falhar."""
    url = f"{BASE_URL}{path}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as e:
        return {
            "error": "Nao consegui ligar a app OniXProtect. "
                     "Verifica se ela esta a correr (icone no tray).",
            "detail": str(e),
        }
    except Exception as e:
        return {"error": "Erro inesperado ao falar com a app.", "detail": str(e)}


def _get(path: str) -> dict:
    return _call("GET", path)


def _post(path: str, body: dict | None = None) -> dict:
    return _call("POST", path, body or {})


# ============================================================
# ESTADO GERAL
# ============================================================
@mcp.tool()
def shield_status() -> dict:
    """Devolve o estado atual: se o ShielD (monitor de ficheiros) e o WatCher
    (monitor de processos) estao ligados ou desligados."""
    return _get("/api/status")


@mcp.tool()
def get_settings() -> dict:
    """Devolve todas as definicoes atuais da app: arrancar com Windows, arrancar
    minimizado, iniciar ShielD automaticamente, confirmar ao sair, terminar
    processos automaticamente, tema, idioma, e o intervalo de scan do watcher."""
    return _get("/api/settings")


@mcp.tool()
def set_setting(key: str, value: bool | str) -> dict:
    """Muda uma definicao da app. Chaves validas: 'startup' (bool, arrancar com
    Windows), 'start_minimized' (bool), 'auto_shield' (bool, ligar ShielD
    automaticamente), 'confirm_exit' (bool), 'watcher_autokill' (bool -- CUIDADO,
    ver a tool watcher_autokill_enable para o aviso completo), 'theme' (string,
    nome de um tema em Data\\Themes), 'language' (string, 'pt' ou 'en')."""
    return _post("/api/settings", {"key": key, "value": value})


@mcp.tool()
def get_hardware_info() -> dict:
    """Devolve informacao de hardware do PC onde a app esta a correr
    (CPU, RAM, GPU) -- util para contexto, nao muda nada."""
    return _get("/api/hardware")


# ============================================================
# ONIXPROTECT (monitor de ficheiros de tokens)
# ============================================================
@mcp.tool()
def shield_start() -> dict:
    """Liga o ShielD -- comeca a vigiar em tempo real as pastas onde o Discord
    guarda os tokens (Local Storage, Session Storage, etc.), e alerta se algum
    processo aceder a elas de forma suspeita."""
    return _post("/api/shield/start")


@mcp.tool()
def shield_stop() -> dict:
    """Desliga o ShielD. Deixa de vigiar os ficheiros de tokens do Discord."""
    return _post("/api/shield/stop")


# ============================================================
# WATCHER (monitor de processos e servicos)
# ============================================================
@mcp.tool()
def watcher_start(interval_seconds: int = 60) -> dict:
    """Liga o WatCher -- observa processos e servicos Windows continuamente
    (numa janela do tamanho de interval_seconds) a procura de comportamento
    tipico de token grabbers: processos efemeros, acesso a ficheiros do
    Discord, keywords suspeitas, servicos novos, e ligacoes a webhooks do
    Discord. interval_seconds tipico: 30, 60, 120, 300, 600, 1800, 3600, 7200."""
    return _post("/api/watcher/start", {"interval": interval_seconds})


@mcp.tool()
def watcher_stop() -> dict:
    """Desliga o WatCher. Deixa de vigiar processos/servicos."""
    return _post("/api/watcher/stop")


@mcp.tool()
def get_recent_alerts(limit: int = 20) -> dict:
    """Devolve os alertas mais recentes que o ShielD e o WatCher geraram hoje
    (ficheiro/processo, motivo, timestamp). Usa isto para responder a perguntas
    tipo 'aconteceu alguma coisa suspeita?' ou 'o que e que o watcher apanhou?'."""
    return _get(f"/api/alerts?limit={limit}")


# ============================================================
# BLOQUEIO HARD (ACL) -- ACAO DESTRUTIVA, usar com cuidado
# ============================================================
@mcp.tool()
def lockdown_status() -> dict:
    """Devolve se o Bloqueio Hard (ACL) esta ativo. Quando ativo, NINGUEM
    consegue ler os ficheiros de tokens do Discord -- nem o proprio Discord."""
    return _get("/api/lockdown")


@mcp.tool()
def lockdown_enable() -> dict:
    """⚠️ ACAO DESTRUTIVA. Ativa o Bloqueio Hard: aplica permissoes do Windows
    (ACL DENY) que impedem QUALQUER programa -- incluindo o proprio Discord --
    de ler os ficheiros de tokens. O Discord deixa de funcionar corretamente
    enquanto isto estiver ativo. So usar em emergencia real (suspeita forte de
    comprometimento ativo). Fica ativo mesmo depois da app fechar ou do PC
    reiniciar -- so 'lockdown_disable' o remove. NAO uses esta tool sem o
    utilizador pedir explicitamente e confirmar que percebe a consequencia."""
    return _post("/api/lockdown", {"enable": True})


@mcp.tool()
def lockdown_disable() -> dict:
    """Remove o Bloqueio Hard (ACL), devolvendo o acesso normal aos ficheiros
    de tokens do Discord (o Discord volta a funcionar normalmente)."""
    return _post("/api/lockdown", {"enable": False})


# ============================================================
# TEMAS E IDIOMAS
# ============================================================
@mcp.tool()
def list_themes() -> dict:
    """Lista os temas de cores (.css) disponiveis em Data\\Themes. Para aplicar
    um, usa set_setting('theme', '<nome>')."""
    return _get("/api/themes")


@mcp.tool()
def list_languages() -> dict:
    """Lista os idiomas disponiveis. Para mudar, usa set_setting('language', '<codigo>')
    (ex: 'pt' ou 'en')."""
    return _get("/api/langs")


if __name__ == "__main__":
    mcp.run()
