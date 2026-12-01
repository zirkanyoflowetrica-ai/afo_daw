"""Proyectos de Ableton Live: leerlos (con sus efectos) y escribirlos. Proyectos completos de varios géneros con la forma
del XML de Live (warp, bucles, vista Sesión, grupos, retornos, racks) y una canción entera que va a .als y vuelve."""
import gzip
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from allforone import ableton_fx as fxm
from allforone import ableton_in as ain
from allforone import ableton_out as aout
from allforone.engine_host import EngineHost, afo_audio

pytestmark = pytest.mark.skipif(afo_audio is None, reason="afo_audio no compilado")
ROOT = Path(__file__).resolve().parents[1]
SR = 44100


@pytest.fixture(scope="module")
def catalog():
    return EngineHost.effect_catalog()


# ---------------------------------------------------------------- proyectos con la forma de Live
def wav(path, seconds=2.0, sr=SR, ch=2, hz=220):
    path.parent.mkdir(parents=True, exist_ok=True)
    t = np.arange(int(seconds * sr)) / sr
    y = .3 * np.sin(2 * np.pi * hz * t)
    sf.write(str(path), np.stack([y] * ch, 1), sr)
    return path


def par(tag, v, tid=0):
    v = str(v).lower() if isinstance(v, bool) else v
    return f'<{tag}><Manual Value="{v}"/><AutomationTarget Id="{tid}"/></{tag}>'


def ref(rel, path=""):
    return f'<SampleRef><FileRef><RelativePathType Value="3"/><RelativePath Value="{rel}"/><Path Value="{path}"/></FileRef></SampleRef>'


def audio(rel, at, end, ls, le, warp=True, marks=((0, 0), (4, 2)), loop=False, extra="", path="", rel_start=0):
    m = "".join(f'<WarpMarker SecTime="{s}" BeatTime="{b}"/>' for b, s in marks)
    return (f'<AudioClip Time="{at}"><CurrentStart Value="{at}"/><CurrentEnd Value="{end}"/><Loop><LoopStart Value="{ls}"/><LoopEnd Value="{le}"/>'
            f'<StartRelative Value="{rel_start}"/><LoopOn Value="{str(loop).lower()}"/></Loop><IsWarped Value="{str(warp).lower()}"/>'
            f'<WarpMarkers>{m}</WarpMarkers>{ref(rel, path)}{extra}</AudioClip>')


def midi(at, end, notes, loop=False, ls=0.0, le=None):
    keys = {}
    for s, d, k, v in notes:
        keys.setdefault(k, []).append(f'<MidiNoteEvent Time="{s}" Duration="{d}" Velocity="{v}" IsEnabled="true"/>')
    kt = "".join(f'<KeyTrack><Notes>{"".join(n)}</Notes><MidiKey Value="{k}"/></KeyTrack>' for k, n in keys.items())
    le = end - at if le is None else le
    return (f'<MidiClip Time="{at}"><CurrentStart Value="{at}"/><CurrentEnd Value="{end}"/><Loop><LoopStart Value="{ls}"/><LoopEnd Value="{le}"/>'
            f'<StartRelative Value="0"/><LoopOn Value="{str(loop).lower()}"/></Loop><Notes><KeyTracks>{kt}</KeyTracks></Notes></MidiClip>')


def mixer(vol=1.0, pan=0.0, on=True, sends=(), extra="", tid=0):
    s = "".join(f'<TrackSendHolder Id="{i}">{par("Send", x)}</TrackSendHolder>' for i, x in enumerate(sends))
    return f'<Mixer><Sends>{s}</Sends>{par("Speaker", on)}{par("Pan", pan)}{par("Volume", vol, tid)}{extra}</Mixer>'


