"""Migración reproducible de la paleta de fábrica; no modifica temas del usuario."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAP = {
    "#181612":"#111820", "#201e1a":"#18222d", "#282622":"#202d3a", "#32302c":"#2b3b4b",
    "#a7a49f":"#b2bfcc", "#3c3a35":"#35495b", "#eae7e3":"#edf3f8", "#0d0c0a":"#0a1017",
    "#26241f":"#202c38", "#4a4842":"#566c80", "#f0b135":"#63d9cb", "#ffd27a":"#a1f1e7",
    "#f6d08a":"#b8efe8", "#141310":"#0d151d", "#3e3b36":"#3e5265",
    "#3a3833":"#303d49", "#45423e":"#3b4855", "#4f4d48":"#465360", "#5a5853":"#505e6b",
    "#f4f1ed":"#f4f7fa", "#d4d0cb":"#dbe4ec", "#65635e":"#5c6c7c", "#43413c":"#394755",
    "#6c6a64":"#718394", "#2a2824":"#202d3a",
    "#f8f5ef":"#f4f7fa", "#eeebe5":"#e7eef4", "#e2dfda":"#dce5ed", "#d7d4ce":"#ccd9e4",
    "#1c1a17":"#172938", "#a9a59e":"#889aaa", "#cbc8c2":"#bfcedb", "#8e5400":"#006c66",
    "#c4c0b9":"#a9bac8",
}

def main():
    theme = ROOT / "app/allforone/qml/theme/Theme.qml"
    text = theme.read_text(encoding="utf-8")
    if "#63d9cb" in text:
        print("La paleta Horizonte ya está aplicada; no se vuelve a transformar.")
        return
    # Simultaneous substitution: a destination can itself be another old color.
    import re
    text = re.sub(r"#[0-9a-f]{6}", lambda m: MAP.get(m[0], m[0]), text)
    text = text.replace("acento ámbar", "acento turquesa").replace("radius: 3", "radius: 6")
    theme.write_text(text, encoding="utf-8")
    for name in ("Oscuro", "Grafito", "Claro"):
        path = ROOT / "templates" / name / "theme.json"
        spec = json.loads(path.read_text(encoding="utf-8"))
        spec["colors"] = {k: MAP.get(v, v) for k, v in spec.get("colors", {}).items()}
        # Claro needs dark secondary text, not the medium graphite surface.
        if name == "Claro":
            spec["colors"].update(inkDim="#415465", chipInk="#415465")
        spec["description"] = "AllForOne · Horizonte. " + {"Oscuro":"Grafito azul, selección turquesa y espacio para crear.", "Grafito":"Superficies más claras, misma identidad y funciones.", "Claro":"Luz de día, turquesa profundo y texto de alto contraste."}[name]
        path.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lab = ROOT / "app/allforone/qml/modules/LabView.qml"
    text = lab.read_text(encoding="utf-8").replace("Navegador › IA", "Pista nueva › Generar con IA")
    text = text.replace('text: "POR PIEZAS"', 'text: "01 · CONTEXTO"').replace('text: "PISTAS"', 'text: "03 · PROYECTO"')
    lab.write_text(text, encoding="utf-8")

if __name__ == "__main__":
    main()
