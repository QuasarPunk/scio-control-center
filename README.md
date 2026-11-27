# Scio Control Center

SCIO es la interfaz local del ecosistema QuasarPunk. Dorsett, una CyberDeck
basada en Raspberry Pi 5, es su primera plataforma física.

**v0.1.1 UI Refresh (Unreleased)** reúne los módulos de GENESIS en una sola
página desplazable. La cabecera muestra los datos básicos del equipo. Debajo
están las acciones rápidas con iconos locales, el diagnóstico de solo lectura,
el explorador de Samba y la sección de asistente y nodos. Esta última identifica
a Dorsett como nodo local e indica que la IA aún no está integrada.

La experiencia con Raspberry Pi y VNC motivó el aumento de tamaño del texto,
los controles y el espaciado. El cambio se concentra en la interfaz y conserva
los servicios del backend y el modelo de seguridad.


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
