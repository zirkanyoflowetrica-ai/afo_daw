"""Productor con IA (PRO-01): lo que se pide en una frase se vuelve una instrumental en pistas con melodías por sección.

`parse` entiende instrumentos, secciones, movimiento y trato de sample (reglas fijas en español e inglés, sin modelo).
`prepare` mide la instrumental generada (tempo, tono, secciones) y guarda una copia que empieza en el primer pulso.
`arrange` decide qué pista calla en qué sección, como al montar una base. El audio lo tocan ACE-Step, Demucs y el
motor C++; aquí solo se lee y se decide."""
from __future__ import annotations

import re
import unicodedata

import numpy as np

from .ai_fit import key_fit
from .ai_music import STYLES
from .analysis import NOTES, SR, detect_key, detect_sections, detect_tempo, read_mono

# nombre, parte que sabe tocar el modelo, descripción en inglés, cómo se puede pedir (sin acentos)
INSTRUMENTS = [
    ("808", "Bajo", "deep 808 bass", r"808s?"),
    ("Contrabajo", "Bajo", "upright double bass", r"contrabajos?|upright bass|double bass"),
    ("Bajo", "Bajo", "bass guitar", r"bajos?|bass"),
    ("Guitarra eléctrica", "Guitarra", "clean electric guitar", r"guitarras? electricas?|electric guitars?"),
    ("Guitarra acústica", "Guitarra", "fingerpicked acoustic guitar", r"guitarras? (?:acusticas?|espanolas?|criollas?)|acoustic guitars?"),
    ("Ukelele", "Guitarra", "ukulele", r"ukeleles?|ukulele"),
    ("Charango", "Guitarra", "charango, bright plucked strings", r"charangos?"),
    ("Guitarra", "Guitarra", "guitar", r"guitarras?|guitars?"),
    ("Rhodes", "Piano / teclados", "rhodes electric piano", r"rhodes|pianos? electricos?|electric piano"),
    ("Órgano", "Piano / teclados", "hammond organ", r"organos?|organ|hammond"),
    ("Clavinet", "Piano / teclados", "funky clavinet", r"clavinets?"),
    ("Acordeón", "Piano / teclados", "accordion", r"acordeon(?:es)?|accordion"),
    ("Kalimba", "Piano / teclados", "kalimba melody", r"kalimbas?"),
    ("Marimba", "Piano / teclados", "marimba melody", r"marimbas?"),
    ("Campanas", "Piano / teclados", "music box bells melody", r"campan(?:as|itas)|caja de musica|bells?|music box"),
    ("Piano", "Piano / teclados", "piano", r"pianos?|teclados?|keys|keyboard"),
    ("Violín", "Cuerdas", "solo violin", r"violin(?:es)?|violins?|fiddle"),
    ("Chelo", "Cuerdas", "cello", r"chelos?|cellos?|violonchelos?"),
    ("Arpa", "Cuerdas", "harp arpeggio", r"arpas?|harp"),
    ("Cuerdas", "Cuerdas", "string section", r"cuerdas|strings|orquesta|orchestra"),
    ("Pad", "Sintetizador", "warm analog pad", r"pads?|colchon"),
    ("Arpegio", "Sintetizador", "synth arpeggio", r"arpegios?|arpegiador|arp"),
    ("Lead", "Sintetizador", "synth lead melody", r"leads?"),
    ("Pluck", "Sintetizador", "synth pluck melody", r"plucks?"),
    ("Sintetizador", "Sintetizador", "synth", r"sintes?|sintetizador(?:es)?|synths?"),
    ("Trompeta", "Metales", "trumpet", r"trompetas?|trumpets?"),
    ("Trombón", "Metales", "trombone", r"trombon(?:es)?|trombones?"),
    ("Metales", "Metales", "brass section", r"metales|brass|vientos"),
    ("Saxofón", "Maderas", "saxophone", r"saxos?|saxofon(?:es)?|sax|saxophones?"),
    ("Flauta", "Maderas", "flute", r"flautas?|flutes?|quenas?"),
    ("Clarinete", "Maderas", "clarinet", r"clarinetes?|clarinets?"),
    ("Maderas", "Maderas", "woodwinds", r"maderas|woodwinds"),
    ("Congas", "Percusión", "congas and bongos", r"congas?|bongos?"),
    ("Shaker", "Percusión", "shaker and tambourine", r"shakers?|maracas?|panderetas?|tambourine"),
    ("Percusión", "Percusión", "percussion", r"percusion(?:es)?|percussion"),
    ("Batería", "Batería", "drums", r"baterias?|drums?|bombo"),
    ("Coros", "Coros", "wordless choir harmonies", r"coros(?: (?:de fondo|vocales|de voces|angelicales))?|coro (?:de fondo|vocal|de voces|angelical)|choir|vocoder|voces de fondo"),
]
SECTIONS = [("Intro", r"intro(?:duccion)?"), ("Pre", r"pre ?coros?|pre ?estribillos?|subida"),
            ("Estribillo", r"coros?|estribillos?|hooks?|chorus"), ("Estrofa", r"versos?|estrofas?|verse"),
            ("Puente", r"puentes?|bridge"), ("Drop", r"drops?"), ("Final", r"final|outro|cierre")]