def track(tag, tid, name, clips="", devs="", mix="", group=-1, env="", slots=""):
    inner = "Sample" if tag == "AudioTrack" else "ClipTimeable"
    seq = f'<MainSequencer><ClipSlotList>{slots}</ClipSlotList><{inner}><ArrangerAutomation><Events>{clips}</Events></ArrangerAutomation></{inner}></MainSequencer>'
    return (f'<{tag} Id="{tid}"><Name><EffectiveName Value="{name}"/></Name><TrackGroupId Value="{group}"/>'
            f'<AutomationEnvelopes><Envelopes>{env}</Envelopes></AutomationEnvelopes>'
            f'<DeviceChain>{mix or mixer()}{seq}<DeviceChain><Devices>{devs}</Devices></DeviceChain></DeviceChain></{tag}>')


def curve(tid, pts):
    ev = "".join(f'<FloatEvent Time="{t}" Value="{v}"/>' for t, v in pts)
    return (f'<AutomationEnvelope><EnvelopeTarget><PointeeId Value="{tid}"/></EnvelopeTarget><Automation><Events>{ev}</Events></Automation>'
            f'</AutomationEnvelope>')


def project(path, tracks, bpm=120.0, master="", sig=201, tail="", packed=True):
    m = mixer(extra=par("Tempo", bpm, 7) + par("TimeSignature", sig, 8))
    xml = (f'<?xml version="1.0" encoding="UTF-8"?><Ableton MajorVersion="5" Creator="Ableton Live 11.3"><LiveSet><Tracks>{"".join(tracks)}</Tracks>'
           f'{track("MasterTrack", 0, "Master", devs=master, mix=m)}{tail}</LiveSet></Ableton>')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(xml.encode()) if packed else xml.encode())
    return path


def load(path, catalog, tmp_path, plugins=()):
    return ain.load(path, catalog, tmp_path / "media", plugins)


def by_name(doc):
    return {t["name"]: t for t in doc["tracks"]}


