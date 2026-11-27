# Arquitectura

Waitress escucha en 127.0.0.1:8080 con los permisos del usuario gráfico.
Flask renderiza HTML en español con CSS y SVG locales. La navegación, las
descargas y los formularios funcionan sin JavaScript ni recursos de terceros.
Un script local actualiza el reloj del dashboard con la hora del navegador.
Las secciones se enlazan mediante fragmentos. La consulta `ruta` permite navegar
por el directorio compartido y vuelve a mostrar el panel en la sección Archivos.

- `app/main.py` carga JSON, fija el origen local, valida Host y Origin y
  verifica un token de sesión en los POST. La clave de sesión se renueva al
  reiniciar el proceso.
- `app/services/launcher.py` selecciona ejecutables disponibles de un catálogo
  fijo. Los formularios actúan sobre el escritorio del servidor; los enlaces
  externos se abren en el navegador que muestra la página.
- `app/services/files.py` restringe lectura y descargas a la carpeta configurada.
  En Linux abre cada componente respecto del descriptor del padre y rechaza
  enlaces simbólicos, incluso al interior. La descarga conserva el descriptor
  abierto. El modo de desarrollo en Windows verifica rutas, enlaces y junctions
  por nombre y no ofrece la misma protección ante cambios concurrentes.
- `app/services/system.py` consulta /proc, /sys, systemd y NetworkManager
  en solo lectura. WayVNC también puede detectarse por su proceso. Los
  indicadores describen unidades o procesos, no validan conectividad de clientes.
  CPU requiere dos lecturas sucesivas del panel. «Actualizar indicadores»
  vuelve a tomar la muestra.

Para conectividad, se intenta `dorsett-network status` como usuario normal. Si
no se obtiene un modo reconocible, un perfil Wi-Fi activo con modo AP y SSID
Dorsett-AP permite identificar NOMAD. Otro perfil por sí solo no permite
distinguir HOME de MOBILE. Si NetworkManager responde sin evidencia suficiente,
se muestra UNKNOWN; sin datos de ambas fuentes, «No disponible».

El árbol Samba y la configuración son locales. GENESIS preserva los perfiles de
red y no contiene controles operativos ni integración de IA.
