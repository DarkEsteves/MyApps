"""
Plugins/shield/backend.py — plugin ShielD (Fase 2 do sistema de plugins)

O processo em si continua gerido pelo ProcessManager do core (infra:
spawn, pipes, tray); o plugin e dono das rotas HTTP e, na UI, do
card/modal/script.
"""

def GET_ROUTES(ctx=None):
    state_cfg = (ctx or {}).get("state_cfg", {})

    def lockdown_status():
        return {"active": bool(state_cfg.get("lockdown_active", False))}

    return {"/api/lockdown": lockdown_status}

def POST_ROUTES(ctx=None):
    pm = (ctx or {}).get("pm")

    def shield_start(data):
        return {"ok": pm.start_shield()}

    def shield_stop(data):
        pm.stop_shield()
        return {"ok": True}

    def lockdown(data):
        ok, output = pm.set_lockdown(bool(data.get("enable", False)))
        return {"ok": ok, "output": output[:500]}

    return {
        "/api/shield/start": shield_start,
        "/api/shield/stop": shield_stop,
        "/api/lockdown": lockdown,
    }
