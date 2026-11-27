#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."

# Se ejecuta desde labwc con el entorno de la sesión gráfica.
.venv/bin/python -c 'from app.services.launcher import graphical_session; raise SystemExit(not graphical_session())'
variables=()
for name in WAYLAND_DISPLAY DISPLAY XAUTHORITY XDG_CURRENT_DESKTOP XDG_SESSION_TYPE DBUS_SESSION_BUS_ADDRESS; do
  [[ -v "$name" ]] && variables+=("$name")
done
if (( ${#variables[@]} )); then
  systemctl --user import-environment "${variables[@]}"
fi
systemctl --user restart scio.service

.venv/bin/python - <<'PY'
import json
import time
from pathlib import Path
from urllib.request import ProxyHandler, build_opener
from app.main import ORIGIN
from app.services.launcher import launch

http = build_opener(ProxyHandler({}))
deadline = time.monotonic() + 20
while time.monotonic() < deadline:
    try:
        with http.open(ORIGIN + "/salud", timeout=2) as response:
            if json.load(response) == {"service": "scio"}:
                break
    except (OSError, ValueError):
        pass
    time.sleep(0.5)
else:
    raise SystemExit("Scio no respondió en localhost.")

error = launch("browser", Path.home())
if error:
    raise SystemExit(error)
PY
