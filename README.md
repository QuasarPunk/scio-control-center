# Scio Control Center

**v0.2.0 HERMES — Universal Control Center (Unreleased)**

Scio reúne indicadores y accesos locales en Windows, Linux y Raspberry Pi
con Dorsett. El panel QuasarPunk mantiene sus cuatro widgets, ocho accesos
y recursos gráficos offline. Funciona en **http://127.0.0.1:8080** con
Waitress bajo el usuario de escritorio, sin administrador ni root.

«Actualizar indicadores» obtiene CPU, RAM, tiempo de actividad, temperatura
si hay sensor compatible, interfaces y almacenamiento. Una IPv4 activa
indica red local. Internet solo se indica si Windows aporta evidencia.
Scio no hace consultas externas para probar la conexión. GitHub, WhatsApp
Web y ChatGPT requieren Internet y se abren por iniciativa del usuario.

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

Copia [el ejemplo](config/scio.example.json) como `scio.json` si necesitas
personalizar el panel. Reinicia el servidor después de editarlo.

- Windows usa `%LOCALAPPDATA%\Scio\`.
- Linux usa `$XDG_CONFIG_HOME/scio/` o `~/.config/scio/`.
- El servidor iniciado con `python -m app.main` o systemd conserva la
  prioridad del antiguo `config/scio.json` si existe. El lanzador prioriza
  su archivo de usuario. No se fusionan ni sobrescriben configuraciones.

Ejemplo para Windows, con nombres y servidores de muestra

```json
{
  "alias": "Estación",
  "directories": {
    "Documentos": "~/Documents",
    "Descargas": "~/Downloads",
    "Escritorio": "~/Desktop",
    "Trabajo": "D:/Trabajo"
  },
  "shares": {
    "Dorsett HOME": "//servidor-home/datos",
    "Dorsett NOMAD": "//servidor-nomad/datos"
  },
  "preferred_apps": {"terminal": "powershell"},
  "panel": {"Interfaces": true, "Unidades": true}
}
```

Adapta las rutas a carpetas existentes. Cada entrada autoriza **lectura y
descarga web** de su árbol. Sin configuración el explorador web queda vacío.
Se admite la clave anterior `shared_directory`. Usa rutas absolutas o `~/`,
UNC o subcarpetas de unidades asignadas en Windows y recursos ya montados
en Linux. Las credenciales se gestionan en el sistema operativo. Detectar
un recurso no lo autoriza. El botón del área Archivos abre la ubicación
seleccionada. El acceso rápido abre la red o el recurso compartido seleccionado.

En Windows se prefiere Windows Terminal si existe. El valor `powershell` abre
PowerShell directamente. En Linux puedes preferir, por ejemplo,
`{"terminal":"konsole","files":"thunar","browser":"firefox"}` dentro de
`preferred_apps`. Solo se eligen programas del catálogo. En Raspberry Pi,
`dorsett-network` activa la integración y `"dorsett": true` o `false` permite
indicarla explícitamente. En `panel`, usa `false` para ocultar un detalle.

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
