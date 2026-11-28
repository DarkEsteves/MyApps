from __future__ import annotations

import configparser
import ctypes
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
import urllib.parse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import webview
import yt_dlp

APP_NAME = "MediaForge"
API_PORT = 47821
ERROR_ALREADY_EXISTS = 183

if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).resolve().parent
    RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", APP_DIR))
else:
    APP_DIR = Path(__file__).resolve().parent
    RESOURCE_DIR = APP_DIR

DATA_DIR = APP_DIR / "Data"
LOG_DIR = DATA_DIR / "Logs"
INI_PATH = APP_DIR / "MediaForge.ini"
HTML_PATH = RESOURCE_DIR / "index.html"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger(APP_NAME)
logger.setLevel(logging.INFO)
_log_file = LOG_DIR / f"session_{datetime.now():%Y%m%d_%H%M%S}.log"
_handler = logging.FileHandler(_log_file, encoding="utf-8")
_handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
logger.addHandler(_handler)


def _crash_hook(exc_type, exc_value, exc_tb):
    logger.critical("Unhandled exception\n%s", "".join(traceback.format_exception(exc_type, exc_value, exc_tb)))


sys.excepthook = _crash_hook


def _tool(name: str) -> str:
    candidates = [
        APP_DIR / "tools" / f"{name}.exe",
        RESOURCE_DIR / "tools" / f"{name}.exe",
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    found = shutil.which(name)
    if found:
        return found
    raise FileNotFoundError(f"{name}.exe não foi encontrado na pasta tools.")


def _default_output() -> str:
    videos = Path.home() / "Videos" / "MediaForge"
    try:
        videos.mkdir(parents=True, exist_ok=True)
        return str(videos)
    except OSError:
        return str(APP_DIR / "Downloads")


def _load_config() -> dict[str, Any]:
    cfg = configparser.ConfigParser()
    defaults: dict[str, Any] = {
        "output_dir": _default_output(),
        "x": 120,
        "y": 80,
        "width": 1180,
        "height": 760,
        "maximized": False,
    }
    try:
        if INI_PATH.exists():
            cfg.read(INI_PATH, encoding="utf-8")
            section = cfg["app"] if cfg.has_section("app") else {}
            defaults["output_dir"] = section.get("output_dir", defaults["output_dir"])
            for key in ("x", "y", "width", "height"):
                defaults[key] = int(section.get(key, defaults[key]))
            defaults["maximized"] = str(section.get("maximized", "false")).lower() in ("1", "true", "yes")
    except Exception:
        logger.warning("Não foi possível ler o INI", exc_info=True)
    return defaults


CONFIG = _load_config()


def _save_config(window=None):
    try:
        cfg = configparser.ConfigParser()
        if window is not None:
            try:
                CONFIG["x"], CONFIG["y"] = window.x, window.y
                CONFIG["width"], CONFIG["height"] = window.width, window.height
            except Exception:
                pass
        cfg["app"] = {key: str(value) for key, value in CONFIG.items()}
        with INI_PATH.open("w", encoding="utf-8") as handle:
            cfg.write(handle)
    except Exception:
        logger.warning("Não foi possível guardar o INI", exc_info=True)


class JobState:
    def __init__(self):
        self.lock = threading.RLock()
        self.cancel = threading.Event()
        self.process: subprocess.Popen | None = None
        self.data: dict[str, Any] = {
            "state": "idle",
            "progress": 0.0,
            "speed": "",
            "eta": "",
            "title": "",
            "message": "Pronto.",
            "output": "",
            "error": "",
        }

    def update(self, **values):
        with self.lock:
            self.data.update(values)

    def snapshot(self) -> dict[str, Any]:
        with self.lock:
            return dict(self.data)


class _YTDLPLogger:
    """Encaminha os avisos do yt-dlp para o log de sessão (antes ficavam escondidos)."""

    def debug(self, msg: str) -> None:
        try:
            if msg.startswith("[debug]"):
                return
            logger.debug("yt-dlp: %s", _clean_text(msg)[:400])
        except Exception:
            pass

    def warning(self, msg: str) -> None:
        try:
            logger.warning("yt-dlp: %s", _clean_text(msg)[:400])
        except Exception:
            pass

    def error(self, msg: str) -> None:
        try:
            logger.error("yt-dlp: %s", _clean_text(msg)[:400])
        except Exception:
            pass


_YT_LOGGER = _YTDLPLogger()


def _has_audio(path: str) -> bool | None:
    """True/False se o ficheiro tem faixa de áudio; None se não foi possível verificar."""
    def _streams(probe_cmd: list[str]) -> list[str]:
        try:
            result = subprocess.run(probe_cmd, capture_output=True, text=True,
                                    creationflags=subprocess.CREATE_NO_WINDOW, timeout=90)
        except (OSError, subprocess.SubprocessError):
            return []
        return result.stderr.splitlines()

    try:
        ffmpeg = _tool("ffmpeg")
    except FileNotFoundError:
        return None
    try:
        ffprobe = _tool("ffprobe")
        args = [ffprobe, "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type", "-of", "csv=p=0"]
        try:
            result = subprocess.run(args, capture_output=True, text=True,
                                    creationflags=subprocess.CREATE_NO_WINDOW, timeout=90)
        except (OSError, subprocess.SubprocessError):
            result = None
        if result is not None and result.returncode == 0:
            return bool(result.stdout.strip())
    except FileNotFoundError:
        pass
    # fallback: parsing do stderr do ffmpeg -i à procura de "Stream ... Audio:"
    lines = _streams([ffmpeg, "-hide_banner", "-i", path])
    return any("Stream" in ln and "Audio" in ln for ln in lines)


STATE = JobState()


class Cancelled(Exception):
    pass


def _clean_text(value: Any) -> str:
    return str(value or "").replace("\x1b", "").strip()


def _progress_hook(data: dict[str, Any]):
    if STATE.cancel.is_set():
        raise Cancelled("Operação cancelada.")
    status = data.get("status")
    if status == "downloading":
        total = data.get("total_bytes") or data.get("total_bytes_estimate") or 0
        downloaded = data.get("downloaded_bytes") or 0
        progress = (downloaded / total * 100.0) if total else 0.0
        STATE.update(
            state="working",
            progress=round(progress, 1),
            speed=_clean_text(data.get("_speed_str")),
            eta=_clean_text(data.get("_eta_str")),
            message="A transferir o ficheiro…",
        )
    elif status == "finished":
        STATE.update(progress=100.0, message="A processar e converter…", speed="", eta="")


def _download_url(url: str, output_dir: Path, media_type: str, fmt: str, quality: str):
    ffmpeg_dir = str(Path(_tool("ffmpeg")).parent)
    # O YouTube exige um runtime JavaScript (deno/node/bun) para devolver TODOS os
    # formats — sem ele as faixas de áudio são omitidas e o download sai mudo.
    js_runtimes: dict[str, Any] = {}
    for runtime in ("node", "bun", "deno"):
        found = shutil.which(runtime)
        if found:
            js_runtimes = {runtime: {"path": found}}
            break
    if not js_runtimes:
        logger.warning("Sem runtime JS (node/deno/bun) disponível: alguns formatos do YouTube podem ficar em falta.")
    base_options: dict[str, Any] = {
        "outtmpl": str(output_dir / "%(title).180B [%(id)s].%(ext)s"),
        "ffmpeg_location": ffmpeg_dir,
        "js_runtimes": js_runtimes,
        "remote_components": ["ejs:github"],
        "noplaylist": True,
        "windowsfilenames": True,
        "progress_hooks": [_progress_hook],
        "logger": _YT_LOGGER,
        "quiet": True,
        "no_warnings": True,
        "retries": 5,
        "fragment_retries": 5,
        "concurrent_fragment_downloads": 4,
    }
    if media_type == "audio":
        codec_map = {"mp3": "mp3", "m4a": "m4a", "wav": "wav", "flac": "flac", "opus": "opus"}
        base_options.update({
            "format": "bestaudio/best",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": codec_map[fmt],
                "preferredquality": quality if fmt == "mp3" else "0",
            }],
        })
    else:
        height = {"best": None, "2160": 2160, "1440": 1440, "1080": 1080, "720": 720, "480": 480}.get(quality)
        selector = "bv*+ba/b" if height is None else f"bv*[height<={height}]+ba/b[height<={height}]"
        # Sem isto o yt-dlp prefere AV1 + Opus; Opus dentro de MP4/MOV fica MUDO nos
        # leitores do Windows. Para mp4/mov força H.264 + AAC (mantém a resolução máxima).
        if fmt in ("mp4", "mov"):
            base_options["format_sort"] = ["res", "vcodec:h264", "acodec:aac"]
        elif fmt == "webm":
            base_options["format_sort"] = ["res", "vcodec:vp9", "acodec:opus"]
        base_options.update({
            "format": selector,
            "merge_output_format": fmt,
            "postprocessors": [{"key": "FFmpegVideoConvertor", "preferedformat": fmt}],
        })
    with yt_dlp.YoutubeDL(base_options) as downloader:
        info = downloader.extract_info(url, download=True)
        STATE.update(title=_clean_text(info.get("title")))
    # Verificação pós-download: originou ficheiro sem faixa de áudio?
    final = ""
    for item in (info.get("requested_downloads") or []):
        final = item.get("filepath") or final
    if final and Path(final).is_file():
        has = _has_audio(final)
        if has is False:
            logger.warning("Download de %s terminou sem faixa de áudio.", final)
            STATE.update(audio_missing=True)
        else:
            STATE.update(audio_missing=False)