def test_trap_con_warp_bucle_grupo_retorno_y_automatizacion(tmp_path, catalog):
    """140 BPM: un bucle de 100 BPM estirado, voz sin warp y afinada, grupo con efectos, reverb en un retorno."""
    base = tmp_path / "Trap Project"
    wav(base / "Samples/loop.wav", 2.4)                        # 4 negras a 100 BPM
    wav(base / "Samples/voz.wav", 6)
    k = 60 / 140
    comp = (f'<Compressor2>{par("On", True)}{par("Threshold", .1, 50)}{par("Ratio", 4)}{par("Attack", 5)}{par("Release", 80)}{par("Knee", 6)}'
            f'{par("Gain", 2)}{par("DryWet", 1)}{par("Model", 1)}</Compressor2>')
    verb = f'<Reverb>{par("On", True)}{par("DecayTime", 2500)}{par("PreDelay", 20)}{par("MixDirect", 1.0)}</Reverb>'
    util = f'<StereoGain>{par("On", True)}{par("Gain", -3)}{par("Mono", True)}</StereoGain>'
    p = project(base / "Trap.als", [
        track("GroupTrack", 1, "Batería", devs=util, mix=mixer(vol=.5)),
        track("AudioTrack", 2, "Loop", audio("Samples/loop.wav", 8, 24, 0, 4, marks=((0, 0), (4, 2.4)), loop=True), comp,
              mixer(vol=1, tid=60, sends=(.5,)), group=1, env=curve(60, [(-63072000, 1), (8, 1), (16, .25)]) + curve(50, [(8, .1), (12, .5)])),
        track("AudioTrack", 3, "Voz", audio("Samples/voz.wav", 4, 10, 1, 1 + 6 * k, warp=False,
                                            extra='<PitchCoarse Value="12"/><SampleVolume Value="0.5"/><Fade Value="true"/>'
                                                  '<Fades><FadeInLength Value="0.5"/><FadeOutLength Value="1"/></Fades>'), mix=mixer(pan=-.5)),
        track("ReturnTrack", 4, "A-Reverb", devs=verb)], 140, tail='<SendsPre><SendPreBool Id="0" Value="true"/></SendsPre>'
        '<Locators><Locators><Locator><Time Value="0"/><Name Value="Intro"/></Locator><Locator><Time Value="16"/><Name Value="Drop"/></Locator></Locators></Locators>'
        '<Transport><LoopOn Value="true"/><LoopStart Value="4"/><LoopLength Value="8"/></Transport>')
    d = load(p, catalog, tmp_path)
    t = by_name(d)
    assert d["bpm"] == 140 and d["meter"] == 4 and set(t) == {"Loop", "Voz", "A-Reverb"}
    lp = t["Loop"]
    assert len(lp["aclips"]) == 4                              # cuatro vueltas
    for i, c in enumerate(lp["aclips"]):
        assert c["start"] == pytest.approx((8 + 4 * i) * k, abs=1e-4) and c["length"] == pytest.approx(4 * k, abs=1e-4)
        assert c["speed"] == pytest.approx(1.4, abs=1e-4) and c["offset"] == pytest.approx(0, abs=1e-4)
    assert [f["key"] for f in lp["fx"]] == ["compressor", "gain"]    # el del grupo va detrás
    c = lp["fx"][0]["values"]
    assert c["threshold"] == pytest.approx(-20, abs=.01) and c["ratio"] == 4 and c["detector"] == 1 and c["mix"] == 100
    th = lp["fx"][0]["automation"]["threshold"]
    assert th[0] == [pytest.approx(8 * k, abs=1e-3), pytest.approx(-20, abs=.01)] and th[1][1] == pytest.approx(-6.02, abs=.01)
    va = lp["trackAuto"]["volume"]
    assert va[-1][1] == pytest.approx(-12.04, abs=.01) and va[-1][0] == pytest.approx(16 * k, abs=1e-3)
    assert lp["sends"] == [{"to": t["A-Reverb"]["uid"], "db": pytest.approx(-6.02, abs=.01), "pre": True}]
    v = t["Voz"]["aclips"][0]
    assert v["speed"] == pytest.approx(2) and v["semitones"] == 12 and v["gain_db"] == pytest.approx(-6.02, abs=.01)
    assert v["offset"] == pytest.approx(.5) and v["fade_in"] == pytest.approx(.5 * k, abs=1e-5) and v["fade_out"] == pytest.approx(k, abs=1e-5)
    assert t["Voz"]["pan"] == 25
    assert t["A-Reverb"]["type"] == "aux" and t["A-Reverb"]["fx"][0]["values"]["decay"] == pytest.approx(2.5)
    assert d["vcas"][0]["name"] == "Batería" and d["vcas"][0]["members"] == [lp["uid"]]
    assert 40 * np.log10(d["vcas"][0]["pos"] / 70) == pytest.approx(-6.02, abs=.01)
    assert [m["label"] for m in d["markers"]] == ["Intro", "Drop"] and d["loop"]["on"] and d["loop"]["end"] == pytest.approx(12 * k, abs=1e-3)
    assert d["report"]["close"] == {"Reverb": 1} and "Compressor2" in d["report"]["exact"]


def test_rock_en_tres_por_cuatro_con_varios_audios_y_lo_que_falta(tmp_path, catalog):
    """Guitarra de tres tomas (una mono a 48 kHz) en una pista, batería con un archivo perdido, formato de Live 10."""
    base = tmp_path / "Rock Project"
    wav(base / "a.wav", 2, hz=200)
    wav(base / "b.wav", 2, 48000, 1, hz=400)
    wav(base / "deep/c.wav", 2, hz=800)
    live10 = ('<SampleRef><FileRef><HasRelativePath Value="true"/><RelativePath><RelativePathElement Dir="deep"/></RelativePath>'
              '<Name Value="c.wav"/></FileRef></SampleRef>')
    plain = dict(warp=False)
    c3 = audio("x", 12, 15, 0, 1.5, **plain).replace(ref("x"), live10)
    p = project(base / "Rock.als", [
        track("AudioTrack", 1, "Guitarra", audio("a.wav", 0, 3, 0, 1.5, **plain) + audio("b.wav", 6, 9, .5, 2, **plain) + c3),
        track("AudioTrack", 2, "Batería", audio("perdido.wav", 0, 12, 0, 6, **plain)),
        track("AudioTrack", 3, "Vacía")], 120, sig=2 + 99 * 2)
    d = load(p, catalog, tmp_path)
    t = by_name(d)
    assert d["meter"] == 3 and "Vacía" not in t
    g = t["Guitarra"]
    assert len(g["aclips"]) == 3 and Path(g["path"]).is_file() and g["path"].startswith(str(tmp_path / "media"))
    y, sr = sf.read(g["path"])
    assert sr == 48000 and y.shape[1] == 2
    for c, hz in zip(g["aclips"], (200, 400, 800)):            # cada clip lee su toma
        x = y[int(c["offset"] * sr):int((c["offset"] + c["length"]) * sr), 0]
        assert len(x) == pytest.approx(1.5 * sr, abs=2)
        assert np.argmax(np.abs(np.fft.rfft(x))) * sr / len(x) == pytest.approx(hz, abs=2)
    assert [f["name"] for f in d["missingFiles"]] == ["perdido.wav"] and d["report"]["missing"] == ["perdido.wav"]
    again = load(p, catalog, tmp_path)                         # no se repite el trabajo
    assert by_name(again)["Guitarra"]["path"] == g["path"]


