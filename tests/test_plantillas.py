"""REV-03: plantillas de proyecto con los dos proyectos completos de ejemplo (balada y boom bap).

Una plantilla guarda pistas, instrumentos, efectos, envíos, mezcla y masters; no lo grabado ni la automatización;
las notas solo si se pide. Vive en templates/<nombre>/ y se abre en otro equipo copiando la carpeta.
"""
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))

from allforone import plantillas, project  # noqa: E402

EJEMPLOS = {
    "balada": ROOT / "ejemplos" / "Tu primera cancion" / "Tu primera cancion.afo",
    "boom bap": ROOT / "ejemplos" / "Boom bap del productor (DEMO IA)" / "Boom bap del productor.afo",
}


@pytest.fixture()
def carpeta(tmp_path, monkeypatch):
    t = tmp_path / "templates"
    t.mkdir()
    (t / "Oscuro").mkdir()                                  # un tema al lado: no es una plantilla
    (t / "Oscuro" / "theme.json").write_text('{"name": "Oscuro"}', encoding="utf-8")
    monkeypatch.setattr(plantillas, "folder", lambda: t)
    return t


def _doc(which):
    if not EJEMPLOS[which].exists():                        # el boom bap (55 MB, DEMO IA) no va en el repositorio
        pytest.skip(f"falta el ejemplo {which}: {EJEMPLOS[which].name}")
    return project.load(EJEMPLOS[which])


@pytest.mark.parametrize("which", list(EJEMPLOS))
def test_la_forma_sin_lo_grabado(which):
    doc = _doc(which)
    shape = plantillas.strip(doc)
    src = [t for t in doc["tracks"] if t.get("type") != "ia"]
    assert [t["name"] for t in shape["tracks"]] == [t["name"] for t in src]
    for a, b in zip(src, shape["tracks"]):
        assert [f["key"] for f in b.get("fx", [])] == [f["key"] for f in a.get("fx") or []]   # misma cadena, mismo orden
        assert [f.get("values") for f in b.get("fx", [])] == [f.get("values") for f in a.get("fx") or []]
        assert all(not f.get("automation") for f in b.get("fx", []))
        assert (b.get("vol"), b.get("pan"), b.get("color")) == (a.get("vol"), a.get("pan"), a.get("color"))
        assert not b["mute"] and not b["solo"] and "trackAuto" not in b
        if a["type"] in ("audio", "voz"):
            assert b["type"] == "voz" and not b.get("path") and not b.get("aclips") and not b.get("takes")
        if a["type"] in ("inst", "drum"):
            assert b["cfg"] == a.get("cfg") and b["roll"] == {} and b["pat"] == {} and b["clips"] == []
    assert [f["key"] for f in shape["master_fx"]] == [f["key"] for f in doc.get("master_fx") or []]
    assert shape["bpm"] == doc["bpm"] and "loop" not in shape and "chords" not in shape
    grabado = {t.get("path") for t in doc["tracks"] if t.get("path")}
    assert not grabado & set(project.media_paths(shape))        # ningún audio grabado viaja en la plantilla


def test_con_notas_se_llevan_notas_ritmos_y_secciones():
    doc = _doc("balada")
    shape = plantillas.strip(doc, notes=True)
    drum = next(t for t in shape["tracks"] if t["type"] == "drum")
    src = next(t for t in doc["tracks"] if t["type"] == "drum")
    assert drum["pat"] == src.get("pat", {}) and shape["markers"] == doc.get("markers", [])


@pytest.mark.parametrize("which", list(EJEMPLOS))
def test_guardar_listar_y_abrir(carpeta, which):
    doc = _doc(which)
    r = plantillas.save("Mi " + which, doc, description="para probar")
    root = Path(r["folder"])
    assert root.parent == carpeta and (root / plantillas.META).is_file()
    assert not any(p.suffix.lower() in (".wav", ".flac", ".mp3") for p in root.rglob("*"))   # nada grabado dentro
    names = [t["name"] for t in plantillas.list_templates()]
    assert names == ["Mi " + which]                         # el tema de al lado no sale
    back = plantillas.load("Mi " + which)
    assert "file" not in back and len(back["tracks"]) == r["tracks"]
    assert [t["name"] for t in back["tracks"]] == [t["name"] for t in plantillas.strip(doc)["tracks"]]
    with pytest.raises(FileExistsError):                   # no pisa otra con el mismo nombre
        plantillas.save("Mi " + which, doc)


def test_compartir_es_copiar_la_carpeta(carpeta, tmp_path, monkeypatch):
    r = plantillas.save("Para Ana", _doc("boom bap"))
    otro = tmp_path / "otro_equipo" / "templates"
    shutil.copytree(r["folder"], otro / "Para Ana")
    monkeypatch.setattr(plantillas, "folder", lambda: otro)
    assert [t["name"] for t in plantillas.list_templates()] == ["Para Ana"]
    assert plantillas.load("Para Ana")["missingFiles"] == []


def test_nombre_vacio_o_raro(carpeta):
    with pytest.raises(ValueError):
        plantillas.save("  ", _doc("balada"))
    r = plantillas.save('Rock: "vivo"', _doc("balada"))
    assert Path(r["folder"]).name == "Rock vivo" and json.loads((Path(r["folder"]) / plantillas.META).read_text(encoding="utf-8"))["name"] == 'Rock: "vivo"'
