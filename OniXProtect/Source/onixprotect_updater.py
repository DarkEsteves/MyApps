"""
onixprotect_updater.py
=======================
Sistema de atualizacoes do OniXProtect, isolado num ficheiro proprio --
primeiro passo pratico rumo ao sistema de plugins discutido (ver work.md,
seccoes 40/43): separacao fisica de um modulo antes de existir um loader
generico. Este ficheiro nao depende de mais nada do onixprotect_gui.py --
os dois unicos valores que precisa de fora (a pasta de instalacao e o
caminho do pythonw.exe) sao passados como argumentos a apply_update(),
para nao criar nenhuma dependencia escondida.

Uso a partir do onixprotect_gui.py:

    import onixprotect_updater as updater

    updater.check_for_update()
    updater.apply_update(asset_url, expected_sha256, onixprotect_dir, system_pythonw)
    updater.PROGRESS  # dict com o progresso do download em curso

Se um dia isto passar a viver dentro de Plugins/updater/backend.py, a unica
mudanca necessaria e a forma como e importado -- a logica em si nao muda.
"""

import os
import re
import json
import hashlib
import tempfile
import zipfile
import subprocess
import urllib.request

APP_VERSION = "1.0"
GITHUB_REPO = "DarkEsteves/OniXProtect"  # ajusta se o repo tiver outro nome/owner

# Progresso do download em curso -- consultado via /api/update/progress pelo
# Gestor de Atualizacoes, para a barra de progresso real (nao decorativa).
PROGRESS = {"downloaded": 0, "total": 0, "active": False, "done": False, "error": None}


def _parse_version(v: str) -> tuple:
    try:
        return tuple(int(x) for x in v.strip().lstrip("v").split("."))
    except Exception:
        return (0,)


def check_for_update() -> dict:
    """Consulta os Releases do GitHub e diz se ha uma versao mais recente do
    que APP_VERSION. Nunca rebenta -- devolve {"ok": False, "error": ...}
    em caso de falha (sem internet, repo errado, rate limit, etc.)."""
    try:
        url = f"https://api.github.com/repos/{GITHUB_REPO}/releases"
        req = urllib.request.Request(url, headers={"User-Agent": "OniXProtect"})
        with urllib.request.urlopen(req, timeout=8) as r:
            releases = json.loads(r.read())

        cur = _parse_version(APP_VERSION)
        valid, all_rel = [], []
        for rel in releases:
            if rel.get("draft") or rel.get("prerelease"):
                continue
            tag = rel.get("tag_name", "")
            m = (re.search(r"OniX ?Protect[-.]v(\d+\.\d+(?:\.\d+)?)", tag, re.I)
                 or re.search(r"(?:^|[^\d])(\d+\.\d+(?:\.\d+)?)(?:[^\d]|$)", tag)
                 or re.match(r"(\d+\.\d+(?:\.\d+)?)$", tag))
            if not m:
                continue
            vs, vt = m.group(1), _parse_version(m.group(1))
            all_rel.append((vt, vs, rel))
            if vt > cur:
                valid.append((vt, vs, rel))

        latest_known = None
        if all_rel:
            all_rel.sort(reverse=True)
            latest_known = all_rel[0][1]

        if not valid:
            return {"ok": True, "installed": APP_VERSION, "latest": latest_known, "update_available": False}

        valid.sort(reverse=True)
        lver, ldata = valid[0][1], valid[0][2]
        assets = ldata.get("assets", [])
        asset_obj = next(
            (a for a in assets
             if a["name"].endswith(".zip") and re.match(r"OniX ?Protect[-.]v", a["name"], re.I)),
            None)
        asset = asset_obj["browser_download_url"] if asset_obj else None
        asset_size = asset_obj.get("size") if asset_obj else None
        # Hash de integridade -- primeiro tenta um asset ".sha256" a acompanhar
        # o zip, senao procura uma linha "sha256: <hash>" nas notas da release.
        expected_sha256 = None
        sha_asset = next(
            (a["browser_download_url"] for a in assets if a["name"].lower().endswith(".sha256")), None)
        if sha_asset:
            try:
                req2 = urllib.request.Request(sha_asset, headers={"User-Agent": "OniXProtect"})
                with urllib.request.urlopen(req2, timeout=8) as r2:
                    txt = r2.read().decode("utf-8", errors="ignore")
                m2 = re.search(r"[0-9a-fA-F]{64}", txt)
                if m2:
                    expected_sha256 = m2.group(0).lower()
            except Exception:
                pass
        if not expected_sha256:
            m3 = re.search(r"sha-?256[:\s]+([0-9a-fA-F]{64})", ldata.get("body", "") or "", re.I)
            if m3:
                expected_sha256 = m3.group(1).lower()
        return {
            "ok": True, "installed": APP_VERSION, "latest": latest_known,
            "update_available": True, "version": lver, "asset_url": asset,
            "release_url": ldata.get("html_url"), "sha256": expected_sha256,
            "size": asset_size,
        }
    except Exception as e:
        return {"ok": False, "error": str(e), "installed": APP_VERSION}


