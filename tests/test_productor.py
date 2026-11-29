"""PRO-01: el productor entiende lo pedido y monta la instrumental (canciones completas de todos los géneros)."""
import numpy as np
import pytest
import soundfile as sf

import song_factory as F
from allforone import ai_producer as P


def _l(p):
    return [(x["label"], x["section"], x["motion"], x["treat"]) for x in p["layers"]]


def test_pedido_completo():
    p = P.plan("Trap oscuro con piano y 808 a 140 bpm en Fa menor, 1 min; flauta en el coro que crece y guitarra "
               "eléctrica cortada en la intro, violines en el puente")
    assert p["style"] == "Trap" and p["bpm"] == 140 and (p["key"], p["scale"]) == ("F", "Menor natural") and p["seconds"] == 60
    assert set(p["base"]) == {"808", "Piano"}
    assert _l(p) == [("Flauta", "Estribillo", "crece", ""), ("Guitarra eléctrica", "Intro", "fijo", "cortes"),
                     ("Violín", "Puente", "fijo", "")]
    assert p["asked"] and "flauta" not in p["prompt"] and "piano" in p["prompt"]


@pytest.mark.parametrize("text,want", [
    ("en el estribillo trompetas y saxofón", {("Trompeta", "Estribillo"), ("Saxofón", "Estribillo")}),
    ("cuerdas y arpa en la estrofa", {("Cuerdas", "Estrofa"), ("Arpa", "Estrofa")}),
    ("flauta para el final", {("Flauta", "Final")}),
    ("coros de fondo en el coro", {("Coros", "Estribillo")}),
    ("coros en el final y flauta en los coros", {("Coros", "Final"), ("Flauta", "Estribillo")}),
])
def test_secciones(text, want):
    got = {(x["label"], x["section"]) for x in P.parse(text)["layers"]}
    assert got == want


def test_instrumento_concreto_y_parte_del_modelo():
    from allforone.ai_music import PARTS, STYLES
    assert all(r[1] in PARTS for r in P.INSTRUMENTS) and all(s in STYLES or not s for s in P.IDEAS)
    names = {r[0] for r in P.INSTRUMENTS}
    assert all(i[0] in names for v in P.IDEAS.values() for i in v)
    for name, *_ in P.INSTRUMENTS:                 # cada uno se reconoce por su propio nombre
        got = P.parse(f"quiero {'coros de fondo' if name == 'Coros' else name}")["base"]
        assert got == [name], (name, got)


def test_sin_melodias_propone_las_del_estilo():
    p = P.plan("lo-fi tranquilo con piano")
    assert not p["asked"] and len(p["layers"]) >= 3 and p["style"] == "Lo-fi" and len({x["section"] for x in p["layers"]}) >= 3
    assert "Kalimba" in [x["label"] for x in p["layers"]]


def test_forma():
    for bars in range(2, 90):
        f = P.form(bars)
        assert sum(n for _, n in f) == bars and all(n >= 1 for _, n in f)
    assert P.form(32)[0][0] == "Intro" and P.form(32)[-1][0] == "Final"


@pytest.mark.parametrize("genre", sorted(F.TODOS))
def test_preparar_y_arreglar(genre, tmp_path):
    s = F.write_song(genre, tmp_path)
    g = s["genre"]
    mono = [sf.read(p)[0].mean(axis=1) for p in s["paths"]]
    n = min(map(len, mono))
    late = int(0.13 * F.SR)                        # la IA no empieza en cero
    mix = np.concatenate([np.zeros(late), sum(m[:n] for m in mono)])
    mix = mix / np.abs(mix).max() * 0.8
    src, out = tmp_path / "ia.wav", tmp_path / "lista.wav"
    sf.write(str(src), mix, F.SR)
    r = P.prepare(str(src), str(out), g.bpm, g.key + (" minor" if g.minor else " major"))
    bar, sec = 240 / r["bpm"], r["sections"]
    print(genre, g.bpm, r["bpm"], r["shift"], r["key"], r["scale"], r["keyFit"],
          [(x["label"], round((x["end"] - x["start"]) / bar)) for x in sec])
    assert abs(r["bpm"] - g.bpm) < 0.5, r
    beat = 60 / g.bpm
    err = (r["shift"] - 0.13 + beat / 4) % (beat / 2) - beat / 4     # en pulso o a contratiempo
    assert abs(err) < 0.035, r
    assert r["key"] and r["keyFit"] > 0.6, r
    assert sec[0]["start"] == 0 and all(abs(a["end"] - b["start"]) < 1e-6 for a, b in zip(sec, sec[1:]))
    assert all(abs(x["start"] / bar - round(x["start"] / bar)) < 1e-3 for x in sec)
    stems = [{"label": lab, "path": p} for lab, p in zip(("Bombo", "Caja / Clap", "Platos", "Bajo", "Piano", "Otros", "Voz"), s["paths"])]
    a = P.arrange(stems, sec, r["seconds"])
    for lab, rng in a["keep"].items():
        assert all(x < y for x, y in rng) and all(p[1] <= q[0] + 1e-6 for p, q in zip(rng, rng[1:])), (lab, rng)
    for m in a["muted"]:
        assert not any(x <= m["start"] + 0.01 < y - 0.02 for x, y in a["keep"][m["track"]])