# «coro» es una sección solo si va como lugar («en el coro»): «coros de fondo» es un instrumento
PLACE = r"(?:en|para|durante|al|del?|a|in) (?:el |la |los |las |cada |todo el |toda la |the )?(?:segund[oa] |primer[oa]? |ultim[oa] )?"
MOTIONS = [("crece", r"crec\w*|sub\w* poco a poco|crescendo|rising"), ("paneo", r"pane\w+|de lado a lado|panned"),
           ("respira", r"respir\w+|pulsa\w*|sidechain"), ("abre", r"abr\w+|filtro que abre")]
TREATS = [("cortes", r"cortad[oa]s?|chop\w*|picad[oa]s?|troced\w+"), ("filtrado", r"filtrad[oa]s?|vinilo|apagad[oa]s?|muffled"),
          ("grave", r"octava (?:abajo|baja|grave)|mas graves?|pitched down")]
STYLE_WORDS = {"Trap": r"trap|drill", "Reguetón": r"regueton|reggaeton|dembow|perreo", "Hip hop": r"hip ?hop|boom ?bap|rap", "Lo-fi": r"lo ?fi",
               "R&B": r"r ?(?:&|n|and) ?b|soul", "Rock": r"rock|metal", "House": r"house", "Electrónica": r"electronica|edm|techno|trance",
               "Funk": r"funk", "Jazz": r"jazz|bossa", "Ambient": r"ambient(?:al)?", "Cinemático": r"cinematic[oa]|epic[oa]|orquestal", "Pop": r"pop"}
# Melodías que propone si no se pide ninguna: (instrumento, sección, movimiento, trato)
IDEAS = {
    "Trap": [("Campanas", "Intro", "abre", ""), ("Guitarra eléctrica", "Estrofa", "paneo", ""), ("Cuerdas", "Estribillo", "crece", ""),
             ("Flauta", "Puente", "respira", "filtrado")],
    "Reguetón": [("Pluck", "Intro", "abre", ""), ("Guitarra acústica", "Estrofa", "paneo", ""), ("Metales", "Estribillo", "fijo", "cortes"),
                 ("Marimba", "Puente", "paneo", "")],
    "Hip hop": [("Rhodes", "Intro", "abre", "filtrado"), ("Saxofón", "Estrofa", "paneo", "cortes"), ("Cuerdas", "Estribillo", "crece", ""),
                ("Flauta", "Puente", "respira", "")],
    "Lo-fi": [("Rhodes", "Intro", "abre", "filtrado"), ("Guitarra acústica", "Estrofa", "paneo", ""), ("Saxofón", "Estribillo", "respira", ""),
              ("Kalimba", "Puente", "paneo", "")],
    "Rock": [("Órgano", "Intro", "crece", ""), ("Guitarra eléctrica", "Estrofa", "paneo", ""), ("Cuerdas", "Estribillo", "crece", ""),
             ("Lead", "Puente", "fijo", "")],
    "House": [("Pad", "Intro", "abre", ""), ("Pluck", "Estrofa", "paneo", "cortes"), ("Metales", "Estribillo", "fijo", ""),
              ("Congas", "Estribillo", "paneo", "")],
    "": [("Pad", "Intro", "abre", ""), ("Guitarra", "Estrofa", "paneo", ""), ("Cuerdas", "Estribillo", "crece", ""),
         ("Flauta", "Puente", "respira", "")],
}
MAX_LAYERS = 8
QUIET = {"Intro": ("Bombo", "Caja / Clap", "Batería", "Bajo"), "Puente": ("Bombo", "Batería"), "Final": ("Bombo", "Caja / Clap", "Batería")}


