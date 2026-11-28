"""
onixprotect_header.py
======================
Cabecalho dos terminais (ShielD/WatCher) do OniXProtect.

A ASCII art, o titulo, o subtitulo e o separador vem TODOS do codigo do
chamador. Nao ha leitura nem escrita de ficheiros: os antigos
Data\\Docs\\<key>_ascii.txt e Data\\Docs\\<key>_header.json foram
removidos.

Porque: o titulo/subtitulo sao resolvidos em runtime pelo CLI_LANG do
modulo, logo seguem a lingua activa. Guardados em ficheiro ficavam
congelados na lingua da primeira execucao -- mudar de PT para EN no
configurador nao mudava o cabecalho. A arte tambem deixou de poder
divergir entre o codigo e um ficheiro externo.

A altura vertical do cabecalho impresso segue sempre o numero de linhas
da arte passada pelo chamador -- nunca um valor fixo.

Uso a partir do shield.py / watcher.py (em Data/Plugins/<nome>/):

    import onixprotect_header as header

    header.print_header(DEFAULT_SHIELD_ASCII, {"title": ..., "separator_width": 60})
"""

DEFAULT_META = {
    "title": "",
    "subtitle": "",
    "separator_char": "-",
    "separator_width": 0,
}


def print_header(default_ascii: str, default_meta: dict) -> dict:
    """Imprime o cabecalho completo (ASCII art + titulo/subtitulo +
    separador). Tudo vem dos argumentos -- nao toca em disco."""
    meta = {**DEFAULT_META, **(default_meta or {})}

    art = (default_ascii or "").rstrip("\n")
    if art:
        print(art)

    line = " ".join(x for x in (meta.get("title", ""), meta.get("subtitle", "")) if x)
    if line:
        print(line)

    sep_char = (meta.get("separator_char") or "-")[:1] or "-"
    try:
        sep_width = int(meta.get("separator_width") or 0)
    except (TypeError, ValueError):
        sep_width = 0
    if sep_width > 0:
        print(sep_char * sep_width, flush=True)

    return {"ascii": art, **meta}


# --- Sistema de ficheiros do header: DESACTIVADO (mantido para referencia) ---
#
# O load_header() abaixo criava Data\Docs\<key>_ascii.txt e <key>_header.json
# na primeira execucao e, a partir dai, o ficheiro mandava sobre o codigo. O
# print_header() chamava-o e usava o que ele devolvia.
#
# Desactivado a pedido (2026-09-20): o <key>_header.json congelava o titulo na
# lingua em que foi criado, logo mudar PT<->EN no configurador nao mudava o
# cabecalho do terminal. Os ficheiros foram apagados e o print_header passou a
# receber tudo por argumento.
#
# Para reverter: repor os imports (sys, json, pathlib.Path), descomentar o
# load_header(), e no print_header substituir as linhas que leem de `meta` por
# `h = load_header(headers_dir, key, default_ascii, default_meta)` -- o que
# obriga a voltar a passar `headers_dir` e `key` nos chamadores
# (Data\Plugins\shield e Data\Plugins\watcher).
#
# import sys
# import json
# from pathlib import Path
#
# def load_header(headers_dir: Path, key: str, default_ascii: str, default_meta: dict) -> dict:
#     """Devolve {"ascii": str, "title": str, "subtitle": str,
#     "separator_char": str, "separator_width": int} para o terminal 'key'
#     (ex: 'shield', 'watcher'). Cria os 2 ficheiros com os defaults se
#     ainda nao existirem. Nunca rebenta a app -- em caso de erro a
#     ler/escrever, avisa no terminal (stderr) e cai nos defaults passados
#     pelo chamador, para o problema ficar visivel em vez de desaparecer."""
#     try:
#         headers_dir.mkdir(parents=True, exist_ok=True)
#     except Exception as e:
#         print(f"[!] onixprotect_header: nao consegui criar {headers_dir}: {e}", file=sys.stderr, flush=True)
#
#     ascii_file = headers_dir / f"{key}_ascii.txt"
#     meta_file = headers_dir / f"{key}_header.json"
#     meta_defaults = {**DEFAULT_META, **default_meta}
#
#     if not ascii_file.exists():
#         try:
#             ascii_file.write_text(default_ascii, encoding="utf-8")
#         except Exception as e:
#             print(f"[!] onixprotect_header: nao consegui criar {ascii_file}: {e}", file=sys.stderr, flush=True)
#     if not meta_file.exists():
#         try:
#             meta_file.write_text(json.dumps(meta_defaults, ensure_ascii=False, indent=2), encoding="utf-8")
#         except Exception as e:
#             print(f"[!] onixprotect_header: nao consegui criar {meta_file}: {e}", file=sys.stderr, flush=True)
#
#     try:
#         ascii_art = ascii_file.read_text(encoding="utf-8")
#     except Exception:
#         ascii_art = default_ascii
#
#     try:
#         meta = {**meta_defaults, **json.loads(meta_file.read_text(encoding="utf-8"))}
#     except Exception:
#         meta = dict(meta_defaults)
#
#     return {"ascii": ascii_art, **meta}
# --- Fim ---
