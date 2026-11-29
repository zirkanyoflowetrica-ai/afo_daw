"""Instalación offline: SHA-256, versiones inmutables, exclusión y activación atómica.

El manifiesto debe proceder de una fuente confiable. El hash detecta corrupción,
no autentica al editor. No se admiten scripts, enlaces ni rutas fuera del paquete.
"""
import hashlib
import json
import os
import re
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path, PurePosixPath

def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def token(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}", value) or value.endswith("."):
        raise ValueError("Identificador o versión inválidos")
    if value.split(".")[0].upper() in {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}:
        raise ValueError("Nombre reservado de Windows")
    return value

def safe_path(root, name):
    p = PurePosixPath(name)
    if not name or "\\" in name or p.is_absolute() or any(x in (".", "..") for x in name.split("/")):
        raise ValueError("Ruta de paquete inválida")
    for part in p.parts:
        token(part)
    target = root.joinpath(*p.parts)
    if not target.resolve().is_relative_to(root.resolve()):
        raise ValueError("La ruta sale del paquete")
    walk = root
    for part in p.parts:
        walk = walk / part
        if walk.is_symlink() or (hasattr(walk, "is_junction") and walk.is_junction()):
            raise ValueError("No se admiten enlaces")
    return target

class PackageStore:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def locked(self):
        lock = self.root / ".operation.lock"
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        try:
            os.write(fd, str(os.getpid()).encode())
            yield
        finally:
            os.close(fd)
            lock.unlink()

    def registry(self):
        file = self.root / "installed.json"
        return json.loads(file.read_text("utf-8")) if file.exists() else {}

    def _save(self, registry):
        fd, name = tempfile.mkstemp(dir=self.root, prefix="registry-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as out:
                json.dump(registry, out, ensure_ascii=False, indent=2)
                out.flush()
                os.fsync(out.fileno())
            os.replace(name, self.root / "installed.json")
        finally:
            if os.path.exists(name):
                os.unlink(name)

    def install(self, source):
        source = Path(source).resolve()
        manifest = json.loads((source / "package.json").read_text("utf-8"))
        if manifest.get("schema") != 1:
            raise ValueError("Esquema no soportado")
        package, version = token(manifest["id"]), token(manifest["version"])
        files = manifest["files"]
        if not isinstance(files, dict) or not files:
            raise ValueError("Paquete vacío")
        names = set()
        for name, expected in files.items():
            safe_path(source, name)
            if name.casefold() in names or not isinstance(expected, str) or not re.fullmatch("[0-9a-f]{64}", expected):
                raise ValueError("Manifiesto ambiguo o hash inválido")
            names.add(name.casefold())
        with self.locked():
            staging = Path(tempfile.mkdtemp(prefix="staging-", dir=self.root))
            try:
                for name, expected in files.items():
                    src, dst = safe_path(source, name), safe_path(staging, name)
                    if not src.is_file():
                        raise ValueError(f"Archivo ausente: {name}")
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src, dst)
                    if digest(dst) != expected:
                        raise ValueError(f"SHA-256 incorrecto: {name}")
                # Cada reparación crea otra revisión; nunca pisa la versión activa.
                relative = f"{package}-{version}-{staging.name}"
                destination = self.root / relative
                staging.rename(destination)
                registry = self.registry()
                previous = registry.get(package, {}).get("active")
                registry[package] = dict(version=version, active=relative, previous=previous, files=files)
                self._save(registry)
                return destination
            finally:
                if staging.exists():
                    shutil.rmtree(staging)

    def verify(self, package):
        entry = self.registry()[token(package)]
        folder = safe_path(self.root, entry["active"])
        return [name for name, expected in entry["files"].items()
                if not safe_path(folder, name).is_file() or digest(safe_path(folder, name)) != expected]