def plain(text: str) -> str:
    t = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9&#.,;\n ]+", " ", t)


def _find(table, text: str) -> list[tuple]:
    """Lo que aparece en el texto, sin pisarse (lo primero de la tabla manda): (inicio, fin, fila)."""
    out: list[tuple] = []
    for row in table:
        for m in re.finditer(rf"\b(?:{row[-1]})\b", text):
            if not any(a < m.end() and m.start() < b for a, b, _ in out):
                out.append((m.start(), m.end(), row))
    return sorted(out, key=lambda x: x[0])


def instrument(name: str) -> dict:
    row = next((r for r in INSTRUMENTS if r[0] == name), None) or ("Guitarra", "Guitarra", "guitar", "")
    return {"label": row[0], "part": row[1], "prompt": row[2]}


def _layer(name, section="", motion="", treat="") -> dict:
    return {**instrument(name), "section": section, "motion": motion or "fijo", "treat": treat or ""}


def _mods(text: str) -> tuple[str, str]:
    mo, tr = _find(MOTIONS, text), _find(TREATS, text)
    return (mo[0][2][0] if mo else "", tr[0][2][0] if tr else "")


def _places(clause: str) -> list[tuple]:
    out = []
    for label, rx in SECTIONS:
        out += [(m.start(), m.end(), label) for m in re.finditer(rf"\b{PLACE}(?:{rx})\b(?! de fondo| vocal| de voces| angel)", clause)]
    return sorted(out)


def parse(text: str) -> dict:
    """Lo pedido: instrumentos de la base, melodías con su sección, estilo, tempo, tono y duración si se dicen."""
    t = plain(text.replace("♯", "#").replace("♭", " bemol"))
    out = {"base": [], "layers": [], "style": "", "bpm": 0, "key": "", "scale": "", "seconds": 0, "clean": ""}
    if m := re.search(r"\b(\d{2,3}) ?bpm\b", t):
        out["bpm"] = max(40, min(220, int(m[1])))
    if m := re.search(r"\b(\d{1,2}) ?min(?:utos?)?\b(?: y (\d{1,2}) ?s)?", t):
        out["seconds"] = int(m[1]) * 60 + int(m[2] or 0)
    elif m := re.search(r"\b(\d{2,3}) ?(?:s|seg|segundos?)\b", t):
        out["seconds"] = int(m[1])
    if m := re.search(r"\b(do|re|mi|fa|sol|la|si) ?(#|sostenido|bemol)? (mayor|menor)\b", t):
        pc = {"do": 0, "re": 2, "mi": 4, "fa": 5, "sol": 7, "la": 9, "si": 11}[m[1]]
        pc += {"#": 1, "sostenido": 1, "bemol": -1}.get(m[2] or "", 0)
        out["key"], out["scale"] = NOTES[pc % 12], "Mayor" if m[3] == "mayor" else "Menor natural"
    for style, rx in STYLE_WORDS.items():
        if re.search(rf"\b(?:{rx})\b", t):
            out["style"] = style
            break
    words = []
    for clause in re.split(r"[,;\n]|\. ", t):
        if not clause.strip():
            continue
        places = _places(clause)
        insts = [x for x in _find(INSTRUMENTS, clause) if not any(a <= x[0] < b for a, b, _ in places)]
        if not insts:
            words.append(clause.strip())
            continue
        if not places:
            mo, tr = _mods(clause)
            if mo or tr:                         # «violines que crecen»: una melodía, no la base
                out["layers"] += [_layer(x[2][0], "", mo, tr) for x in insts]
            else:
                out["base"] += [x[2][0] for x in insts if x[2][0] not in out["base"]]
                words.append(clause.strip())
            continue
        before = places[0][0] < insts[0][0]      # «en el coro flauta» o «flauta en el coro»
        for n, (a, b, label) in enumerate(places):
            if before:
                lo, hi = b, places[n + 1][0] if n + 1 < len(places) else len(clause)
                tail = clause[lo:hi]
            else:
                lo, hi = (places[n - 1][1] if n else 0), a
                mine = [x[0] for x in insts if lo <= x[0] < hi]
                last = next((x[0] for x in insts if x[0] >= b), len(clause))
                tail = clause[min(mine):last] if mine else ""
            mo, tr = _mods(tail)
            out["layers"] += [_layer(x[2][0], label, mo, tr) for x in insts if lo <= x[0] < hi]
    out["layers"] = out["layers"][:MAX_LAYERS]
    out["clean"] = ", ".join(words)
    return out


