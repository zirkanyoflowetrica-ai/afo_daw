"""Página de AllForOne: `python web/build.py` escribe index.html, en/index.html, sitemap.xml, robots.txt y 404.html.
Una sola plantilla y un texto por idioma. Sin peticiones a otros sitios, sin cookies y sin medición de visitas."""
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = "https://zirkanyoflowetrica-ai.github.io/afo_daw/"      # al usar un dominio propio, se cambia solo aquí
REPO = "https://github.com/zirkanyoflowetrica-ai/afo_daw"
DOWNLOAD = REPO + "/releases"
VERSION = "0.4.0"
DATE = "2026-12-01"

ES = dict(
    lang="es", path="", other="en/", other_lang="en", other_name="English", locale="es_ES", up="",
    title="AllForOne: DAW gratis para Windows con IA en tu PC",
    desc="DAW gratuito y de código abierto para Windows. Graba, compón, mezcla y masteriza con IA que funciona en tu equipo, sin cuenta ni suscripción. VST3, ASIO y proyectos de Ableton Live.",
    nav=[("flujo", "Cómo se trabaja"), ("ia", "IA local"), ("mezcla", "Mezcla"), ("descarga", "Descarga"), ("dudas", "Preguntas")],
    skip="Ir al contenido",
    h1="Una canción entera, en tu PC y sin pagar.",
    lead="AllForOne es un DAW libre para Windows. Graba, compone, mezcla y masteriza; la IA trabaja dentro de cada pista y no sale de tu equipo.",
    cta="Descargar para Windows", src="Ver el código",
    under=f"Versión {VERSION} beta · Windows 11 de 64 bits · Gratis",
    look_t="El color también es tuyo", look_p="Elige uno: es el programa de verdad.",
    looks=[("fabrica", "Violeta"), ("coral", "Coral"), ("verde", "Verde"), ("fondo", "Montañas"), ("claro", "Claro")],
    shot_alt="Ventana de AllForOne con una canción: batería, bajo, piano, pad y campanas en el Arreglo, y sus efectos abajo. Aspecto",
    flow_t="De la idea al master, sin salir",
    flow_p="Cinco pasos sobre la misma línea de tiempo. Cada uno deja pistas, efectos y curvas que puedes tocar.",
    sections=["Idea", "Canción", "Mezcla", "Salida"],
    flow=[("Grabar", "Voz e instrumentos a la vez, con tomas, punch y latencia medida. ASIO y teclados MIDI."),
          ("Componer", "Piano roll, batería, 16 instrumentos y tus VST3. O pídele una pista a la IA."),
          ("Editar", "Afina nota a nota, alinea doblajes, cambia tempo y tono de un clip sin tocar el archivo."),
          ("Mezclar", "La mezcla automática deja faders, efectos y automatización. Todo se puede cambiar."),
          ("Masterizar", "Un master por plataforma, cada uno en su rack. Ninguno suena si no lo eliges.")],
    ai_t="La IA es un músico más de la sesión",
    ai_p="Escribe lo que quieres y elige dónde entra. Sale como pista de audio o como notas que puedes editar.",
    ai=[("Instrumentales y voces", "Canciones por texto, con tu letra si quieres, en el tempo y tono de tu proyecto."),
        ("Notas MIDI", "Melodías y acordes que se editan en el piano roll."),
        ("Separar y rehacer", "Saca voz, batería y bajo de un audio, o rehaz solo un tramo."),
        ("Mezclar y afinar", "Reconoce el género, dosifica la compresión paralela y explica lo que hizo.")],
    ai_note="30 segundos de música en unos 12 segundos, medido en una RX 7800 XT. Sin internet después de descargar los modelos.",
    ai_alt="Cuadro «Pista nueva» de AllForOne: se describe una instrumental de trap con piano y 808, y el programa reconoce estilo, tempo, tono e instrumentos",
    mix_t="Una mezcla que puedes abrir y entender",
    mix_p="Las pistas pasan por un bus de mezcla y de ahí al master. Lo que pone la IA lleva su etiqueta: lo ves, lo comparas con A/B y lo cambias.",
    mix_alt="Mezclador de AllForOne con faders, inserciones puestas por la mezcla automática, envíos, bus de mezcla y tres masters con su nivel en LUFS",
    fx_alt="Cadena de efectos de AllForOne: compresor y reverb con las perillas agrupadas y el espectro antes y después",
    facts=[("79", "efectos y herramientas propias"), ("VST3", "tus plugins, con su estado"), (".als", "abre y exporta proyectos de Ableton Live"),
           ("0 €", "sin cuenta, sin suscripción")],
    down_t="Descarga", down_p="Instalador para Windows 11 de 64 bits. El código completo está en GitHub.",
    req_h=["", "Para grabar y mezclar", "Para la IA"],
    req=[("Gráfica", "Cualquiera", "6 GB o más; mejor 16 GB (AMD, NVIDIA o Intel con Vulkan)"),
         ("Memoria", "Probado con 16 GB", "12 GB o más; mejor 32 GB"),
         ("Disco", "2 GB", "5 a 8 GB más para los modelos"),
         ("Sin gráfica", "Funciona", "Hasta 30 s por pista, más lento")],
    honest_t="Antes de instalar",
    honest=["Es una beta: guarda copias. El programa se recupera si se cierra, pero todavía está creciendo.",
            "El instalador no está firmado: Windows avisará. Elige «Más información» y «Ejecutar de todas formas».",
            "La exportación a Ableton aún no se ha comprobado en un Live real. Si la pruebas, cuéntalo.",
            "La interfaz está en español."],
    faq_t="Preguntas",
    faq=[("¿Es gratis de verdad?", "Sí. Es software libre con licencia AGPLv3: sin cuenta, sin suscripción y sin límite de pistas."),
         ("¿Mi música se sube a algún sitio?", "No. La IA funciona en tu equipo. La nube es opcional: guarda versiones en tu propia carpeta de OneDrive, Drive o Dropbox."),
         ("¿Puedo usar mis plugins?", "Sí, los VST3 de 64 bits. La búsqueda va en un proceso aparte: si un plugin se rompe, el programa sigue."),
         ("¿Abre proyectos de Ableton Live?", "Sí: pistas, notas, audios, envíos, automatización y los efectos con equivalente, con un informe de lo que cambió. También exporta."),
         ("¿Hay versión para Mac o Linux?", "Todavía no. Solo Windows 11 de 64 bits."),
         ("¿Puedo publicar lo que haga?", "La licencia del programa no limita tu música. Con la IA, revisa también las condiciones de cada modelo: el programa dice cuál usas.")],
    foot="Software libre, AGPLv3. Hecho con JUCE, Tracktion Engine y Qt. Ableton y Live son marcas de Ableton AG; AllForOne no tiene relación con esa empresa.",
    foot_links=[("Código", REPO), ("Fallos e ideas", REPO + "/issues"), ("Licencias", REPO + "/blob/main/THIRD_PARTY_NOTICES.md")],
    keywords=["DAW gratis", "IA local", "mezcla automática", "VST3", "código abierto"],
    features=["Grabación multipista", "Piano roll", "Generación de música local", "Mezcla automática", "Master por plataforma", "VST3", "ASIO", "Proyectos de Ableton Live"],
    nf_t="Esta página no existe", nf_a="Ir al inicio")

