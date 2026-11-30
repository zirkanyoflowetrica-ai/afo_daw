"""El lanzador es uno solo: afhub/. Este nombre se conserva para los accesos directos antiguos.

`af_hub` guarda el almacén de paquetes (packages.py), que usa el Hub, y la orden de consola (__main__.py).
"""
import sys
from pathlib import Path


def main():
    hub = Path(__file__).resolve().parents[2] / "afhub"
    if str(hub) not in sys.path:
        sys.path.insert(0, str(hub))
    from afhub.gui import main as run
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
