"""Assina o plugin testpyd com a chave privada do projeto."""
from pathlib import Path
from OniXProtectLoader import sign_plugin

PRIVATE_KEY = r"D:\Projectos\MyApps\OniXProtect\Data\Plugins\PluginKeyPrivate.pem"
PLUGIN_DIR = r"D:\Projectos\MyApps\OniXProtect\Data\Plugins\testpyd"

ok, err = sign_plugin(Path(PLUGIN_DIR), Path(PRIVATE_KEY))
if ok:
    print("✓ Plugin assinado com sucesso")
else:
    print(f"✗ Falha ao assinar: {err}")