EN = dict(
    lang="en", path="en/", other="../", other_lang="es", other_name="Español", locale="en_US", up="../",
    title="AllForOne: free Windows DAW with AI on your own PC",
    desc="Free, open-source DAW for Windows. Record, compose, mix and master with AI that runs on your machine, with no account and no subscription. VST3, ASIO and Ableton Live projects.",
    nav=[("flujo", "How it works"), ("ia", "Local AI"), ("mezcla", "Mixing"), ("descarga", "Download"), ("dudas", "Questions")],
    skip="Skip to content",
    h1="A whole song, on your PC, for nothing.",
    lead="AllForOne is a free DAW for Windows. Record, compose, mix and master; the AI works inside each track and never leaves your machine.",
    cta="Download for Windows", src="See the code",
    under=f"Version {VERSION} beta · Windows 11 64-bit · Free",
    look_t="The colour is yours too", look_p="Pick one: this is the real program.",
    looks=[("fabrica", "Violet"), ("coral", "Coral"), ("verde", "Green"), ("fondo", "Mountains"), ("claro", "Light")],
    shot_alt="AllForOne window with a song: drums, bass, piano, pad and bells on the timeline, and their effects below. Look",
    flow_t="From idea to master, without leaving",
    flow_p="Five steps on one timeline. Each leaves tracks, effects and curves you can touch.",
    sections=["Idea", "Song", "Mix", "Out"],
    flow=[("Record", "Voice and instruments together, with takes, punch-in and measured latency. ASIO and MIDI keyboards."),
          ("Compose", "Piano roll, drums, 16 instruments and your VST3s. Or ask the AI for a track."),
          ("Edit", "Tune note by note, align doubles, change a clip's tempo and pitch without touching the file."),
          ("Mix", "The automatic mix leaves faders, effects and automation. You can change all of it."),
          ("Master", "One master per platform, each in its own rack. None plays unless you choose it.")],
    ai_t="The AI is one more musician in the session",
    ai_p="Type what you want and choose where it comes in. You get an audio track, or notes you can edit.",
    ai=[("Instrumentals and vocals", "Songs from text, with your lyrics if you like, in your project's tempo and key."),
        ("MIDI notes", "Melodies and chords you edit in the piano roll."),
        ("Split and redo", "Pull vocals, drums and bass out of a recording, or redo just one part."),
        ("Mix and tune", "Recognises the genre, doses parallel compression and explains what it did.")],
    ai_note="30 seconds of music in about 12 seconds, measured on an RX 7800 XT. No internet once the models are downloaded.",
    ai_alt="AllForOne's «New track» box: a trap instrumental with piano and 808 is described and the program recognises style, tempo, key and instruments",
    mix_t="A mix you can open and understand",
    mix_p="Tracks go through a mix bus and then to the master. Whatever the AI adds is labelled: see it, compare it with A/B, change it.",
    mix_alt="AllForOne mixer with faders, inserts added by the automatic mix, sends, mix bus and three masters with their LUFS level",
    fx_alt="AllForOne effect chain: compressor and reverb with grouped knobs and the spectrum before and after",
    facts=[("79", "built-in effects and tools"), ("VST3", "your plugins, with their state"), (".als", "opens and exports Ableton Live projects"),
           ("$0", "no account, no subscription")],
    down_t="Download", down_p="Installer for 64-bit Windows 11. The full source is on GitHub.",
    req_h=["", "To record and mix", "For the AI"],
    req=[("Graphics", "Any", "6 GB or more; 16 GB is better (AMD, NVIDIA or Intel with Vulkan)"),
         ("Memory", "Tested with 16 GB", "12 GB or more; 32 GB is better"),
         ("Disk", "2 GB", "5 to 8 GB more for the models"),
         ("No graphics card", "Works", "Up to 30 s per track, slower")],
    honest_t="Before you install",
    honest=["It is a beta: keep copies. The program recovers after a crash, but it is still growing.",
            "The installer is not signed, so Windows will warn you. Choose «More info» and «Run anyway».",
            "Exporting to Ableton has not been checked on a real copy of Live yet. If you try it, tell us.",
            "The interface is in Spanish only, for now."],
    faq_t="Questions",
    faq=[("Is it really free?", "Yes. It is free software under the AGPLv3: no account, no subscription and no track limit."),
         ("Is my music uploaded anywhere?", "No. The AI runs on your machine. The cloud is optional: it keeps versions in your own OneDrive, Drive or Dropbox folder."),
         ("Can I use my plugins?", "Yes, 64-bit VST3. Scanning runs in a separate process: if a plugin breaks, the program carries on."),
         ("Does it open Ableton Live projects?", "Yes: tracks, notes, audio, sends, automation and effects with an equivalent, with a report of what changed. It also exports."),
         ("Is there a Mac or Linux version?", "Not yet. 64-bit Windows 11 only."),
         ("Can I release what I make?", "The program's licence does not limit your music. With AI, also check each model's terms: the program says which one you are using.")],
    foot="Free software, AGPLv3. Made with JUCE, Tracktion Engine and Qt. Ableton and Live are trademarks of Ableton AG; AllForOne is not affiliated with that company.",
    foot_links=[("Code", REPO), ("Bugs and ideas", REPO + "/issues"), ("Licences", REPO + "/blob/main/THIRD_PARTY_NOTICES.md")],
    keywords=["free DAW", "local AI", "automatic mixing", "VST3", "open source"],
    features=["Multitrack recording", "Piano roll", "Local music generation", "Automatic mixing", "Master per platform", "VST3", "ASIO", "Ableton Live projects"],
    nf_t="", nf_a="")