def test_cortes_quedan_en_su_compas():
    for bpm in (72, 95, 140):
        bar = 240 / bpm
        c = P.chops(4.0, 4 * bar, 1.0, bpm)
        assert abs(sum(x["length"] for x in c) - 4 * bar) < 1e-2
        for x in c:
            i = int((x["start"] - 4.0) / bar + 1e-3)
            assert 1.0 + i * bar - 1e-3 <= x["offset"] and x["offset"] + x["length"] <= 1.0 + (i + 1) * bar + 1e-3
        assert any(abs((x["offset"] - 1) - (x["start"] - 4)) > 0.05 for x in c)


def test_el_puente_mide_y_arregla(tmp_path):
    """Los resultados llegan por `aiEvent` (el canal que escucha la interfaz)."""
    import json
    import time
    from PySide6.QtCore import QCoreApplication
    from allforone.bridge import Bridge
    from allforone.engine_host import EngineHost, afo_audio
    if afo_audio is None:
        pytest.skip("afo_audio no compilado")
    qapp = QCoreApplication.instance() or QCoreApplication([])
    s = F.write_song("lofi", tmp_path)
    mono = [sf.read(p)[0].mean(axis=1) for p in s["paths"]]
    n = min(map(len, mono))
    mix = sum(m[:n] for m in mono)
    src = tmp_path / "ia.wav"
    sf.write(str(src), mix / np.abs(mix).max() * 0.8, F.SR)
    b, got = Bridge(EngineHost.create()), []
    b.aiEvent.connect(lambda x: got.append(json.loads(x)))

    def wait(phase):
        t0 = time.monotonic()
        while not any(e.get("phase") == phase for e in got) and time.monotonic() - t0 < 120:
            qapp.processEvents()
            time.sleep(0.02)
        return next(e for e in got if e.get("phase") == phase)
    assert json.loads(b.producerPrepare(str(src), s["genre"].bpm, ""))["ok"]
    r = wait("prepared")
    assert r["ok"] and r["type"] == "producer" and sf.info(r["path"]).duration > 5, r
    assert json.loads(b.producerArrange(json.dumps({"stems": [{"label": "Bombo", "path": s["paths"][0]}, {"label": "Otros", "path": s["paths"][1]}],
                                                    "sections": r["sections"], "seconds": r["seconds"]})))["ok"]
    assert wait("arranged")["ok"]
    b._timer.stop()
    b._mixer_timer.stop()


def test_elige_el_tono_mas_cercano_a_lo_pedido():
    fit = lambda k, s: {("A", "Mayor"): 0.878, ("C#", "Menor natural"): 0.87}.get((k, s), 0.5)
    c = P.choose_key([(0.61, "A", "Menor natural"), (0.875, "E", "Mayor")], fit)
    assert c == (0.878, "A", "Mayor")                                   # misma tónica si empata
    fit = lambda k, s: {("C#", "Menor natural"): 0.875}.get((k, s), 0.5)
    assert P.choose_key([(0.61, "A", "Menor natural"), (0.875, "E", "Mayor")], fit)[1:] == ("C#", "Menor natural")   # el relativo
    assert P.choose_key([(0.83, "A", "Menor natural"), (0.875, "E", "Mayor")], fit)[1] == "A"                        # la pedida encaja
    assert P.choose_key([(0.6, "A", "Menor natural"), (0.9, "E", "Mayor")], lambda k, s: 0.5)[1] == "E"
    assert P.choose_key([], fit) == (0.0, "", "")


def test_la_pista_sin_sonido_sale_del_arreglo(tmp_path):
    n = 20 * 24000
    rng = np.random.default_rng(1)
    out = []
    for lab, g in (("Bombo", 0.3), ("Piano", 0.2), ("Voz", 0.0008)):
        p = tmp_path / (lab + ".wav")
        sf.write(str(p), rng.normal(0, g, n).clip(-1, 1), 24000)
        out.append({"label": lab, "path": str(p)})
    a = P.arrange(out, [{"label": "Estrofa", "start": 0, "end": 20}], 20)
    assert a["silent"] == ["Voz"] and set(a["keep"]) == {"Bombo", "Piano"}


def test_varias_voces_no_tapan_la_musica(tmp_path):
    """Cuatro voces a la vez sobre una base corta: bajan juntas; con una voz normal no se toca nada."""
    from allforone import live_mix, mixer_service
    m = mixer_service.load()
    s = F.write_song("balada", tmp_path)
    st = [mixer_service.describe(m, p) for p in s["paths"]]
    opts = {"profile": m.tpl.DEFAULT_TEMPLATE, "template_mode": m.tpl.GUIDE_ONLY, "automation": False, "shared_reverb": False}
    a = [t for t in live_mix.plan(m, st, opts)["tracks"] if not t.get("skip")]
    assert not any("juntas" in n for t in a for n in t["notes"]) and live_mix.voice_over_music(m, a) < live_mix.VOICE_OVER
    lead = next(x for x in st if x["kind"] == "Voz principal")
    pad = next(x for x in st if "Piano" in x["name"])
    many = [pad] + [dict(lead) for _ in range(3)]
    b = live_mix.plan(m, many, opts)["tracks"]
    cut = [t for t in b if any("juntas" in n for n in t["notes"])]
    assert len(cut) == 3 and len({t["gain_db"] for t in cut}) == 1, [(t["name"], t["notes"]) for t in b]
    c = [dict(t) for t in b]
    for t in c:
        if t["kind"] == "Voz principal":
            t["gain_db"] += live_mix.VOICE_TRIM
    assert live_mix.voice_over_music(m, b) == pytest.approx(live_mix.voice_over_music(m, c) - live_mix.VOICE_TRIM, abs=0.05)
