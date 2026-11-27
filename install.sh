#!/usr/bin/env bash
set -euo pipefail

case "${1:-}" in
  --help|-h)
    cat <<'HELP'
Uso: bash install.sh [--check | --help]
  --check   Comprueba requisitos locales sin instalar ni descargar.
  --help    Muestra esta ayuda.
Sin opciones, prepara Scio y su servicio systemd de usuario.
La descarga inicial de dependencias requiere autorización.
HELP
    exit 0 ;;
  --check|"") ;;
  *) echo "Opción desconocida. Usa --help." >&2; exit 2 ;;
esac
if (( $# > 1 )); then
  echo "Usa una sola opción." >&2
  exit 2
fi

if [[ "$(uname -s)" != Linux || "$EUID" == 0 ]]; then
  echo "Ejecuta el instalador en Linux con tu usuario gráfico, sin root." >&2
  exit 1
fi

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
root=$PWD
export PYTHONDONTWRITEBYTECODE=1
if ! command -v python3 >/dev/null ||
   ! python3 -c 'import sys, venv, ensurepip; assert sys.version_info >= (3, 11)' 2>/dev/null; then
  echo "Se requiere Python 3.11 o posterior y python3-venv con ensurepip." >&2
  exit 1
fi
if ! command -v systemctl >/dev/null || ! systemctl --user show-environment >/dev/null 2>&1; then
  echo "Se requiere una sesión con systemd de usuario disponible." >&2
  exit 1
fi

deps_ready() {
  [[ -x .venv/bin/python ]] &&
    .venv/bin/python -c 'from importlib.metadata import version; from pathlib import Path
import flask, waitress
assert all(version(name) == expected for name, expected in
           (line.split("==", 1) for line in Path("requirements.txt").read_text().splitlines()))' 2>/dev/null &&
    .venv/bin/python -m pip check >/dev/null 2>&1
}

if [[ "${1:-}" == --check ]]; then
  echo "Python, venv y systemd de usuario disponibles."
  if deps_ready; then echo "Dependencias de Scio disponibles."
  else echo "El instalador solicitará permiso para descargar las dependencias de Scio."; fi
  if ! command -v xdg-open >/dev/null; then
    echo "xdg-open no está disponible. Los lanzadores asociados quedarán deshabilitados."
  fi
  exit 0
fi

if ! deps_ready; then
  printf '¿Descargar dependencias de Scio con pip? [s/N] '
  read -r answer || answer=
  case "$answer" in
    s|S|si|SI|sí|Sí) ;;
    *) echo "Instalación cancelada."; exit 1 ;;
  esac
  python3 -m venv .venv
  .venv/bin/python -m pip install -r requirements.txt
  deps_ready || { echo "Las dependencias de Scio no quedaron disponibles." >&2; exit 1; }
fi

if [[ ! -e config/scio.json && ! -L config/scio.json ]]; then
  (umask 077; set -o noclobber; cat config/scio.example.json > config/scio.json)
fi
.venv/bin/python -c 'from app.main import create_app; create_app()'

unit_dir="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
mkdir -p -- "$unit_dir"
python3 - "$root" "$unit_dir" <<'PY'
import sys
from pathlib import Path

root, directory = map(Path, sys.argv[1:])
template = (root / "deployment/systemd/scio.service.in").read_text(encoding="utf-8")
unit = directory / "scio.service"
if unit.is_symlink():
    raise SystemExit(f"Se conservó el enlace existente: {unit}")
path = str(root).replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%").replace("$", "$$")
if any(ord(char) < 32 for char in path):
    raise SystemExit("La ruta del proyecto contiene caracteres de control.")
contents = template.replace("@ROOT@", path).replace("@WORKDIR@", str(root).replace("%", "%%"))
with unit.open("x" if not unit.exists() else "r", encoding="utf-8") as stream:
    if stream.writable():
        stream.write(contents)
    elif stream.read() != contents:
        raise SystemExit(f"Se conservó la unidad existente: {unit}. Revisa la plantilla antes de actualizarla.")
PY
systemctl --user daemon-reload
echo "Servicio preparado. Inicia Scio con systemctl --user start scio.service."
echo "Consulta docs/INSTALLATION.md para activar el arranque persistente y la apertura en labwc."
