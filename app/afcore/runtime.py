"""Rutas compartidas para fuente y distribución portable."""
import os
import sys
from pathlib import Path

def ecosystem_root():
    if os.environ.get("AF_ROOT"):
        return Path(os.environ["AF_ROOT"]).resolve()
    exe = Path(sys.argv[0]).resolve()
    if exe.suffix.lower() == ".exe":
        # Programs/AFRuntime/AFEcosystem.exe
        for folder in (exe.parent, *exe.parents):
            if (folder / "Documentation" / "MASTER_PLAN.md").is_file():
                return folder
        return exe.parent
    return Path(__file__).resolve().parents[2]

def data_root():
    path = Path(os.environ.get("AF_DATA_DIR", str(ecosystem_root() / "data")))
    path.mkdir(parents=True, exist_ok=True)
    return path