def _parse_duration(path: str) -> float:
    command = [_tool("ffmpeg"), "-hide_banner", "-i", path]
    result = subprocess.run(command, capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW)
    match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", result.stderr)
    if not match:
        return 0.0
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def _convert_local(source: str, output_dir: Path, media_type: str, fmt: str, quality: str):
    duration = _parse_duration(source)
    source_path = Path(source)
    output = output_dir / f"{source_path.stem}.{fmt}"
    counter = 2
    while output.exists():
        output = output_dir / f"{source_path.stem} ({counter}).{fmt}"
        counter += 1

    command = [_tool("ffmpeg"), "-y", "-i", source]
    if media_type == "audio":
        audio_args = {
            "mp3": ["-vn", "-c:a", "libmp3lame", "-b:a", f"{quality}k"],
            "m4a": ["-vn", "-c:a", "aac", "-b:a", "256k"],
            "wav": ["-vn", "-c:a", "pcm_s16le"],
            "flac": ["-vn", "-c:a", "flac"],
            "opus": ["-vn", "-c:a", "libopus", "-b:a", "192k"],
        }
        command += audio_args[fmt]
    else:
        height = {"2160": "2160", "1440": "1440", "1080": "1080", "720": "720", "480": "480"}.get(quality)
        if height:
            command += ["-vf", f"scale=-2:'min({height},ih)'" ]
        video_args = {
            "mp4": ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "192k"],
            "mkv": ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "192k"],
            "webm": ["-c:v", "libvpx-vp9", "-crf", "30", "-b:v", "0", "-c:a", "libopus"],
            "mov": ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "192k"],
        }
        command += video_args[fmt]
    command += ["-progress", "pipe:1", "-nostats", str(output)]
    STATE.update(output=str(output), title=source_path.name, message="A converter o ficheiro…")
    creationflags = subprocess.CREATE_NO_WINDOW
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, creationflags=creationflags)
    STATE.process = process
    try:
        assert process.stdout is not None
        for line in process.stdout:
            if STATE.cancel.is_set():
                process.terminate()
                raise Cancelled("Operação cancelada.")
            key, _, value = line.strip().partition("=")
            if key == "out_time_ms" and duration > 0 and value.isdigit():
                seconds = int(value) / 1_000_000
                STATE.update(progress=min(99.5, round(seconds / duration * 100, 1)))
        code = process.wait()
        if code != 0:
            raise RuntimeError(f"FFmpeg terminou com o código {code}.")
    except BaseException:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
        if output.exists() and output.stat().st_size == 0:
            output.unlink(missing_ok=True)
        raise
    finally:
        STATE.process = None


