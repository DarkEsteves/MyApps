"""
onixprotect_system.py
======================
Modulo SISTEMA do OniXProtect, isolado num ficheiro proprio -- mesmo
principio do onixprotect_updater.py (ver work.md, seccoes 40/43):
separacao fisica de um modulo antes de existir um loader generico de
plugins. Este ficheiro nao depende de mais nada do onixprotect_gui.py.

Uso a partir do onixprotect_gui.py:

    import onixprotect_system as system

    system.detect_hardware()      # utilizador, Windows, CPU, RAM, GPU
    system.get_realtime_stats()   # CPU/RAM/GPU/VRAM/rede ao vivo

Se um dia isto passar a viver dentro de Plugins/system/backend.py, a
unica mudanca necessaria e a forma como e importado -- a logica em si
nao muda.
"""

import os
import time
import subprocess

# ============================================================
# DETECAO DE HARDWARE (estatica, uma vez por pedido)
# ============================================================
def detect_hardware() -> dict:
    """Detecta utilizador, Windows, CPU, RAM, GPU."""
    import platform
    info = {}
    info["user"] = os.environ.get("USERNAME", "Desconhecido")
    info["computer"] = os.environ.get("COMPUTERNAME", "Desconhecido")
    try:
        info["windows"] = f"{platform.system()} {platform.release()} (build {platform.version()})"
    except Exception:
        info["windows"] = "Desconhecido"
    # CPU
    try:
        out = subprocess.check_output('wmic cpu get Name /format:csv', shell=True, text=True, timeout=5)
        lines = [l.strip() for l in out.strip().split('\n') if l.strip() and ',' in l][1:]
        info["cpu"] = lines[0].split(',')[1].strip() if lines else "Desconhecido"
    except:
        info["cpu"] = platform.processor() or "Desconhecido"
    try:
        import psutil
        info["cpu_cores"] = f"{psutil.cpu_count(logical=False)}C/{psutil.cpu_count(logical=True)}T"
        mem = psutil.virtual_memory()
        info["ram"] = f"{mem.total // (1024**3):.0f} GB"
    except:
        info["cpu_cores"] = f"{os.cpu_count() or '?'}T"
        info["ram"] = "?"
    # GPU
    gpus = []
    try:
        out = subprocess.check_output('wmic path Win32_VideoController get Name,AdapterRAM /format:csv', shell=True, text=True, timeout=5)
        rows = [l.strip() for l in out.strip().split('\n') if l.strip()]
        if rows:
            # wmic /format:csv ordena as colunas alfabeticamente pelo nome da
            # propriedade (AdapterRAM antes de Name), nao pela ordem pedida --
            # por isso vamos pelo cabecalho real, em vez de indices fixos.
            header = [h.strip() for h in rows[0].split(',')]
            idx_name = header.index("Name") if "Name" in header else None
            idx_ram = header.index("AdapterRAM") if "AdapterRAM" in header else None
            for l in rows[1:]:
                parts = l.split(',')
                if idx_name is None or idx_name >= len(parts) or not parts[idx_name].strip():
                    continue
                name = parts[idx_name].strip()
                vram_bytes = None
                if idx_ram is not None and idx_ram < len(parts):
                    try: vram_bytes = int(parts[idx_ram].strip())
                    except: vram_bytes = None
                # O AdapterRAM do WMI e um DWORD de 32 bits -- satura nos ~4GB
                # em qualquer GPU (independente do fabricante) com mais VRAM
                # que isso. Para placas modernas (>=4GB), ir buscar o valor
                # certo ao registo (qwMemorySize, 64 bits).
                reg_bytes = _gpu_vram_from_registry(name)
                if reg_bytes:
                    vram_bytes = reg_bytes
                vram = f"{vram_bytes // (1024**3):.0f} GB" if vram_bytes else "?"
                gpus.append({"name": name, "vram": vram})
    except: pass
    info["gpus"] = gpus if gpus else [{"name": "Nao detectada", "vram": "?"}]

    global _gpu_vram_total_gb_cache
    for g in info["gpus"]:
        try:
            _gpu_vram_total_gb_cache = float(g["vram"].split()[0])
            break
        except Exception:
            pass
    return info


def _gpu_vram_from_registry(gpu_name: str):
    """O WMI Win32_VideoController.AdapterRAM e um DWORD de 32 bits -- em
    Windows, satura/embrulha para qualquer GPU com 4GB+ de VRAM, seja AMD,
    NVIDIA ou Intel. O valor correto (64 bits) mora no registo, na chave da
    classe dos adaptadores de video, campo HardwareInformation.qwMemorySize.
    Percorre as subchaves 0000, 0001, ... a procurar a que corresponde a
    esta GPU pelo nome (DriverDesc)."""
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