e = html.escape
LOOK_BG = {"fabrica": "#16171d", "coral": "#1f1311", "verde": "#1f2721", "fondo": "#111720", "claro": "#f0f6ff"}


def ld(t):
    return json.dumps({"@context": "https://schema.org", "@graph": [
        {"@type": "SoftwareApplication", "@id": BASE + "#app", "name": "AllForOne", "alternateName": ["AllForOne DAW", "AFO DAW"],
         "description": t["desc"], "url": BASE + t["path"], "applicationCategory": "MultimediaApplication",
         "applicationSubCategory": "Digital Audio Workstation", "operatingSystem": "Windows 11", "softwareVersion": VERSION,
         "dateModified": DATE, "inLanguage": "es", "isAccessibleForFree": True, "license": "https://www.gnu.org/licenses/agpl-3.0.html",
         "downloadUrl": DOWNLOAD, "image": BASE + "img/og.png", "screenshot": BASE + "img/arreglo-fabrica.webp",
         "featureList": t["features"], "keywords": ", ".join(t["keywords"]), "sameAs": [REPO],
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}},
        {"@type": "WebSite", "@id": BASE + "#web", "name": "AllForOne", "url": BASE, "inLanguage": ["es", "en"]},
        {"@type": "FAQPage", "inLanguage": t["lang"], "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in t["faq"]]},
    ]}, ensure_ascii=False).replace("<", "\\u003c")


