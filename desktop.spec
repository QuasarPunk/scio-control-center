# PyInstaller ejecuta este archivo con el directorio del proyecto como base.
import sys
from pathlib import Path

data = [
    ("app/templates", "app/templates"),
    ("app/static", "app/static"),
    ("config/scio.example.json", "config"),
]
icon = None
if sys.platform == "win32":
    import struct
    from resvg_py import svg_to_bytes

    # ICO admite imágenes PNG. Generar los tamaños desde el favicon original.
    images = []
    sizes = (16, 32, 48, 64, 128, 256)
    header = struct.pack("<HHH", 0, 1, len(sizes))
    offset = len(header) + 16 * len(sizes)
    for size in sizes:
        png = svg_to_bytes(svg_path="app/static/icons/quasar.svg", width=size, height=size)
        header += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(png), offset)
        images.append(png)
        offset += len(png)
    icon = "build/quasar.ico"
    Path(icon).parent.mkdir(exist_ok=True)
    Path(icon).write_bytes(header + b"".join(images))
    data.append((icon, "."))

a = Analysis(
    ["desktop.py"],
    datas=data,
    excludes=["webview.platforms.qt", "webview.platforms.cef"],
    hooksconfig={"gi": {"module-versions": {"Gtk": "3.0", "WebKit2": "4.1", "Soup": "3.0"}}},
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, name="Scio", console=False,
          icon=icon, upx=False)