def test_house_en_vista_sesion_con_drum_rack_simpler_y_plugin(tmp_path, catalog):
    """Dos escenas sin Arreglo, Drum Rack, Simpler, VST3 instalado con su ajuste y otro que no está."""
    base = tmp_path / "House Project"
    for n in ("kick", "hat", "pluck"):
        wav(base / f"{n}.wav", .4)

    def part(n, root=60):
        return f'<MultiSamplePart><RootKey Value="{root}"/>{ref(n + ".wav")}</MultiSamplePart>'

    def slot(*clips):
        return "".join(f'<ClipSlot Id="{i}"><ClipSlot><Value>{c}</Value></ClipSlot></ClipSlot>' for i, c in enumerate(clips))
    rack = ('<DrumGroupDevice><Branches>' + "".join(
        f'<DrumBranch><BranchInfo><ReceivingNote Value="{128 - n}"/></BranchInfo><DeviceChain><MidiToAudioDeviceChain><Devices><OriginalSimpler>{part(f)}'
        f'</OriginalSimpler></Devices></MidiToAudioDeviceChain></DeviceChain></DrumBranch>' for n, f in ((36, "kick"), (42, "hat"))) + '</Branches></DrumGroupDevice>')
    state = bytes(range(256)) * 3
    vst = (f'<PluginDevice>{par("On", True)}<PluginDesc><Vst3PluginInfo><Name Value="Wider"/><Preset><Vst3Preset><ProcessorState>\n'
           f'{state.hex().upper()}\n</ProcessorState></Vst3Preset></Preset></Vst3PluginInfo></PluginDesc></PluginDevice>')
    nope = vst.replace("Wider", "Serum")
    beat = [(i, .25, 36, 110) for i in range(4)] + [(i + .5, .25, 42, 80) for i in range(4)] + [(0, 1, 99, 90)]
    p = project(base / "House.als", [
        track("MidiTrack", 1, "Batería", devs=rack, slots=slot(midi(0, 4, beat, loop=True), midi(0, 4, beat, loop=True))),
        track("MidiTrack", 2, "Pluck", devs=f'<OriginalSimpler>{part("pluck", 48)}</OriginalSimpler>' + vst,
              slots=slot("", midi(0, 8, [(0, 1, 60, 100), (4, 1, 67, 90)]))),
        track("MidiTrack", 3, "Lead", devs=nope, slots=slot(midi(0, 4, [(0, 4, 72, 100)])))], 124)
    d = load(p, catalog, tmp_path, [{"name": "Wider", "id": "VST3-Wider", "instrument": False}])
    t = by_name(d)
    dr = t["Batería"]
    assert dr["type"] == "drum" and [Path(x).name for x in dr["cfg"]["smp"][:2]] == ["kick.wav", "hat.wav"]
    assert {n[2] for n in dr["midi"]} == {36, 37} and len(dr["midi"]) == 24      # 1 compás + 2 compases (escena larga), sin la nota suelta
    assert max(n[0] for n in dr["midi"]) == pytest.approx(11.5)
    pl = t["Pluck"]
    assert pl["cfg"]["v"] == 11 and pl["cfg"]["smRoot"] == 48 and [n[0] for n in pl["midi"]] == [4, 8]
    fx = pl["fx"][0]
    assert fx["key"] == "vst3" and fx["plugin"] == "VST3-Wider"
    raw = ain.juce_unb64(fx["state"])
    assert raw[:4] == b"VC2!" and ain.juce_unb64(raw.decode("latin1").split("<IComponent>")[1].split("<")[0]) == state
    assert d["report"]["lost"] == {"Plugin Serum": 1} and any("vista Sesión" in n for n in d["report"]["notes"])


