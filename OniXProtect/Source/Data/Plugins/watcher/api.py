"""
Plugins/watcher/backend.py — plugin WatCher (Fase 2 do sistema de plugins)

O processo em si continua gerido pelo ProcessManager do core (infra:
spawn, pipes, console, CTRL_BREAK); o plugin e dono das rotas HTTP e,
na UI, do card/modal/script.
"""

def POST_ROUTES(ctx=None):
    pm = (ctx or {}).get("pm")

    def watcher_start(data):
        return {"ok": pm.start_watcher(data.get("interval", 60))}

    def watcher_stop(data):
        pm.stop_watcher()
        return {"ok": True}

    return {
        "/api/watcher/start": watcher_start,
        "/api/watcher/stop": watcher_stop,
    }