def head(t):
    u, url = t["up"], BASE + t["path"]
    other = BASE + (EN if t is ES else ES)["path"]
    es, en = (url, other) if t is ES else (other, url)
    return f"""<!doctype html>
<html lang="{t['lang']}" data-look="fabrica">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(t['title'])}</title>
<meta name="description" content="{e(t['desc'])}">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta name="color-scheme" content="dark light">
<meta name="theme-color" content="#16171d">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self'; style-src 'self'; font-src 'self'; script-src 'self'; manifest-src 'self'; base-uri 'none'; form-action 'none'">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="es" href="{es}">
<link rel="alternate" hreflang="en" href="{en}">
<link rel="alternate" hreflang="x-default" href="{en}">
<link rel="icon" href="{u}img/icon_32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{u}img/icon_256.png">
<link rel="manifest" href="{u}site.webmanifest">
<link rel="preload" href="{u}fonts/SpaceGrotesk-Bold.ttf" as="font" type="font/ttf" crossorigin>
<link rel="stylesheet" href="{u}style.css">
<meta property="og:type" content="website">
<meta property="og:site_name" content="AllForOne">
<meta property="og:title" content="{e(t['title'])}">
<meta property="og:description" content="{e(t['desc'])}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="{t['locale']}">
<meta property="og:locale:alternate" content="{(EN if t is ES else ES)['locale']}">
<meta property="og:image" content="{BASE}img/og{'' if t is ES else '-en'}.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(t['shot_alt'].split('. ')[0])}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(t['title'])}">
<meta name="twitter:description" content="{e(t['desc'])}">
<meta name="twitter:image" content="{BASE}img/og{'' if t is ES else '-en'}.png">
<script type="application/ld+json">{ld(t)}</script>
</head>
"""


