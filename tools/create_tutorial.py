"""Produce material original del tutorial con los motores locales existentes.

Reanudable: conserva la petición, eventos y archivos; nunca reemplaza una sesión del usuario.
Ejecutar con .venv/Scripts/python tools/create_tutorial.py desde la raíz.
"""
import json
import os
from pathlib import Path
import queue
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
OUT = ROOT / "data" / "tutorial" / "Horizonte"
OUT.mkdir(parents=True, exist_ok=True)
os.environ["AFO_DATA_DIR"] = str(OUT / "runtime")
from allforone.ai_music import AiMusic
from allforone.stems import StemSeparator

OPTIONS = {
    "title": "Horizonte", "style": "Libre", "bpm": 96, "key": "A minor",
    "duration": 40, "seed": 27112026, "creativity": 45, "instrumental": False,
    "language": "es",
    "prompt": "Spanish melodic hip hop, intimate male singing, warm piano, deep bass, crisp drums, atmospheric strings, clear lead vocal, 96 BPM, A minor, short complete song with intro verse chorus and ending. Original song.",
    "lyrics": "[Intro]\n[Verse]\nDibujo un horizonte en el cristal,\nuna nota me invita a comenzar.\nDejo que el silencio encuentre su color,\ny cada paso enciende otra canción.\n[Chorus]\nTodo nace aquí,\nun latido por seguir.\nSi la noche apaga el sol,\nmi voz dibuja el porvenir.\n[Outro]\nTodo nace aquí.",
}

def main():
    events = queue.Queue()
    def emit(e):
        events.put(e)
    def wait(kind, limit=1800):
        end = time.monotonic() + limit
        with (OUT / "eventos.jsonl").open("a", encoding="utf-8") as log:
            while time.monotonic() < end:
                try:
                    e = events.get(timeout=1)
                except queue.Empty:
                    continue
                log.write(json.dumps(e, ensure_ascii=False) + "\n"); log.flush()
                print(e.get("message") or e.get("error") or e.get("phase"), flush=True)
                if e.get("type") == kind and e.get("phase") == "done":
                    if not e.get("ok"):
                        raise RuntimeError(e)
                    return e
        raise TimeoutError(kind)
    (OUT / "peticion.json").write_text(json.dumps(OPTIONS, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "letra.txt").write_text(OPTIONS["lyrics"], encoding="utf-8")
    ai, sep = AiMusic(emit), StemSeparator(emit)
    try:
        original = OUT / "Horizonte_original.wav"
        if not original.exists():
            ai.generate(OPTIONS)
            done = wait("aiGenerate")
            shutil.copy2(done["path"], original)
            (OUT / "generacion.json").write_text(json.dumps(done, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest = OUT / "stems.json"
        if not manifest.exists():
            sep.split(str(original), "Horizonte", drums=False)
            done = wait("stems")
            folder = OUT / "audio"; folder.mkdir(exist_ok=True)
            for stem in done["stems"]:
                dest = folder / Path(stem["path"]).name
                shutil.copy2(stem["path"], dest)
                stem["path"] = str(dest)
            manifest.write_text(json.dumps(done, ensure_ascii=False, indent=2), encoding="utf-8")
        print("MATERIAL LISTO: " + str(OUT), flush=True)
    finally:
        ai.cancel(); sep.shutdown()

if __name__ == "__main__":
    main()