def plan(text: str, style: str = "") -> dict:
    """Receta completa: lo pedido y, si no se pidió ninguna melodía, las que propone el estilo."""
    p = parse(text)
    style = p["style"] or (style if style in STYLES and style != "Libre" else "")
    asked = bool(p["layers"])
    if not asked:
        p["layers"] = [_layer(*i) for i in IDEAS.get(style, IDEAS[""]) if i[0] not in p["base"]]
    cyc, n = ["Estribillo", "Estrofa", "Intro", "Puente"], 0
    for x in p["layers"]:                        # la sección que no se dijo se reparte
        if not x["section"]:
            x["section"] = cyc[n % 4]
            n += 1
    english = [instrument(b)["prompt"] for b in p["base"]]
    p["prompt"] = ", ".join(x for x in (p["clean"], ", ".join(english)) if x)
    return {**p, "style": style or "Libre", "asked": asked}


# ---------------- medir y preparar la instrumental ----------------
def form(bars: int) -> list[tuple[str, int]]:
    """Forma de canción para tantos compases; lo que sobra va al final."""
    u = 4 if bars >= 20 else 2
    n = bars // u
    if n < 2:
        return [("Estribillo", max(1, bars))]
    if n == 2:
        s = [("Estrofa", 1), ("Estribillo", 1)]
    else:
        s, left, turn = [("Intro", 1)], n - 1 - (1 if n >= 5 else 0), 0
        while left > 0:
            k = min(2, left)
            s.append((("Estrofa", "Estribillo", "Estrofa", "Estribillo", "Puente", "Estribillo")[turn % 6], k))
            left -= k
            turn += 1
        if n >= 5:
            s.append(("Final", 1))
    out = [(lab, k * u) for lab, k in s]
    out[-1] = (out[-1][0], out[-1][1] + bars - n * u)
    return out


def _level(y: np.ndarray, a: float, b: float) -> float:
    x = y[int(a * SR):int(b * SR)]
    return float(10 * np.log10(np.mean(np.square(x, dtype=np.float64)) + 1e-12)) if x.size else -120.0


def sections(y: np.ndarray, bpm: float) -> list[dict]:
    """Secciones con nombre: las que se oyen (cortes del análisis, encajados en compases); si no se distinguen al
    menos tres, la forma de canción. El estribillo es lo que suena más lleno."""
    bar = 240.0 / bpm
    bars = int(y.size / SR / bar + 0.15)
    if bars < 2:
        return [{"start": 0.0, "end": round(y.size / SR, 3), "label": "Estribillo"}]
    found = detect_sections(y, bpm, np.arange(0, y.size / SR, 60.0 / bpm))
    cuts = [0]
    for c in sorted({int(round(s["start"] / bar)) for s in found}):
        if c % 2 == 0 and c - cuts[-1] >= 2 and bars - c >= 2:
            cuts.append(c)
    segs = list(zip(cuts, cuts[1:] + [bars]))
    if not 3 <= len(segs) <= 9 or max(b - a for a, b in segs) > 16:
        at, out = 0, []
        for lab, n in form(bars):
            out.append({"start": round(at * bar, 4), "end": round((at + n) * bar, 4), "label": lab})
            at += n
        return out
    lev = [_level(y, a * bar, b * bar) for a, b in segs]
    intro = segs[0][1] <= 8
    top = max(lev[1 if intro else 0:])
    out, chorus = [], False
    for i, (a, b) in enumerate(segs):
        if i == 0 and intro:
            lab = "Intro"
        elif i == len(segs) - 1 and b - a <= 4 and lev[i] < top - 1.0:
            lab = "Final"
        elif lev[i] >= top - 0.8 and not (out and out[-1]["label"] == "Estribillo"):
            lab, chorus = "Estribillo", True
        elif chorus and i == len(segs) - 2:
            lab = "Puente"
        else:
            lab = "Estrofa"
        out.append({"start": round(a * bar, 4), "end": round(b * bar, 4), "label": lab})
    return out


