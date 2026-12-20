# Cambios

## v0.2.0 HERMES — Universal Control Center (Unreleased)

- Detección de Windows, Linux y Dorsett, métricas de psutil y red local
  independiente del acceso a Internet.
- Lanzadores nativos según disponibilidad y lectura de varias ubicaciones
  autorizadas. Inventario SMB de solo lectura y configuración por usuario.
- Se conserva la presentación QuasarPunk y el ciclo del escritorio.
  Windows x86-64 es la plataforma de prueba. Linux y ARM64 siguen pendientes.


## v0.1.4 — Desktop Launcher (Unreleased)

- Se completó el prototipo recuperado de pywebview y Waitress con ventana
  única por usuario, icono QuasarPunk, tamaño persistente y avisos de inicio.
- Comprobación de salud antes de abrir el tablero. El cierre libera el
  servidor propio y respeta instancias externas, incluido systemd.
- Compilación nativa con PyInstaller para Windows y scripts para Linux
  x86-64 y ARM64. Ejecutable verificado en Windows 11. Linux y Dorsett
  pendientes. Véanse las [instrucciones de escritorio](README.md#abrir-scio-como-aplicación).

## v0.1.3 — Visual Alignment Redesign (Unreleased)

- Composición alineada con la maqueta del propietario, con reloj arriba a la
  derecha, columna de widgets y accesos grandes en la zona inferior.
- Paneles translúcidos, fondo botánico local, iconos luminosos y tipografía
  reforzada para pantalla pequeña y VNC.
- Barras de RAM y CPU basadas en lecturas disponibles y temperatura del equipo
  junto al reloj. Se conservan la arquitectura, la seguridad y el uso offline.

## v0.1.2 — Dashboard Redesign (Unreleased)

- Tablero oscuro de una sola página, con reloj y fecha destacados, indicadores
  de solo lectura y ocho accesos iconográficos.
- Tipografía, espaciado y objetivos táctiles ampliados para Raspberry Pi y VNC.
- Navegación de Samba, diagnóstico y espacio del futuro asistente integrados.
- Se conservan Flask, Waitress, el modelo de seguridad y el funcionamiento offline.

## v0.1.1 UI Refresh (Unreleased)

- Panel desplazable con acciones rápidas, diagnóstico, Samba, asistente y nodos.
- Texto y controles más grandes y accesos con iconos locales, a partir del uso
  de GENESIS en Raspberry Pi y VNC.
- Se conservan el backend, las protecciones y el funcionamiento offline.

## v0.1.0 GENESIS (Unreleased)

- Dashboard y diagnóstico local de solo lectura.
- Lanzador con comandos locales predefinidos y enlaces externos.
- Navegación y descarga de archivos del recurso compartido.
- Pantalla de asistente y nodo local Dorsett.
- Instalador Linux, servicio de usuario y apertura opcional en labwc.
