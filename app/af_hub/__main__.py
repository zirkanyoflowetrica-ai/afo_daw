"""CLI inicial de AF Hub. No modifica EXE, modelos ni proyectos de AFO."""
import argparse
import json
from pathlib import Path
from .packages import PackageStore

def main():
    parser = argparse.ArgumentParser(description="AF Hub · paquetes locales confiables")
    parser.add_argument("--store", type=Path, default=Path(__file__).resolve().parents[2] / "data" / "af_hub")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    for verb in ("install", "update", "repair"):
        sub.add_parser(verb).add_argument("source", type=Path)
    sub.add_parser("verify").add_argument("package")
    args = parser.parse_args()
    store = PackageStore(args.store)
    try:
        if args.command == "list":
            print(json.dumps(store.registry(), ensure_ascii=False, indent=2))
        elif args.command == "verify":
            broken = store.verify(args.package)
            print(json.dumps({"damaged": broken}, ensure_ascii=False))
            return int(bool(broken))
        else:
            print(store.install(args.source))
        return 0
    except (ValueError, OSError, KeyError) as exc:
        print(f"AF Hub: {exc}")
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