def test_ecualizadores_racks_y_lo_que_no_tiene_equivalente(tmp_path, catalog):
    """Eq Eight con más bandas de las que tiene un EQ de AFO, rack apagado, sidechain y un dispositivo que no existe."""
    base = tmp_path / "Pop Project"
    wav(base / "v.wav", 4)

    def band(i, on, mode, f, g=0.0, q=.71):
        return f'<Bands.{i}><ParameterA>{par("IsOn", on)}{par("Mode", mode)}{par("Freq", f)}{par("Gain", g)}{par("Q", q)}</ParameterA></Bands.{i}>'
    bands = [(True, 1, 90), (True, 3, 300, -4, 2), (True, 3, 900, 3, 1), (True, 3, 3000, 2, 1), (True, 5, 9000, 4), (False, 3, 100, 9)]
    eq = f'<Eq8>{par("On", True)}{"".join(band(i, *b) for i, b in enumerate(bands))}{par("GlobalGain", -1)}</Eq8>'
    side = (f'<Compressor2>{par("On", True)}{par("Threshold", .2)}<SideChain><OnOff><Manual Value="true"/></OnOff><RoutedInput><Routable>'
            f'<Target Value="AudioIn/Track.2/PostFxOut"/></Routable></RoutedInput></SideChain></Compressor2>')
    inner = f'<Saturator>{par("On", True)}{par("PreDrive", 6)}</Saturator>'
    rack = (f'<AudioEffectGroupDevice>{par("On", False)}<Branches><AudioEffectBranch><DeviceChain><AudioToAudioDeviceChain><Devices>{inner}</Devices>'
            f'</AudioToAudioDeviceChain></DeviceChain></AudioEffectBranch></Branches></AudioEffectGroupDevice>')
    p = project(base / "Pop.als", [
        track("AudioTrack", 1, "Voz", audio("v.wav", 0, 8, 0, 4, warp=False), eq + rack + side + "<Looper/>"),
        track("AudioTrack", 2, "Bombo", audio("v.wav", 0, 8, 0, 4, warp=False))],
        master=f'<Limiter>{par("On", True)}{par("Gain", 4)}{par("Ceiling", -1)}{par("Release", 200)}</Limiter>')
    d = load(p, catalog, tmp_path)
    v, b = by_name(d)["Voz"], by_name(d)["Bombo"]
    assert [f["key"] for f in v["fx"]] == ["eq", "eq", "saturator", "compressor"]
    e1, e2 = v["fx"][0]["values"], v["fx"][1]["values"]
    assert e1["hpf"] == 90 and (e1["mid1Freq"], e1["mid1Gain"], e1["mid1Q"]) == (300, -4, 2) and e1["mid2Freq"] == 900 and e1["highGain"] == 4
    assert e2["mid1Freq"] == 3000 and e2["mid1Gain"] == 2 and e2["output"] == -1 and e1["output"] == 0
    assert e2["hpf"] == pytest.approx(20) and e2["highGain"] == 0      # lo demás queda neutro
    assert v["fx"][2]["enabled"] is False and v["fx"][3]["keyFrom"] == b["uid"]
    assert d["master_fx"][0]["key"] == "limiter" and d["master_fx"][0]["values"]["input"] == 4
    assert d["report"]["lost"] == {"Looper": 1}


