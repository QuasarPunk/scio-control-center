import os
import stat
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path


def reparse(path):
    return bool(getattr(path.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def parts(path):
    pieces = path.split("/") if path else []
    if any(not part or part in (".", "..") or any(c in part for c in "\\:\x00") for part in pieces):
        raise ValueError("Ruta inválida")
    return pieces


@contextmanager
def opened(root, path, directory):
    """Ancla cada apertura al descriptor del directorio padre en Linux."""
    pieces = parts(path)
    if not pieces and not directory:
        raise ValueError("Se requiere un archivo")
    if os.name == "nt":
        if reparse(root):
            raise ValueError("Raíz inválida")
        current = root.resolve(strict=True)
        for piece in pieces:
            reserved = os.path.isreserved(piece) if hasattr(os.path, "isreserved") else Path(piece).is_reserved()
            if piece.endswith((" ", ".")) or reserved:
                raise ValueError("Ruta inválida")
            current = current / piece
            if reparse(current) or current.resolve(strict=True) != current:
                raise ValueError("Ruta inválida")
        if directory:
            yield current
        else:
            with current.open("rb") as stream:
                yield stream
        return

    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    folder_flags = flags | os.O_DIRECTORY
    fd = os.open(root, folder_flags)
    try:
        for index, piece in enumerate(pieces):
            next_flags = folder_flags if directory or index < len(pieces) - 1 else flags
            child = os.open(piece, next_flags, dir_fd=fd)
            os.close(fd)
            fd = child
        if directory:
            yield fd
        elif stat.S_ISREG(os.fstat(fd).st_mode):
            with os.fdopen(fd, "rb", closefd=False) as stream:
                yield stream
        else:
            raise ValueError("Tipo de archivo no admitido")
    finally:
        os.close(fd)


def listing(root, path):
    with opened(root, path, directory=True) as folder, os.scandir(folder) as entries:
        result = []
        for entry in entries:
            try:
                parts(entry.name)
                if os.name == "nt" and reparse(Path(entry.path)):
                    continue
                info = entry.stat(follow_symlinks=False)
            except (OSError, ValueError):
                continue
            is_folder = stat.S_ISDIR(info.st_mode)
            if is_folder or stat.S_ISREG(info.st_mode):
                result.append((entry.name, is_folder, info.st_size,
                               datetime.fromtimestamp(info.st_mtime).strftime("%d/%m/%Y %H:%M")))
        return sorted(result, key=lambda item: (not item[1], item[0].casefold()))
