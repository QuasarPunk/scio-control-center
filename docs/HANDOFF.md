# Continuidad

## v0.2.0 HERMES — Universal Control Center (Unreleased)

Inicio en main limpia sobre Windows 11 sin elevación. psutil instalado en .venv.
Suite previa tras integrar el panel, 16 aprobadas y un symlink omitido por permisos.
Detectadas dos unidades y adaptadores Wi-Fi y Ethernet. Se ajustó la consulta
del navegador para usar AssocQueryStringW. Linux y ARM64 sin equipo físico.

### Verificación final en Windows 11 x86-64

- Python de .venv, unittest discover -s tests, 28 aprobadas, 0 fallos y 1
  omitida por falta de permiso para crear symlinks. Junction, traversal,
  Host, Origin, CSRF y selección de raíces aprobados. Linux, Raspberry Pi
  ARM64 y modos de Dorsett se cubrieron mediante simulaciones.
- pip check, bash -n install.sh y git diff --check correctos.
  build-windows.ps1 y desktop.spec generaron dist/Scio.exe. La prueba
  desktop-windows.ps1 comprobó WebView2, indicadores, recursos, bloqueo de
  duplicados y cierre de ocho procesos tanto con servidor propio como previo.
  El servidor independiente sobrevivió al cierre de la ventana. Al terminar
  el ensayo no quedaban procesos Scio ni escucha en 8080.
- Se detectaron los cinco lanzadores locales. La revisión automática bloqueó
  la comprobación interactiva de Explorer con una carpeta temporal sin
  especificar la causa. Se verificaron el POST y los argumentos con mocks.
  Faltan la apertura física de aplicaciones y los recursos SMB reales.
  Sin evidencia de temperatura en este equipo.
- Siguiente paso pendiente de validación manual en Windows, probar los accesos
  y una carpeta SMB autorizada. Compilar y probar en Linux y Dorsett ARM64
  con systemd, labwc y redes HOME, MOBILE y NOMAD antes de publicar.

## v0.1.4 — Desktop Launcher (Unreleased)

Recuperación en main. La sesión interrumpida dejó desktop.py con Waitress
en un hilo y pywebview, dos pruebas, requirements-desktop.txt, exclusiones
de Git y una primera compilación local sin validación gráfica completa.
Se conservan esos avances. El prototipo rechazaba todo puerto ocupado y
abría la ventana sin comprobar la salud. Siguiente paso, validar el servicio,
separar la propiedad del servidor de la ventana y probar el ejecutable.

Primera verificación en Windows x86-64. Se abrió la compilación desde
la carpeta temporal y se revisó una captura de la ventana con WebView2.
El tablero, la salud, CSS, JavaScript y el icono devolvieron HTTP 200.
Tras el cierre desaparecieron ambos procesos de Scio y los seis de WebView2
observados. Se amplió unittest con pruebas de reutilización, bloqueo y
fallos de arranque. Falta repetir la prueba gráfica con el binario final.

### Verificación final en Windows 11 x86-64

- Python 3.13 del entorno virtual, pywebview 6.2.1 y PyInstaller 6.22.3.
  `.\build-windows.ps1` produjo `dist\Scio.exe` en modo onefile, subsistema
  gráfico x64. El archivo incluye los templates, CSS, JS, SVG, el ICO
  generado desde quasar.svg y solo scio.example.json como configuración.
- `.venv/Scripts/python.exe -m unittest discover -s tests -v` ejecutó
  17 pruebas. Pasaron 16 y se omitió la de enlaces simbólicos por permisos.
  Pasaron las de junctions, protecciones HTTP, rutas, lanzadores, bloqueo
  de duplicados, errores de salud y ventana, puerto ajeno y reutilización.
- `.\tests\desktop-windows.ps1` pasó con puerto libre y con
  `-ExistingServer` frente a un Waitress independiente de la ventana.
  La apertura fue automática desde otro directorio. La segunda apertura
  mostró un aviso. Salud, tablero y cinco recursos respondieron HTTP 200.
  En cada caso se cerraron los ocho procesos observados de Scio y WebView2.
  El puerto propio se liberó y el servidor externo conservó su PID y salud.
- La automatización de la interfaz de Windows verificó maximizar, minimizar,
  restaurar y cambiar el tamaño a 960 × 660. La apertura se hizo con
  Start-Process. Queda sin comprobar el doble clic físico del propietario.
- No se cambió el frontend, el servicio, labwc ni la configuración de Dorsett.
  Los scripts y requisitos nativos figuran en [README](../README.md).

**Pendiente en Linux.** Pasó `bash -n build-linux.sh`. En este entorno de
Windows no se compilaron binarios Linux. El siguiente paso es ejecutar
`bash build-linux.sh` por separado en x86-64 y ARM64 con GTK 3 y WebKitGTK
4.1. En Dorsett, probar primero con el servicio activo desde HDMI y VNC,
confirmar que sigue operativo después del cierre y verificar los programas
externos y descargas sin Internet. Mantener Unreleased hasta validarlo.

## v0.1.3 — Visual Alignment Redesign (Unreleased)

