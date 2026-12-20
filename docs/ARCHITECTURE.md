# Arquitectura

## v0.2.0 HERMES — Universal Control Center (Unreleased)

Waitress escucha en 127.0.0.1:8080. Los puntos de entrada rechazan root y
administrador elevado. Flask valida Host, Origin y el token CSRF de sesión
en los formularios POST. El tablero conserva HTML, CSS, iconos y reloj locales.
Los enlaces externos son fijos. Los indicadores se actualizan al cargar el panel.

- `desktop.py` gestiona la ventana, el bloqueo por usuario y el ciclo de
  Waitress. Si encuentra un servidor compatible en localhost, lo reutiliza
  y lo deja en ejecución. El servicio systemd sigue usando `app.main`.
- `services/settings.py` resuelve la configuración de usuario o heredada
  según el [README](../README.md#configuración-opcional). Solo las raíces
  configuradas se pueden seleccionar por nombre mediante `ubicacion`.
- `services/platform_detection.py` distingue Windows, Linux, Dorsett y otros
  sistemas. Reúne hardware, interfaces, unidades y recursos compartidos.
  Windows usa registro, API de unidades y PowerShell sin perfil para leer
  CIM y perfiles de red. Linux usa psutil, nmcli y, si existe, testparm
  para enumerar secciones Samba. Una sección configurada no garantiza que
  el servidor esté activo. No se buscan servidores en la LAN.
- `services/system.py` combina esas lecturas con psutil, sensores compatibles,
  systemd y NetworkManager. Presenta «No disponible» cuando falta evidencia.
  No hay sondeo continuo. La CPU usa una muestra de 120 ms. Las unidades
  conservan la última lectura hasta 15 s y el inventario Windows hasta 30 s.
  Las consultas lentas de capacidad tienen un plazo de 450 ms por unidad y
  1,2 s en conjunto. Las operaciones bloqueadas pueden seguir en hilos daemon
  hasta que el SO responda. Se limita la concurrencia y se reutilizan consultas
  pendientes. Una descarga iniciada depende de los tiempos del sistema de archivos.
- `services/launcher.py` elige ejecutables del catálogo cerrado, aplica
  preferencias y comprueba la sesión gráfica Linux. Windows usa el navegador
  asociado a HTTP y selecciona PowerShell con o sin Windows Terminal.
  Un programa detectado puede fallar al abrir si falta una asociación o
  la sesión no tiene permiso. Los sistemas desconocidos conservan las
  operaciones compatibles con los programas detectados.
- `services/files.py` valida cada componente de `ruta`. Linux abre respecto
  del descriptor padre sin seguir enlaces. Windows rechaza componentes
  reservados y puntos de reanálisis, incluidos junctions. La validación por
  nombre en Windows sigue expuesta a sustituciones concurrentes. Autoriza
  árboles de confianza. Los permisos siguen siendo los del usuario local.

## Red local y Dorsett

Un enlace activo con IPv4 local no demuestra acceso a Internet. Los perfiles
de Windows pueden indicar Internet. Sin evidencia se mantiene «No disponible».
Una Raspberry Pi requiere además el componente dorsett-network o configuración
explícita para mostrar modos. Se consulta `dorsett-network status` y se conserva
el fallback de NetworkManager. Un perfil AP activo con SSID Dorsett-AP indica
NOMAD. Otros perfiles no distinguen HOME y MOBILE. Sin evidencia suficiente
se muestra UNKNOWN si respondió NetworkManager y «No disponible» si faltan
ambas fuentes. Scio no cambia redes, servicios, montajes ni credenciales.