def _worker(payload: dict[str, Any]):
    try:
        output_dir = Path(payload["output_dir"]).expanduser().resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        CONFIG["output_dir"] = str(output_dir)
        _save_config()
        STATE.cancel.clear()
        STATE.update(state="working", progress=0.0, speed="", eta="", error="", output="", title="", message="A preparar…", audio_missing=False)
        if payload["mode"] == "url":
            _download_url(payload["source"], output_dir, payload["media_type"], payload["format"], payload["quality"])
        else:
            _convert_local(payload["source"], output_dir, payload["media_type"], payload["format"], payload["quality"])
        if STATE.cancel.is_set():
            raise Cancelled("Operação cancelada.")
        done_note = " A origem não tinha faixa de áudio." if STATE.snapshot().get("audio_missing") else ""
        STATE.update(state="done", progress=100.0, message="Concluído. O ficheiro foi guardado." + done_note)
        logger.info("Operação concluída: %s", payload)
    except Cancelled as exc:
        STATE.update(state="cancelled", message=str(exc), error="")
        logger.info("Operação cancelada")
    except Exception as exc:
        STATE.update(state="error", message="Não foi possível concluir.", error=str(exc))
        logger.exception("Falha na operação")


class Api:
    def choose_output(self):
        result = webview.windows[0].create_file_dialog(webview.FOLDER_DIALOG, directory=CONFIG["output_dir"])
        if result:
            selected = result[0] if isinstance(result, (list, tuple)) else result
            CONFIG["output_dir"] = str(selected)
            _save_config()
            return str(selected)
        return ""

    def choose_file(self):
        result = webview.windows[0].create_file_dialog(
            webview.OPEN_DIALOG,
            allow_multiple=False,
            file_types=("Vídeos e áudio (*.mp4;*.mkv;*.webm;*.mov;*.avi;*.m4v;*.mp3;*.m4a;*.wav;*.flac;*.ogg;*.opus)", "Todos os ficheiros (*.*)"),
        )
        if result:
            return str(result[0])
        return ""

    def start(self, payload):
        if STATE.snapshot()["state"] == "working":
            return {"ok": False, "error": "Já existe uma operação em curso."}
        source = str(payload.get("source", "")).strip()
        output_dir = str(payload.get("output_dir", "")).strip()
        if not source:
            return {"ok": False, "error": "Escolhe um ficheiro ou introduz um endereço."}
        if not output_dir:
            return {"ok": False, "error": "Escolhe a pasta de destino."}
        if payload.get("mode") == "url":
            parsed = urllib.parse.urlparse(source)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                return {"ok": False, "error": "O endereço introduzido não é válido."}
        elif not Path(source).is_file():
            return {"ok": False, "error": "O ficheiro selecionado não existe."}
        threading.Thread(target=_worker, args=(dict(payload),), daemon=True).start()
        return {"ok": True}

    def cancel(self):
        STATE.cancel.set()
        process = STATE.process
        if process and process.poll() is None:
            try:
                process.terminate()
            except Exception:
                logger.warning("Não foi possível terminar o FFmpeg", exc_info=True)
        return {"ok": True}

    def open_output(self):
        folder = Path(CONFIG["output_dir"])
        folder.mkdir(parents=True, exist_ok=True)
        os.startfile(folder)
        return {"ok": True}

    def initial(self):
        return {"output_dir": CONFIG["output_dir"], "version": "1.0.0"}