def test_lo_que_no_es_un_proyecto_de_live(tmp_path, catalog):
    for n, data in (("a", b"hola"), ("b", gzip.compress(b"<Otro/>")), ("c", b""), ("d", gzip.compress(b"<Ableton></Ableton>")),
                    ("e", b'<!DOCTYPE x [<!ENTITY a "b">]><Ableton><LiveSet/></Ableton>'), ("f", gzip.compress(b"<Ableton>")[:-6])):
        f = tmp_path / f"{n}.als"
        f.write_bytes(data)
        with pytest.raises(Exception) as e:
            load(f, catalog, tmp_path)
        assert str(e.value)
    d = load(project(tmp_path / "vacio.als", [], packed=False), catalog, tmp_path)     # sin comprimir y sin pistas: vale
    assert d["tracks"] == [] and d["bpm"] == 120


def test_efectos_ida_y_vuelta(catalog):
    """Cada efecto con equivalente va a Live y vuelve con los mismos valores."""
    cat = {d["key"]: d for d in catalog}
    for key in aout.fxm.TO_LIVE:
        ps = cat[key]["params"]
        rng = np.random.default_rng(len(key))
        vals = {p["id"]: float(p["def"]) for p in ps}
        if key not in ("eq", "lineareq", "gain", "stereotool", "delay"):
            for live, pid, (to, back) in fxm.DEVICES[fxm.TO_LIVE[key]][2]:
                p = next(x for x in ps if x["id"] == pid)
                if pid not in ("character", "detector"):
                    vals[pid] = float(p["min"] + (p["max"] - p["min"]) * rng.uniform(.3, .6))
        if key == "glue":
            vals.update(attack=2.0, release=2.0, ratio=1.0)
        if key == "eq":
            vals.update(lowGain=3, mid1Freq=500, mid1Gain=-5, mid1Q=1.5, mid2Freq=2500, mid2Gain=2, highGain=-2, hpf=60, output=1.5)
        if key == "gain":
            vals.update(input=-4, pan=-30, mono=1)
        if key == "stereotool":
            vals.update(width=140, mono=120)
        if key == "delay":
            vals.update(sync=0, time=333, feedback=40, hp=200, lp=6000, mix=25, ducking=0, pingpong=1)
        w = aout.Writer(120, 4)
        devs, env = ET.Element("Devices"), ET.Element("Envelopes")
        assert w.device(devs, env, {"key": key, "values": vals, "enabled": True}), key
        back = fxm.to_afo(devs[0], 120.0, cat)
        got = {}
        for b in back:
            for k, v in b["values"].items():
                if b["key"] == key or key == "lineareq":
                    got[k] = v
        skip = {"stereotool": {"rotate", "swap", "mid", "side"}, "saturator": {"tone", "bias"}, "space": {"mode", "lowcut", "early"}}.get(key, set())
        if key == "lineareq":
            continue                                            # vuelve como EQ normal (Live no distingue)
        for k, v in vals.items():
            if k not in skip and not (key == "gain" and k == "output"):
                assert got[k] == pytest.approx(v, rel=2e-3, abs=2e-2), (key, k)


