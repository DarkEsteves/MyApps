"""
OniXProtectLoader.py
====================
Assinatura e verificacao de plugins do OniXProtect.

Esquema hibrido Ed25519 + SHA-256:
- Assinatura Ed25519 do manifesto (plugin.json) -> plugin.sig
- SHA-256 de cada ficheiro do plugin -> campo "files" no manifesto

O loader (onixprotect_plugins.py) importa estas funcoes e verifica cada
plugin antes de o carregar. Se a verificacao falhar, o plugin e ignorado.
"""

import hashlib
import json
from pathlib import Path
from typing import Optional, Tuple

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives import serialization
from cryptography.exceptions import InvalidSignature

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------

SIGNATURE_FILENAME = "plugin.sig"
PUBLIC_KEY_FILENAME = "OniXProtect.pem"
PRIVATE_KEY_FILENAME = "PluginKeyPrivate.pem"

# Ficheiros a incluir no calculo de integridade (alem do manifesto)
TRACKED_EXTENSIONS = {".py", ".pyw", ".html", ".htm", ".js", ".css", ".json", ".pyd"}

# Ficheiros a ignorar no hash
IGNORED_FILES = {
    SIGNATURE_FILENAME,
    PUBLIC_KEY_FILENAME,
    PRIVATE_KEY_FILENAME,
    "plugin.json",
    ".git",
    "__pycache__",
    ".pyc",
}


# ---------------------------------------------------------------------------
# Gestao de chaves
# ---------------------------------------------------------------------------

def load_public_key(pem_path: Path) -> Ed25519PublicKey:
    """Carrega uma chave publica Ed25519 a partir de um ficheiro PEM."""
    pem_bytes = pem_path.read_bytes()
    return serialization.load_pem_public_key(pem_bytes)


def load_private_key(pem_path: Path) -> Ed25519PrivateKey:
    """Carrega uma chave privada Ed25519 a partir de um ficheiro PEM."""
    pem_bytes = pem_path.read_bytes()
    return serialization.load_pem_private_key(pem_bytes, password=None)


# ---------------------------------------------------------------------------
# Calculo de hashes SHA-2556
# ---------------------------------------------------------------------------


def compute_file_hash(filepath: Path) -> str:
    """Calcula o SHA-256 de um ficheiro e devolve o hex digest."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compute_plugin_hashes(plugin_dir: Path) -> dict:
    """Percorre os ficheiros de um plugin e calcula os respetivos SHA-256.

    Devolve um dicionario {relative_path: hash_hex} com todos os ficheiros
    relevantes do plugin (manifesto + codigo + assets).
    """
    hashes = {}
    for filepath in sorted(plugin_dir.rglob("*")):
        if not filepath.is_file():
            continue
        # Ignorar ficheiros irrelevantes
        if filepath.name in IGNORED_FILES:
            continue
        if filepath.suffix.lower() not in TRACKED_EXTENSIONS:
            continue
        rel_path = str(filepath.relative_to(plugin_dir))
        hashes[rel_path] = compute_file_hash(filepath)
    return hashes


# ---------------------------------------------------------------------------
# Assinatura Ed25519
# ---------------------------------------------------------------------------


def sign_manifest(manifest: dict, private_key: Ed25519PrivateKey) -> bytes:
    """Assina o manifesto (plugin.json) com Ed25519.

    O manifesto e primeiro serializado para JSON canonico (sort_keys=True,
    separators sem espacos) antes de ser assinado — assim o mesmo manifesto
    produz sempre a mesma assinatura independentemente de como foi formatado.
    """
    payload = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )
    return private_key.sign(payload)


def verify_manifest(
    manifest: dict, signature: bytes, public_key: Ed25519PublicKey
) -> bool:
    """Verifica a assinatura Ed25519 de um manifesto.

    Dev True se a assinatura e valida, False caso contrario.
    """
    payload = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )
    try:
        public_key.verify(signature, payload)
        return True
    except InvalidSignature:
        return False


# ---------------------------------------------------------------------------
# API de alto nivel
# ---------------------------------------------------------------------------


def sign_plugin(plugin_dir: Path, private_key_path: Path) -> Tuple[bool, str]:
    """Assina um plugin completo: calcula os hashes, atualiza o manifesto,
    assina-o e grava plugin.sig.

    Devolve (True, "") em caso de sucesso ou (False, mensagem_de_erro).
    """
    try:
        plugin_dir = Path(plugin_dir)
        manifest_path = plugin_dir / "plugin.json"
        if not manifest_path.exists():
            return False, f"plugin.json nao encontrado em {plugin_dir}"

        # Carregar manifesto
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

        # Calcular hashes e atualizar manifesto
        manifest["files"] = compute_plugin_hashes(plugin_dir)

        # Assinar
        private_key = load_private_key(Path(private_key_path))
        signature = sign_manifest(manifest, private_key)

        # Gravar manifesto atualizado
        manifest_path.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        # Gravar assinatura
        sig_path = plugin_dir / SIGNATURE_FILENAME
        sig_path.write_bytes(signature)

        return True, ""
    except Exception as e:
        return False, str(e)


def verify_plugin(
    plugin_dir: Path, public_key_path: Path
) -> Tuple[bool, str]:
    """Verifica a integridade e assinatura de um plugin.

    Passos:
    1. Ler plugin.json e plugin.sig
    2. Verificar assinatura Ed25519 com a chave publica
    3. Calcular hashes atuais e comparar com os registados no manifesto
    4. Devolver (True, "") se tudo OK, ou (False, motivo)

    O plugin so deve ser carregado se esta funcao devolver True.
    """
    try:
        plugin_dir = Path(plugin_dir)
        manifest_path = plugin_dir / "plugin.json"
        sig_path = plugin_dir / SIGNATURE_FILENAME

        if not manifest_path.exists():
            return False, "plugin.json em falta"
        if not sig_path.exists():
            return False, f"{SIGNATURE_FILENAME} em falta — plugin nao assinado"

        # Carregar manifesto e assinatura
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        signature = sig_path.read_bytes()

        # Verificar assinatura
        public_key = load_public_key(Path(public_key_path))
        if not verify_manifest(manifest, signature, public_key):
            return False, "assinatura Ed25519 invalida — plugin foi alterado"

        # Verificar hashes dos ficheiros
        expected_files = manifest.get("files", {})
        if not expected_files:
            return False, "manifesto sem hashes de ficheiros"

        actual_hashes = compute_plugin_hashes(plugin_dir)

        # Verificar que todos os ficheiros esperados estao presentes e integros
        for rel_path, expected_hash in expected_files.items():
            actual_hash = actual_hashes.get(rel_path)
            if actual_hash is None:
                return False, f"ficheiro em falta: {rel_path}"
            if actual_hash != expected_hash:
                return False, f"integridade comprometida: {rel_path}"

        # Verificar que nao ha ficheiros extra nao declarados
        for rel_path in actual_hashes:
            if rel_path not in expected_files:
                return False, f"ficheiro extra nao assinado: {rel_path}"

        return True, ""
    except Exception as e:
        return False, str(e)
