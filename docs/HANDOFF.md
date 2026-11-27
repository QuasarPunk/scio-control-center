# Continuidad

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