def test_el_xml_escrito_es_coherente(tmp_path, catalog):
    """Identificadores únicos, toda automatización apunta a algo, cada ruta existe y ningún número raro."""
    a = wav(tmp_path / "a.wav", 4)
    fx = [{"key": k, "enabled": True, "values": {p["id"]: p["def"] for p in next(d for d in catalog if d["key"] == k)["params"]},
           "automation": {}} for k in ("eq", "compressor", "delay")]
    fx[1]["automation"] = {"threshold": [[0, -10], [2, -30]]}
    fx[0]["automation"] = {"mid1Gain": [[0, 0], [1, 6]]}
    doc = {"bpm": 100, "meter": 4, "tracks": [
        {"uid": "a", "type": "audio", "name": "Voz & <coros>", "vol": 70, "pan": 50, "path": str(a), "fx": fx, "sends": [{"to": "x", "db": -6, "pre": False}],
         "trackAuto": {"volume": [[0, -6], [1, 0]], "pan": [[0, -1], [2, 1]]},
         "aclips": [{"start": 0, "length": 1, "offset": 0, "gain_db": -3, "fade_in": .1, "fade_out": .1, "speed": 1, "semitones": 0},
                    {"start": 2, "length": 1, "offset": 1, "gain_db": 0, "fade_in": 0, "fade_out": 0, "speed": 1.25, "semitones": 3.5}]},
        {"uid": "i", "type": "inst", "name": "Piano", "vol": 60, "pan": 80, "cfg": {"tr": 2}, "midi": [[0, 1, 60, 100], [1, 1, 64, 80]], "fx": []},
        {"uid": "x", "type": "aux", "name": "Sala", "vol": 70, "pan": 50, "fx": []}],
        "markers": [{"start": 0, "end": 2, "label": "Intro"}], "loop": {"on": True, "start": 0, "end": 4}, "master": {"pos": 70, "limiter": True}, "master_ceiling": -1}
    r = aout.write(doc, tmp_path, 'Mi: "canción"?', {"i": str(a)})
    assert r["missing"] == [] and Path(r["path"]).is_file() and Path(r["folder"]).name.endswith(" Project")
    root = ain.read(r["path"])
    ids = [e.get("Id") for e in root.iter() if e.tag in ("AutomationTarget", "ModulationTarget", "Pointee") or e.tag.endswith("Track")]
    assert len(ids) - ids.count(None) == len(set(ids) - {None})
    targets = {e.get("Id") for e in root.iter("AutomationTarget")}
    for e in root.iter("PointeeId"):
        assert e.get("Value") in targets
    assert int(root.find("LiveSet/NextPointeeId").get("Value")) > max(int(i) for i in ids if i)
    for e in root.iter("RelativePath"):
        assert (Path(r["folder"]) / e.get("Value")).is_file()
    for e in root.iter():
        assert e.tag == "UpperDisplayString" or e.get("Value") not in ("nan", "inf", "-inf", "None", "True", "False"), e.tag
    d = load(r["path"], catalog, tmp_path)
    t = by_name(d)
    v = t["Voz & <coros>"]
    for g, w in zip(v["aclips"], doc["tracks"][0]["aclips"]):
        for k in w:
            assert g[k] == pytest.approx(w[k], abs=2e-3), k
    assert v["trackAuto"]["pan"][-1] == [2, 1] and v["fx"][1]["automation"]["threshold"][-1][1] == pytest.approx(-30, abs=.01)
    assert v["fx"][0]["automation"]["mid1Gain"][-1][1] == 6
    assert [n[2] for n in t["Piano (editable)"]["midi"]] == [62, 66] and t["Piano (editable)"]["mute"] and not t["Piano"]["mute"]
    r2 = aout.write(doc, tmp_path, 'Mi: "canción"?', {"i": str(a)})       # no pisa el anterior
    assert r2["folder"] != r["folder"]


@pytest.mark.parametrize("genre", [0, 2])
def test_cancion_completa_va_a_ableton_y_vuelve(tmp_path, genre):
    """La ventana real: instrumentos, voces, bus, efectos, automatización y cortes; el sonido vuelve igual."""
    env = dict(os.environ, PYTHONPATH=str(ROOT / "app"), AFO_DATA_DIR=str(tmp_path / "data"), PYTHONIOENCODING="utf-8", AFO_GENERO=str(genre))
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tests" / "ventana_historial.py"), "ableton", str(tmp_path)], env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=420)
    f = tmp_path / "ableton.json"
    assert f.is_file(), r.stdout[-1500:] + r.stderr[-3000:]
    o = json.loads(f.read_text(encoding="utf-8"))
    assert o["sigue igual"] == [] and o["abre"] and o["guardado"]
    assert o["salida"]["missing"] == [] and o["salida"]["notes"] == [] and list(o["salida"]["printed"]) == ["AFO Bitcrusher"]
    assert o["sin guardar"] == ["", True, "Ida y vuelta", True]
    assert o["secciones"][0] == o["secciones"][1] and o["envios"][0] == o["envios"][1] and o["bucle"] == {"on": True, "start": 2, "end": 6}
    for a, b in zip(*o["nivel"]):
        assert a == pytest.approx(b, abs=.5)