_gpu_vram_total_gb_cache = None
_net_last = {"t": 0.0, "recv": 0, "sent": 0}


# ============================================================
# STATS EM TEMPO REAL (chamado a cada tick pelo frontend)
# ============================================================
def get_realtime_stats() -> dict:
    """CPU/RAM/rede sao sempre fiaveis (via psutil). GPU e melhor-esforco:
    tenta nvidia-smi primeiro (NVIDIA), senao cai para o typeperf do Windows
    (funciona com qualquer fabricante com driver WDDM, mas e mais lento e
    por vezes falha) -- se nada resultar, fica a None e o frontend mostra "—"."""
    global _net_last
    import psutil
    stats = {}
    try:
        stats["cpu_percent"] = psutil.cpu_percent(interval=0.2)
    except Exception:
        stats["cpu_percent"] = None
    try:
        mem = psutil.virtual_memory()
        stats["ram_percent"] = mem.percent
        stats["ram_used_gb"] = mem.used / (1024 ** 3)
        stats["ram_total_gb"] = mem.total / (1024 ** 3)
    except Exception:
        stats["ram_percent"] = stats["ram_used_gb"] = stats["ram_total_gb"] = None

    gpu_percent = vram_used_gb = vram_total_gb = None
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"],
            timeout=3, text=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        parts = out.strip().split("\n")[0].split(",")
        gpu_percent = float(parts[0].strip())
        vram_used_gb = float(parts[1].strip()) / 1024
        vram_total_gb = float(parts[2].strip()) / 1024
    except Exception:
        try:
            out = subprocess.check_output(
                'typeperf "\\GPU Engine(*)\\Utilization Percentage" -sc 1',
                shell=True, timeout=5, text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            rows = [r for r in out.strip().split("\n") if r.strip()]
            if len(rows) >= 3:
                values = rows[2].split(",")[1:]
                total = 0.0
                for v in values:
                    v = v.strip().strip('"')
                    try: total += float(v)
                    except Exception: pass
                gpu_percent = min(total, 100.0)
        except Exception:
            pass

        # VRAM em uso -- contador generico do Windows (DXGI), populado pelo
        # driver seja qual for o fabricante (AMD/NVIDIA/Intel), ao contrario
        # do nvidia-smi que so existe em placas NVIDIA.
        try:
            out = subprocess.check_output(
                'typeperf "\\GPU Adapter Memory(*)\\Dedicated Usage" -sc 1',
                shell=True, timeout=5, text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            rows2 = [r for r in out.strip().split("\n") if r.strip()]
            if len(rows2) >= 3:
                values2 = rows2[2].split(",")[1:]
                used_bytes = 0.0
                for v in values2:
                    v = v.strip().strip('"')
                    try: used_bytes += float(v)
                    except Exception: pass
                vram_used_gb = used_bytes / (1024 ** 3)
                if _gpu_vram_total_gb_cache:
                    vram_total_gb = _gpu_vram_total_gb_cache
        except Exception:
            pass
    stats["gpu_percent"] = gpu_percent
    stats["vram_used_gb"] = vram_used_gb
    stats["vram_total_gb"] = vram_total_gb

    # Rede: delta desde a ultima chamada (nao bloqueia com sleep -- usa o
    # tempo real decorrido entre pedidos consecutivos do frontend).
    try:
        now = time.time()
        io = psutil.net_io_counters()
        prev = _net_last
        dt = now - prev["t"]
        if prev["t"] and dt > 0:
            stats["net_down_kbps"] = max(0.0, (io.bytes_recv - prev["recv"]) / dt / 1024)
            stats["net_up_kbps"] = max(0.0, (io.bytes_sent - prev["sent"]) / dt / 1024)
        else:
            stats["net_down_kbps"] = stats["net_up_kbps"] = None
        _net_last = {"t": now, "recv": io.bytes_recv, "sent": io.bytes_sent}
    except Exception:
        stats["net_down_kbps"] = stats["net_up_kbps"] = None

    return stats

def GET_ROUTES(ctx=None):
    """Rotas HTTP que o plugin regista na GUI: path -> funcao() -> dict JSON."""
    return {
        "/api/hardware": detect_hardware,
        "/api/stats": get_realtime_stats,
    }
