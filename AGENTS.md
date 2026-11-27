# Mantenimiento de Scio

- Mantén el núcleo offline, pequeño y modular. Usa el Python del entorno virtual
  y verifica los cambios con unittest.
- Preserva localhost, el servicio sin root, la validación de Host y Origin,
  el CSRF, el catálogo cerrado de lanzadores y el confinamiento de archivos.
- En GENESIS los indicadores son de solo lectura. Si falta evidencia, presenta
  «No disponible» o el modo UNKNOWN según corresponda.
- Conserva fuera de Git la configuración local, los secretos y los datos del
  equipo. Versiona solo ejemplos sin credenciales.
- Actualiza la documentación cuando cambien configuración, instalación,
  seguridad o comportamiento. Registra verificaciones, bloqueos y el siguiente
  paso en docs/HANDOFF.md durante el trabajo.
- Mantén v0.1.0 en Unreleased hasta verificar el funcionamiento sobre Dorsett.