Se comparó el tablero con la maqueta local del propietario. La composición
recupera la cabecera izquierda, el reloj independiente a la derecha, cuatro
widgets verticales y los accesos alineados en la zona inferior. Los ocho
accesos ocupan dos filas. La temperatura del equipo acompaña al reloj y los
widgets representan la conectividad, el nodo, RAM, CPU y almacenamiento.
Flask, Waitress y el modelo de seguridad se conservan.

En Windows, unittest registró nueve pruebas aprobadas y una omitida por
permisos de symlinks. Pasaron las comprobaciones de junctions, descargas,
rutas confinadas, Host, Origin, CSRF y lanzadores cerrados. Se verificó con
una muestra controlada que los medidores usan los valores de CPU y RAM y
que el tablero muestra el modo y la temperatura recibidos. En una instancia
aislada de Waitress, salud, el tablero y las rutas de los módulos respondieron
HTTP 200. Chrome headless verificó carga offline y reloj con ventanas
solicitadas de 1366×768 y 390×844. Se revisó visualmente una captura de
1366×768 frente a la maqueta.

Siguiente paso. Validar el contraste y la legibilidad por VNC y HDMI en
Dorsett y ejercer los lanzadores locales, Samba y las lecturas de Linux con
Internet desconectado.

## v0.1.2 — Dashboard Redesign (Unreleased)

El uso en Raspberry Pi y VNC motivó un tablero oscuro con tipografía más
grande, un reloj destacado, indicadores, ocho acciones visuales y los módulos
de Samba, Sistema y Asistente en una sola página. El backend, el modelo de
seguridad y los recursos offline se conservan.

En Windows, unittest ejecutó diez pruebas. Pasaron nueve, incluidas la
restricción de rutas y junctions, la validación de Host/Origin/CSRF, la lista
cerrada de lanzadores y la navegación y descarga de Samba. Se omitió la prueba
de symlinks por permisos de Windows. Una instancia aislada de Waitress en
loopback respondió HTTP 200 en salud, el tablero y las rutas anteriores. El
puerto 8080 estaba ocupado por una instancia con la interfaz anterior.
Chrome headless verificó la carga de las secciones y la actualización local
del reloj con ventanas solicitadas de 1366×768 y 390×844, con las
conexiones externas bloqueadas mediante un proxy local.

Siguiente paso. Verificar v0.1.2 en Dorsett por VNC y HDMI, con Internet
desconectado. Probar la legibilidad a 1366×768 y en pantalla pequeña, los
lanzadores en la sesión gráfica y el recurso Samba real.

## v0.1.1 UI Refresh (Unreleased)

El propietario confirmó que GENESIS funciona en Dorsett y reportó problemas
de legibilidad y navegación durante el uso real en Raspberry Pi y VNC.
La interfaz reúne los módulos en una página desplazable, con tipografía
más grande, controles táctiles e iconografía local. Se conservan el backend,
el modelo de seguridad y el funcionamiento offline.

En Windows, unittest registró nueve pruebas aprobadas y una omitida por
permisos de symlink. La prueba de junctions pasó. La respuesta de Waitress
en localhost se verificó con la ruta de salud y con el panel. Chrome
headless cargó las cuatro secciones y actualizó el reloj con el acceso
externo bloqueado mediante un proxy local, con ventanas solicitadas de
390 y 1280 px. La revisión visual en Dorsett queda pendiente.

Siguiente paso: verificar v0.1.1 en Dorsett por HDMI y VNC, con Internet
desconectado, comprobar el tamaño de los controles y ejercer los lanzadores
locales, la navegación Samba y los indicadores. Conservar v0.1.1 en Unreleased
hasta terminar esa prueba.

## Historial de GENESIS antes de la prueba física


Fase 1 en curso. Repositorio inicialmente vacío, rama main. La aplicación usará
Waitress en 127.0.0.1:8080 y configuración JSON local.
Fase 1 verificada en Windows: Waitress responde HTTP 200 y muestra el dashboard. Fase 2 en curso.
Fase 2 verificada en Windows: siete pruebas pasan, una se omite por permisos de symlink. El disco se muestra como no disponible cuando el sistema deniega la consulta. Fase 3 en curso.

## Fase 3 y estado de entrega

- Instalador Linux, unidad de usuario y script opcional de labwc preparados.
  Bash validó la sintaxis de ambos scripts y la salida de --help. Se comprobó
  la generación idempotente de la unidad y la conservación de una unidad distinta.
- Waitress respondió HTTP 200 en los cinco módulos, salud y JavaScript local.
  unittest: ocho pruebas aprobadas, incluida una junction real, y una omitida
  porque Windows denegó la creación de enlaces simbólicos.
- Git ignora el entorno virtual, config/scio.json y los patrones de secretos.
  Los cambios quedan en main, sin commit ni push.
- La validación de systemd y labwc reales queda pendiente. WSL no estuvo
  accesible desde esta sesión de Windows. No se desplegó sobre Dorsett.

Siguiente paso: ejecutar las pruebas y bash install.sh --check en Dorsett con
el usuario gráfico. Después instalar, comprobar el servicio y la apertura
opcional, probar los lanzadores, Samba y los diagnósticos en HOME y NOMAD.
Conservar Unreleased hasta completar esa prueba física.
