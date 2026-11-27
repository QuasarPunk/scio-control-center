# Scio Control Center

SCIO es la interfaz local del ecosistema QuasarPunk. Dorsett, una CyberDeck
basada en Raspberry Pi 5, es su primera plataforma física. GENESIS reúne un
dashboard, lanzadores de escritorio, archivos compartidos y diagnóstico de solo
lectura. La pantalla de asistente identifica a Dorsett como nodo local e indica
que la IA aún no está integrada.

La aplicación funciona offline. GitHub, WhatsApp Web y ChatGPT son enlaces
externos que requieren Internet. Scio escucha en **http://127.0.0.1:8080**.
Abre esa URL desde el navegador de la Raspberry, usando la pantalla HDMI o la
sesión VNC actual.

## Desarrollo

En Linux, con tu usuario habitual:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m app.main
```

En PowerShell:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m app.main
```

Para ejecutar las pruebas, usa el Python del entorno virtual con
`-m unittest discover -s tests -v`. Windows sirve para desarrollo web y mocks
de diagnóstico y lanzadores Linux.

- [Instalación y arranque](docs/INSTALLATION.md)
- [Arquitectura](docs/ARCHITECTURE.md)
- [Continuidad](docs/HANDOFF.md)
- [Hoja de ruta](ROADMAP.md)
- [Cambios](CHANGELOG.md)
