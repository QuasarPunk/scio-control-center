# Instalación en Raspberry Pi

Desde la carpeta del proyecto, con el usuario gráfico de Dorsett:

```bash
bash install.sh --check
bash install.sh
systemctl --user start scio.service
```

Se requiere Python 3.11 o posterior, el paquete del sistema `python3-venv` y
systemd de usuario. El instalador solicita autorización antes de usar pip,
conserva `config/scio.json` y prepara `scio.service`. La primera instalación
puede requerir Internet. Después, Scio funciona offline. El instalador tampoco
instala navegadores ni aplicaciones de escritorio.

Abre **http://127.0.0.1:8080** desde el navegador de la Raspberry. En instalaciones
nuevas, configura las carpetas según el [README](../README.md#configuración-opcional).
Si ya usas `config/scio.json`, conserva allí `shared_directory`. El instalador
respeta ese archivo y evita generar copias. Reinicia la unidad tras editarlo.

```bash
systemctl --user restart scio.service
journalctl --user -u scio.service -n 50
```

## Inicio persistente del servidor

```bash
systemctl --user enable --now scio.service
```

Para quitar el inicio persistente y detener el servicio:

```bash
systemctl --user disable --now scio.service
```

## Apertura opcional en labwc

En una terminal de labwc, prueba primero desde el proyecto:

```bash
bash deployment/systemd/labwc-open.sh
```

El script comprueba el socket gráfico, importa las variables de la sesión al
systemd de usuario, reinicia Scio para que los lanzadores las hereden y espera
una respuesta de Scio en localhost antes de abrir el navegador en modo normal.

Agrega esta línea al final del autostart de labwc del usuario, habitualmente
`~/.config/labwc/autostart`. Sustituye la ruta por la absoluta del proyecto.

```sh
bash "/ruta/scio-control-center/deployment/systemd/labwc-open.sh" &
```

Conserva las líneas existentes. Si tu sesión usa un autostart del sistema, crea
la versión de usuario conservando su contenido antes de añadir la línea. Para
deshabilitar la apertura automática, retira únicamente esa línea. El arranque
del servidor y la apertura del navegador se pueden habilitar de forma
independiente. El escritorio sigue disponible después de minimizar o cerrar
el navegador.

Para usar los lanzadores sin apertura automática, si el servicio no heredó el
entorno gráfico, abre una terminal de labwc y ejecuta:

```bash
systemctl --user import-environment WAYLAND_DISPLAY XDG_CURRENT_DESKTOP
systemctl --user restart scio.service
```

El acceso inicial mediante VNC usa el navegador de Dorsett. Una pantalla HDMI
utiliza la misma URL. HERMES sigue escuchando exclusivamente en localhost.
