#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
case "$(uname -sm)" in
    "Linux x86_64"|"Linux aarch64") ;;
    *) echo "Se necesita Linux x86-64 o ARM64." >&2; exit 1 ;;
esac
python3 -m venv --system-site-packages .venv-desktop
python=.venv-desktop/bin/python
"$python" -c 'import gi, sys
assert sys.maxsize > 2**32, "Se necesita Python de 64 bits"
gi.require_version("Gtk", "3.0")
gi.require_version("WebKit2", "4.1")
from gi.repository import Gtk, WebKit2'
"$python" -m pip install -r requirements-desktop.txt
"$python" -m PyInstaller --noconfirm desktop.spec
echo "$PWD/dist/Scio"