def sharp(key: str) -> str:
    return {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#"}.get(key, key)


def first_beat(y: np.ndarray, bpm: float) -> float:
    """Segundos hasta el primer pulso, entre -0,4 y 0,6 de pulso: donde mejor caen los ataques, y sobre todo los graves
    (el bombo manda sobre los contratiempos)."""
    import librosa
    hop = 128
    S = librosa.feature.melspectrogram(y=y, sr=SR, n_fft=1024, hop_length=hop, n_mels=64)
    D = librosa.power_to_db(S, ref=np.max, top_db=70)
    up = np.maximum(0.0, np.diff(D, axis=1, prepend=D[:, :1]))
    hz = librosa.mel_frequencies(n_mels=64, fmax=SR / 2)
    env = np.zeros(D.shape[1])
    for band, w in ((hz < 160, 2.0), (hz >= 160, 1.0)):
        e = up[band].mean(axis=0)
        e = np.convolve(e, np.hanning(9) / np.hanning(9).sum(), "same")
        env += w * e / (e.std() + 1e-9)
    fr, beat, dur = SR / hop, 60.0 / bpm, y.size / SR
    best, phase = -1.0, 0.0
    for ph in np.arange(0.0, beat, 0.002):
        idx = np.round(np.arange(ph, dur, beat) * fr).astype(int)
        v = float(env[idx[idx < env.size]].mean())
        if v > best:
            best, phase = v, ph
    phase += 0.011                               # el filtro de ataques los ve antes de que suenen (medido)
    return float(phase - beat if phase > 0.6 * beat else phase)


def choose_key(fits: list[tuple], fit) -> tuple:
    """`fits`: [(encaje, nota, escala)], primero la pedida. La pedida manda si encaja casi igual de bien; si no, entre
    las que empatan con la mejor se queda la más cercana a lo pedido (misma tónica, o mismo modo)."""
    if not fits:
        return (0.0, "", "")
    best = max(fits, key=lambda f: f[0])
    asked = fits[0]
    if best[0] - asked[0] <= 0.06:
        return asked
    minor = asked[2].startswith("Menor")
    near = [(fit(asked[1], s), asked[1], s) for s in (("Mayor",) if minor else ("Menor natural",))]
    if best[2].startswith("Menor") != minor:     # el relativo: las mismas notas, en el modo pedido
        k = NOTES[(NOTES.index(best[1]) + (-3 if minor else 3)) % 12]
        near.append((fit(k, asked[2]), k, asked[2]))
    near = [f for f in near if f[0] >= best[0] - 0.02]
    return max(near, key=lambda f: f[0]) if near else best


def prepare(path: str, out: str, near_bpm: float, composed_key: str = "") -> dict:
    """Mide la instrumental y deja en `out` la copia que empieza en el primer pulso."""
    import soundfile as sf
    y = read_mono(path, 0.0, 0.0, 300.0)
    if y.size < SR * 5 or _level(y, 0, y.size / SR) < -55:
        raise ValueError("La instrumental salió en silencio: pide otra versión")
    tempo = detect_tempo(y, near_bpm)
    bpm = tempo["bpm"] if tempo["confidence"] >= 0.3 and tempo["bpm"] else near_bpm
    if near_bpm and bpm and abs(bpm / near_bpm - 1) < 0.004:
        bpm = near_bpm
    if not bpm:
        raise ValueError("No se encuentra el pulso de la instrumental: pide otra versión")
    first = first_beat(y, bpm)
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    n = int(round(abs(first) * sr))
    x = x[n:] if first >= 0 else np.concatenate([np.zeros((n, x.shape[1]), np.float32), x])
    k = min(len(x), int(0.003 * sr))
    x[:k] *= np.linspace(0, 1, k, dtype=np.float32)[:, None]
    sf.write(out, x, sr, subtype="PCM_24")
    y = read_mono(out, 0.0, 0.0, 300.0)
    cands, words = [], str(composed_key or "").split()
    if len(words) == 2 and sharp(words[0]) in NOTES:
        cands.append((sharp(words[0]), "Menor natural" if words[1].lower().startswith("min") else "Mayor"))
    dk = detect_key(y)
    if dk["key"]:
        cands.append((dk["key"], dk["scale"]))
    fits = [(key_fit(y, f"{k} {'minor' if s.startswith('Menor') else 'major'}") or 0.0, k, s) for k, s in cands]
    best = choose_key(fits, lambda k, s: key_fit(y, f"{k} {'minor' if s.startswith('Menor') else 'major'}") or 0.0)
    return {"path": out, "bpm": round(float(bpm), 2), "measured": tempo, "key": best[1], "scale": best[2], "keyFit": round(best[0], 2),
            "shift": round(first, 4), "seconds": round(len(x) / sr, 3), "sections": sections(y, bpm)}


# ---------------- arreglo: quién calla dónde ----------------
def arrange(stems: list[dict], secs: list[dict], seconds: float) -> dict:
    """Por pista, los tramos en que suena. En la intro, el puente y el final se quitan bombo, caja o bajo, salvo que
    la sección se quede vacía (a más de 16 dB de lo que sonaba)."""
    keep: dict[str, list] = {s["label"]: [] for s in stems}
    audio = {s["label"]: read_mono(s["path"], 0.0, 0.0, 300.0) for s in stems}
    n = min((v.size for v in audio.values()), default=0)
    audio = {k: v[:n] for k, v in audio.items()}
    # separadas que no suenan (la voz de una instrumental): fuera del arreglo, no se borran
    loud = {k: _level(v, 0, n / SR) for k, v in audio.items()}
    silent = [k for k, v in loud.items() if v < -40 and v < max(loud.values()) - 24]
    for k in silent:
        audio.pop(k), keep.pop(k)
    muted = []
    for sec in secs:
        a, b = sec["start"], min(sec["end"], seconds)
        if b - a < 0.01:
            continue
        off = [x for x in audio if x in QUIET.get(sec["label"], ())] if len(secs) >= 3 else []
        rest = [v for x, v in audio.items() if x not in off]
        if off and (not rest or _level(sum(rest), a, b) < _level(sum(audio.values()), a, b) - 16):
            off = []
        for x in audio:
            if x in off:
                muted.append({"track": x, "section": sec["label"], "start": a})
            elif keep[x] and abs(keep[x][-1][1] - a) < 1e-3:
                keep[x][-1][1] = b
            else:
                keep[x].append([a, b])
    end = min(seconds, max((s["end"] for s in secs), default=0.0))
    for r in keep.values():                      # la cola (reverbs) después de la última sección
        if r and abs(r[-1][1] - end) < 1e-3:
            r[-1][1] = seconds
    return {"keep": keep, "muted": muted, "silent": silent}


def chops(start: float, length: float, offset: float, bpm: float) -> list[dict]:
    """Sample cortado: corcheas del mismo compás en otro orden (la armonía se queda en su compás)."""
    step = 30.0 / bpm
    order = (0, 1, 0, 3, 4, 4, 6, 5)
    out, i = [], 0
    while i * step < length - 0.02:
        ln = min(step, length - i * step)
        src = (i // 8) * 8 + order[i % 8]
        if src * step + ln > length:
            src = i
        out.append({"start": round(start + i * step, 5), "length": round(ln, 5), "offset": round(offset + src * step, 5),
                    "fade_in": 0.003, "fade_out": min(0.012, ln / 4)})
        i += 1
    return out
