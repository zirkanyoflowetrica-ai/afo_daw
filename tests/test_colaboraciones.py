"""COL-01: perfiles de colaboración de la biblioteca."""
from pathlib import Path

import pytest

from allforone import library


@pytest.fixture
def lib(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "root", lambda: tmp_path)
    return {n: library.create("artist", "", n)["path"] for n in ("Ana", "Beto", "Caro")}


def _of(name):
    return next(a for a in library.tree() if a["name"] == name)


def test_lanzamiento_entre_dos(lib):
    r = library.create("release", lib["Ana"], "Juntos", {"type": "single", "with": [lib["Beto"]]})
    assert Path(r["artist"]).name == "Ana & Beto" and Path(r["path"]).parent == Path(r["artist"])
    s = library.create("song", r["path"], "Dueto")
    for who, con in (("Ana", ["Beto"]), ("Beto", ["Ana"])):
        rel = _of(who)["releases"][0]
        assert rel["path"] == r["path"] and rel["shared"] and rel["with"] == con and rel["songs"][0]["path"] == s["path"]
    assert _of("Ana & Beto")["members"] == ["Ana", "Beto"] and not _of("Ana & Beto")["releases"][0]["shared"]
    assert _of("Caro")["releases"] == []
    # otro lanzamiento, pedido desde Beto: el mismo perfil
    r2 = library.create("release", lib["Beto"], "Otra vez", {"with": [lib["Ana"]]})
    assert r2["artist"] == r["artist"] and len(library.tree()) == 4
    with pytest.raises(ValueError):
        library.create("release", lib["Ana"], "Juntos", {"with": [lib["Beto"]]})


def test_cancion_con_invitados(lib):
    album = library.create("release", lib["Ana"], "Disco")["path"]
    library.create("song", album, "Sola")
    library.create("song", album, "Con Beto", {"with": [lib["Beto"]]})
    library.create("song", album, "Con los dos", {"with": [lib["Beto"], lib["Caro"]]})
    ana = _of("Ana")["releases"][0]
    assert len(ana["songs"]) == 3 and not ana["shared"]
    assert next(s for s in ana["songs"] if s["name"] == "Con los dos")["with"] == ["Beto", "Caro"]

    def names(who):
        return sorted(s["name"] for s in _of(who)["releases"][0]["songs"])
    assert names("Beto") == ["Con Beto", "Con los dos"] and _of("Beto")["releases"][0]["with"] == ["Ana"]
    assert names("Caro") == ["Con los dos"] and names("Ana & Beto") == ["Con Beto"] and names("Ana, Beto & Caro") == ["Con los dos"]
    assert len(list(library.root().rglob("cancion.json"))) == 2          # nada se copia


def test_cambiar_nombre_y_quitar(lib):
    library.create("release", lib["Ana"], "Juntos", {"with": [lib["Beto"]]})
    album = library.create("release", lib["Caro"], "Disco")["path"]
    library.create("song", album, "Feat", {"with": [lib["Beto"]]})
    library.rename(lib["Beto"], "Beto Z")
    assert _of("Ana & Beto Z")["members"] == ["Ana", "Beto Z"] and _of("Caro & Beto Z")["members"] == ["Caro", "Beto Z"]
    assert {x["name"] for x in _of("Beto Z")["releases"]} == {"Juntos", "Disco"}
    library.remove(lib["Ana"])
    rel = next(x for x in _of("Beto Z")["releases"] if x["name"] == "Juntos")
    assert rel["with"] == [] and _of("Ana & Beto Z")["releases"]
    with pytest.raises(ValueError):
        library.create("release", lib["Caro"], "x", {"with": [album]})