class Handler(BaseHTTPRequestHandler):
    def _json(self, code: int, data: dict[str, Any]):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        try:
            path = self.path.split("?", 1)[0]
            if path == "/api/health":
                self._json(200, {"status": "ok", "app": APP_NAME})
            elif path == "/api/status":
                self._json(200, STATE.snapshot())
            else:
                self._json(404, {"error": "not found"})
        except Exception as exc:
            logger.exception("Erro no pedido GET")
            self._json(500, {"error": str(exc)})

    def do_POST(self):
        try:
            if self.path == "/api/cancel":
                Api().cancel()
                self._json(200, {"ok": True})
            else:
                self._json(404, {"error": "not found"})
        except Exception as exc:
            logger.exception("Erro no pedido POST")
            self._json(500, {"error": str(exc)})

    def log_message(self, *_args):
        return


def _serve():
    server = ThreadingHTTPServer(("127.0.0.1", API_PORT), Handler)
    server.serve_forever()


def _single_instance():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    handle = kernel32.CreateMutexW(None, False, "MediaForge_SingleInstance_v1")
    if not handle or ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        ctypes.windll.user32.MessageBoxW(None, "O MediaForge já está aberto.", APP_NAME, 0x40)
        raise SystemExit(0)
    return handle


def main():
    _single_instance()
    if not HTML_PATH.exists():
        raise FileNotFoundError(f"Interface não encontrada: {HTML_PATH}")
    _tool("ffmpeg")
    threading.Thread(target=_serve, daemon=True).start()
    time.sleep(0.3)
    html = HTML_PATH.read_text(encoding="utf-8").replace("__API_PORT__", str(API_PORT))
    screen_w = ctypes.windll.user32.GetSystemMetrics(0)
    screen_h = ctypes.windll.user32.GetSystemMetrics(1)
    width = max(900, min(int(CONFIG["width"]), screen_w))
    height = max(620, min(int(CONFIG["height"]), screen_h))
    x = max(0, min(int(CONFIG["x"]), max(0, screen_w - width)))
    y = max(0, min(int(CONFIG["y"]), max(0, screen_h - height)))
    window = webview.create_window(APP_NAME, html=html, js_api=Api(), width=width, height=height, x=x, y=y, min_size=(860, 600))
    window.events.closed += lambda: _save_config(window)
    webview.start(debug=False)
    _save_config(window)


if __name__ == "__main__":
    main()
