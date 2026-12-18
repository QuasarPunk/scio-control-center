# Scio Control Center

SCIO es la interfaz local del ecosistema QuasarPunk. Dorsett, una CyberDeck
basada en Raspberry Pi 5, es su primera plataforma física.

**v0.1.4 — Desktop Launcher (Unreleased)** permite abrir el tablero en una
ventana de escritorio. La cabecera QuasarPunk y el reloj ocupan extremos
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

## Abrir Scio como aplicación

En Windows x86-64, haz doble clic en **`dist\Scio.exe`**. Puedes copiar
ese único archivo a otra carpeta. Necesita Microsoft Edge WebView2 Runtime
y .NET Framework para Windows Forms. Una vez instalados, el tablero funciona
sin Internet, Python, editor ni consola. En Linux, abre **`dist/Scio`** como
ejecutable desde el gestor de archivos de tu sesión gráfica, sin root.

La ventana **Scio — QuasarPunk Control Center** guarda el tamaño al cerrar.
Solo se admite una ventana por usuario. Si Scio ya escucha en 127.0.0.1:8080,
el lanzador comprueba la respuesta JSON de `/salud` y sus cabeceras antes
de abrirlo. Esta comprobación identifica un servicio compatible, sin
autenticar el proceso local. Si otro servicio ocupa el puerto, se muestra
un aviso. Si está libre, el lanzador inicia Waitress y espera a que responda.

Al cerrar la ventana se detiene únicamente el servidor iniciado en esa
sesión. Los programas que abriste desde el tablero y el servicio previo
siguen activos. En Dorsett puedes seguir usando **systemd, labwc y el
navegador** con el instalador habitual.

### Configuración opcional

Con servidor propio, el ejecutable usa el ejemplo incluido. Para personalizar
`shared_directory`, copia [el ejemplo](config/scio.example.json) como
`scio.json` en el directorio del usuario y especifica una ruta absoluta.

- En Windows se utiliza `%LOCALAPPDATA%\Scio\`.
- En Linux se utiliza `$XDG_CONFIG_HOME/scio/` o `~/.config/scio/`.

El mismo directorio contiene `window.json` y `desktop.lock`. El bloqueo
se libera automáticamente aunque el archivo permanezca. Un servidor
preexistente conserva su propia configuración.

### Compilar en cada plataforma

Solo se necesita la terminal para compilar y hacer pruebas. Usa Python de
64 bits (3.11 o posterior recomendado) en la plataforma de destino. La
primera compilación puede requerir Internet para descargar dependencias.
Los scripts usan [desktop.spec](desktop.spec) en modo onefile y empaquetan
los recursos locales y únicamente la configuración de ejemplo.

**Windows x86-64** con Python disponible como `python` en PowerShell

```powershell
.\build-windows.ps1
```

El script crea o utiliza `.venv` y genera `dist\Scio.exe`. El icono se
convierte desde el SVG original durante la compilación.

**Linux x86-64 o ARM64** desde la raíz del repositorio

```bash
bash build-linux.sh
```

Usa un sistema con Python, venv, binutils y PyGObject. Se necesitan GTK 3,
WebKitGTK 4.1, sus datos de introspección y soporte SVG. En Debian, comprueba
los paquetes `python3-venv`, `binutils`, `python3-gi`, `gir1.2-gtk-3.0`,
`gir1.2-webkit2-4.1` y `librsvg2-common`. El script crea `.venv-desktop`
con acceso a los paquetes del sistema y genera `dist/Scio`. Conserva las
bibliotecas gráficas y los procesos auxiliares de WebKitGTK instalados en
el equipo destino. Compila por separado en cada arquitectura y distribución
compatible. Para Raspberry Pi 5 usa un sistema ARM64.

### Validación

Se probó el ejecutable en Windows 11 x86-64. Con la aplicación cerrada y
el puerto libre, `.\tests\desktop-windows.ps1` abre la ventana desde otra
carpeta, prueba el segundo inicio, comprueba recursos y verifica el cierre.
Usa `-ExistingServer` si ya hay un servidor Scio de prueba. Las compilaciones
Linux y la prueba física en Dorsett siguen pendientes. Consulta el
[registro de pruebas](docs/HANDOFF.md).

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
