# Scio Control Center

SCIO es la interfaz local del ecosistema QuasarPunk. Dorsett, una CyberDeck
basada en Raspberry Pi 5, es su primera plataforma física.

**v0.1.3 — Visual Alignment Redesign (Unreleased)** acerca el tablero a la
maqueta del propietario. La cabecera QuasarPunk y el reloj ocupan extremos
opuestos, cuatro widgets se apilan a la izquierda y ocho accesos con iconos
grandes se alinean en la zona inferior. El fondo botánico y los paneles
translúcidos se sirven localmente.

Los indicadores muestran lecturas reales y señalan cuándo falta un dato.
Samba, el diagnóstico de solo lectura y el espacio del futuro asistente
comparten la misma página. La arquitectura Flask y Waitress y el modelo
de seguridad se conservan.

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