def page(t):
    u = t["up"]
    nav = "".join(f'<a href="#{i}">{e(n)}</a>' for i, n in t["nav"])
    sw = "".join(f'<button type="button" class="sw sw-{k}" data-look="{k}" aria-pressed="{"true" if k == "fabrica" else "false"}">'
                 f'<i aria-hidden="true"></i>{e(n)}</button>' for k, n in t["looks"])
    rows = "".join(f'<li class="row r{n}"><div class="th"><h3>{e(a)}</h3></div><div class="lane"><p class="clip">{e(b)}</p></div></li>'
                   for n, (a, b) in enumerate(t["flow"], 1))
    secs = "".join(f"<span>{e(s)}</span>" for s in t["sections"])
    ai = "".join(f"<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>" for a, b in t["ai"])
    facts = "".join(f"<li><b>{e(a)}</b> {e(b)}</li>" for a, b in t["facts"])
    req = "".join(f'<tr><th scope="row">{e(a)}</th><td>{e(b)}</td><td>{e(c)}</td></tr>' for a, b, c in t["req"])
    faq = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in t["faq"])
    links = "".join(f'<a href="{l}">{e(n)}</a>' for n, l in t["foot_links"])
    return head(t) + f"""<body>
<a class="skip" href="#main">{e(t['skip'])}</a>
<header class="bar"><div class="in">
<a class="logo" href="#main"><img src="{u}img/icon_32.png" width="28" height="28" alt="">AllForOne</a>
<nav aria-label="AllForOne">{nav}</nav>
<a class="lang" href="{t['other']}" lang="{t['other_lang']}" hreflang="{t['other_lang']}">{t['other_name']}</a>
</div></header>
<main id="main">
<section class="hero in">
<h1>{e(t['h1'])}</h1>
<div class="say">
<p class="lead">{e(t['lead'])}</p>
<p class="go"><a class="btn" href="{DOWNLOAD}">{e(t['cta'])}</a><a class="btn ghost" href="{REPO}">{e(t['src'])}</a></p>
<p class="small">{e(t['under'])}</p>
</div>
</section>
<div class="in shot">
<img id="shot" src="{u}img/arreglo-fabrica.webp" width="1600" height="868" alt="{e(t['shot_alt'])}: {e(t['looks'][0][1])}" data-alt="{e(t['shot_alt'])}" fetchpriority="high">
<div class="pick"><p><b>{e(t['look_t'])}</b> {e(t['look_p'])}</p><div class="sws" role="group" aria-label="{e(t['look_t'])}">{sw}</div></div>
</div>
<section class="in" id="flujo">
<h2>{e(t['flow_t'])}</h2>
<p class="sub">{e(t['flow_p'])}</p>
<div class="arr"><div class="ruler" aria-hidden="true">{secs}</div><ol>{rows}</ol></div>
</section>
<section class="in two" id="ia">
<div><h2>{e(t['ai_t'])}</h2>
<p class="sub">{e(t['ai_p'])}</p>
<dl>{ai}</dl>
<p class="note">{e(t['ai_note'])}</p></div>
<img loading="lazy" src="{u}img/pista-nueva.webp" width="658" height="700" alt="{e(t['ai_alt'])}">
</section>
<section class="in" id="mezcla">
<h2>{e(t['mix_t'])}</h2>
<p class="sub">{e(t['mix_p'])}</p>
<img loading="lazy" class="wide" src="{u}img/mezclador.webp" width="1040" height="509" alt="{e(t['mix_alt'])}">
<img loading="lazy" class="wide" src="{u}img/efectos.webp" width="1600" height="282" alt="{e(t['fx_alt'])}">
<ul class="facts">{facts}</ul>
</section>
<section class="in" id="descarga">
<h2>{e(t['down_t'])}</h2>
<p class="sub">{e(t['down_p'])}</p>
<p class="go"><a class="btn" href="{DOWNLOAD}">{e(t['cta'])}</a></p>
<div class="two">
<div class="tw"><table><thead><tr><td></td><th scope="col">{e(t['req_h'][1])}</th><th scope="col">{e(t['req_h'][2])}</th></tr></thead><tbody>{req}</tbody></table></div>
<div class="honest"><h3>{e(t['honest_t'])}</h3><ul>{"".join(f"<li>{e(x)}</li>" for x in t['honest'])}</ul></div>
</div>
</section>
<section class="in" id="dudas">
<h2>{e(t['faq_t'])}</h2>
<div class="faq">{faq}</div>
</section>
</main>
<footer><div class="in"><p>{e(t['foot'])}</p><p class="fl">{links}</p></div></footer>
<script src="{u}site.js" defer></script>
</body>
</html>
"""


def write(name, text):
    f = HERE / name
    f.parent.mkdir(exist_ok=True)
    f.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    write("index.html", page(ES))
    write("en/index.html", page(EN))
    alt = "".join(f'<xhtml:link rel="alternate" hreflang="{h}" href="{BASE + p}"/>' for h, p in (("es", ""), ("en", "en/"), ("x-default", "en/")))
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
          'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "".join(f"<url><loc>{BASE + p}</loc><lastmod>{DATE}</lastmod>{alt}</url>\n"
                                                                  for p in ("", "en/")) + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n")
    write("site.webmanifest", json.dumps({"name": "AllForOne", "short_name": "AllForOne", "start_url": "./", "display": "browser",
                                          "background_color": "#16171d", "theme_color": "#16171d",
                                          "icons": [{"src": "img/icon_256.png", "sizes": "256x256", "type": "image/png"}]}, indent=1))
    write("404.html", f'<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
          f'<meta name="robots" content="noindex"><title>AllForOne</title><link rel="stylesheet" href="{BASE}style.css">'
          f'<body><main class="in hero"><h1>{ES["nf_t"]}</h1><p><a class="btn" href="{BASE}">{ES["nf_a"]}</a></p></main></body></html>\n')
    write(".nojekyll", "")