def apply_update(asset_url: str, expected_sha256: str = None,
                  onixprotect_dir=None, system_pythonw: str = None) -> dict:
    """Descarrega o .zip do release, extrai, e cria um .bat que espera a app
    fechar, copia os ficheiros novos por cima de onixprotect_dir, reabre a
    app (via system_pythonw + onixprotect_gui.pyw) e limpa os temporarios.
    E preciso a app terminar (sys.exit) para o xcopy conseguir substituir os
    ficheiros em uso -- isso e feito pelo chamador depois de despoletar este
    .bat. Atualiza PROGRESS a medida que descarrega."""
    global PROGRESS
    PROGRESS = {"downloaded": 0, "total": 0, "active": True, "done": False, "error": None}
    try:
        if onixprotect_dir is None or system_pythonw is None:
            raise ValueError("apply_update precisa de onixprotect_dir e system_pythonw")

        tmp = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
        tmp_path = tmp.name
        tmp.close()
        req = urllib.request.Request(asset_url, headers={"User-Agent": "OniXProtect"})
        hasher = hashlib.sha256()
        with urllib.request.urlopen(req, timeout=120) as r:
            try:
                PROGRESS["total"] = int(r.headers.get("Content-Length", 0))
            except Exception:
                PROGRESS["total"] = 0
            with open(tmp_path, "wb") as f:
                while True:
                    chunk = r.read(8192)
                    if not chunk:
                        break
                    f.write(chunk)
                    hasher.update(chunk)
                    PROGRESS["downloaded"] += len(chunk)

        # Verificacao de integridade -- se ha um hash esperado (das notas da
        # release ou de um asset .sha256) e nao bate certo, aborta sem tocar
        # em nada. Protege contra download corrompido/adulterado em transito.
        if expected_sha256:
            actual = hasher.hexdigest().lower()
            if actual != expected_sha256.lower():
                os.unlink(tmp_path)
                PROGRESS["active"] = False
                PROGRESS["done"] = True
                PROGRESS["error"] = "sha256_mismatch"
                return {"ok": False, "error": f"SHA256 nao corresponde (esperado {expected_sha256[:12]}..., obtido {actual[:12]}...) -- download possivelmente corrompido ou adulterado."}

        extract_dir = tempfile.mkdtemp(prefix="onixupd_")
        with zipfile.ZipFile(tmp_path, "r") as zf:
            zf.extractall(extract_dir)
        os.unlink(tmp_path)

        # Lida com um eventual subpasta unica dentro do zip (padrao comum
        # dos zips gerados automaticamente pelo GitHub Releases).
        entries = os.listdir(extract_dir)
        content_dir = extract_dir
        if len(entries) == 1 and os.path.isdir(os.path.join(extract_dir, entries[0])):
            content_dir = os.path.join(extract_dir, entries[0])

        target_dir = str(onixprotect_dir)
        gui_pyw = str(onixprotect_dir / "onixprotect_gui.pyw")
        err_log = os.path.join(tempfile.gettempdir(), "onixprotect_upd_error.txt")
        lines = [
            "@echo off",
            "setlocal",
            "timeout /t 4 /nobreak > nul",
            f'xcopy /E /I /Y "{content_dir}\\*" "{target_dir}"',
            "if %errorlevel% neq 0 (",
            f'  echo [ERROR] xcopy failed >> "{err_log}"',
            ")",
            f'rd /s /q "{extract_dir}" > nul 2>&1',
            f'start "" "{system_pythonw}" "{gui_pyw}"',
            'del "%~f0"',
        ]
        bat = "\r\n".join(lines) + "\r\n"
        bat_path = os.path.join(tempfile.gettempdir(), "onixprotect_upd.bat")
        with open(bat_path, "w") as bf:
            bf.write(bat)

        subprocess.Popen(["cmd", "/c", bat_path], creationflags=subprocess.CREATE_NO_WINDOW)
        PROGRESS["active"] = False
        PROGRESS["done"] = True
        return {"ok": True}
    except Exception as e:
        PROGRESS["active"] = False
        PROGRESS["done"] = True
        PROGRESS["error"] = str(e)
        return {"ok": False, "error": str(e)}
