"""Tutorial de todo (docs/TUTORIAL.md): una lección por módulo, por efecto y por instrumento. Cada una dice qué
hacer (`text`), qué se tiene que oír o ver (`hear`) y dónde está (`go`, `show`); los efectos y los instrumentos se
prueban solos sobre la canción del tutorial, con y sin ellos, y tu respuesta queda en la lista de escucha.

La lista de escucha (datos/escucha.json) no sale del equipo: se guarda como texto solo si tú lo pides."""
from __future__ import annotations

import json
import time
from pathlib import Path

from . import paths

LINE = 64           # letras de un texto a la vista (guía de diseño); lo demás va en la ayuda

# ---------------------------------------------------------------- módulos y flujos
# (id, icono, título, qué hacer, qué se oye o se ve, detalle, dónde [goTo u «orden:…»], control que se señala)
_FLOWS: list[tuple[str, str, str, list[tuple]]] = [
    ("ventana", "todo", "La ventana", [
        ("inicio", "cancion", "Inicio", "Archivo › Inicio (F4): artistas, discos y canciones.", "Tus canciones, con su portada.",
         "Artista › Lanzamiento › Canción guarda cada proyecto en su carpeta de la biblioteca. «Proyecto suelto» no pregunta nada.",
         "orden:file.home", "homeSongs"),
        ("vistas", "seccion", "Arreglo y Mezclador", "Tab cambia de vista; F5 y F6 van directas.", "Los clips en una, los faders en la otra.",
         "F7 saca el Arreglo a otra ventana, para dos monitores.", "orden:view.arrange", "headVistas"),
        ("zonas", "piezas", "Navegador, Inspector y Detalle", "Ctrl+B, Ctrl+I y Ctrl+E las pliegan.", "Más sitio para la canción.",
         "Ctrl+Shift+R las devuelve a su sitio. El borde de cada zona se arrastra.", "orden:view.arrange", "inspector"),
        ("paleta", "info", "Buscar una orden", "Ctrl+K y escribe lo que quieres hacer.", "Sale la orden con su atajo.",
         "Todo lo que hay en los menús está aquí, también tus scripts.", "orden:view.palette", ""),
        ("deshacer", "deshacer", "Deshacer todo", "Ctrl+Z y Ctrl+Y, sea lo que sea.", "Vuelve lo de antes: pista, nota o efecto.",
         "Un solo historial para todo el proyecto, también para lo que hace la IA.", "orden:view.arrange", ""),
        ("temas", "abre", "Aspecto", "Botón Aspecto: luz, color y fondo.", "Con una imagen, el tema toma sus colores.",
         "Sin fondo, eliges un color y el resto es su complementario. «Guardar tema» lo deja en templates para compartirlo.", "orden:view.backdrop", "backdropBox"),
        ("audio", "altavoz", "Dispositivo de audio", "Archivo › Ajustes de audio (Ctrl+,).", "Suena por tu tarjeta, sin cortes.",
         "Búfer grande para mezclar (512), pequeño para grabar (128). El CPU y los cortes salen abajo.", "orden:file.audio", "perfMeter"),
        ("latencia", "tiempo", "Medir la latencia", "Ajustes de audio › Medir latencia.", "Una cifra clara y cerca de la del driver.",
         "Une una salida y una entrada con un cable, o acerca el micro al altavoz. «Compensar» coloca lo que grabes.",
         "orden:file.audio", "latencyBtn"),
    ]),
    ("grabar", "voz", "Grabar", [
        ("armar", "voz", "Armar y grabar", "Elige la pista de voz y pulsa R.", "La toma entra donde estaba el cursor.",
         "● en la barra hace lo mismo. Si no hay ninguna armada, graba en la elegida.", "cinta", "armRow"),
        ("clic", "metro", "Metrónomo", "C lo enciende.", "Clic fuerte en el primer tiempo.", "Suena por tu salida y nunca entra al exportar.",
         "orden:view.arrange", "clickBtn"),
        ("bucle", "bucle", "Grabar en bucle", "Marca un tramo en la regla, L, y graba.", "Una toma por vuelta.",
         "Las tomas quedan en la pista: elige la mejor en su selector.", "orden:view.arrange", "loopBtn"),
        ("punch", "seccion", "Pinchar un trozo", "Grabar › Punch, con el tramo marcado.", "Solo cambia ese trozo, sin clics.",
         "Lo de antes y lo de después se queda como estaba.", "cinta", "punchBtn"),
        ("tomas", "capas", "Elegir toma", "En la pista, el selector de tomas.", "Cambia la toma sin perder las otras.",
         "También quedan ahí Alinear, Rehacer con IA y Consolidar.", "orden:view.arrange", "takeSel"),
        ("teclado", "piano", "Teclado MIDI", "Pista › Tocar con el teclado MIDI.", "Suena al tocar, sin retraso que moleste.",
         "Sin teclado: A W S E D F T G Y H U J K del ordenador.", "piano", "midiArmBtn"),
        ("controles", "inst", "Perillas y pads", "Editar › Controles MIDI… y mueve un control.", "Tu perilla mueve el control, sin saltos.",
         "Vale para volumen, paneo, efectos y órdenes. Se guarda en el proyecto.", "orden:edit.midiMap", "midiMapStep"),
        ("atajos", "info", "Tus atajos", "Editar › Atajos de teclado… y clic en unas teclas.", "La orden responde a las nuevas.",
         "Si ya son de otra orden lo dice y no las cambia. ↺ vuelve a las de fábrica.", "orden:edit.keys", ""),
        ("miditoma", "notas", "Grabar notas", "Piano roll › ● y toca.", "Las notas salen en la rejilla.", "Q las cuantiza a la rejilla elegida.",
         "piano", "midiRecBtn"),
    ]),
    ("clips", "audio", "Audio y clips", [
        ("importar", "bajar", "Importar audio", "Archivo › Importar, o arrastra el archivo.", "Su onda en una pista nueva.",
         "WAV, FLAC, AIFF, MP3 y OGG. Se adapta a la frecuencia del proyecto sin cambiar el tono.", "audios", ""),
        ("mover", "paneo", "Mover y recortar", "Arrastra el clip o sus bordes.", "Cae en la rejilla y suena ahí.",
         "Ajustar a la rejilla se quita en Editar.", "orden:edit.toolMove", "arrMove"),
        ("cortar", "quitar", "Cortar", "S corta en el cursor; o la herramienta Cortar.", "Dos clips, sin clic en el corte.",
         "Ctrl+D duplica detrás.", "orden:edit.toolCut", "arrCut"),
        ("fundidos", "fadein", "Fundidos y ganancia", "Clip › Fundido de entrada y Normalizar.", "Entra suave; el pico, en −1 dBFS.",
         "También con las asas de las esquinas del clip.", "orden:view.arrange", "arrClipRow"),
        ("tempoclip", "tiempo", "Audio al tempo", "Clip › Tempo y tonalidad…", "Va con el metrónomo y en el mismo tono.",
         "O al revés: el proyecto al tempo del audio.", "orden:view.arrange", "arrClipInfo"),
        ("tonoclip", "tono", "Audio a la tonalidad", "Clip › Audio a la tonalidad del proyecto.", "Suena afinado con el resto.",
         "La velocidad no cambia.", "orden:view.arrange", "arrClipInfo"),
        ("alinear", "fijo", "Alinear a una guía", "Clip › Alinear a la guía…", "Las dobles caen con la voz principal.",
         "Solo cambia el tiempo; entra como toma nueva.", "orden:view.arrange", ""),
        ("tonoedit", "tono", "Editar el tono", "Clip › Editar tono.", "Nota a nota, sin sonar metálico.",
         "«A la escala» afina todo lo que se sale; «Aplanar» quita el vibrato de una nota.", "tono", "pitchEditor"),
        ("consolidar", "fijo", "Consolidar y congelar", "Pista › Consolidar · Congelar.", "Suena igual y baja el CPU.",
         "Congelada no se edita: se descongela cuando quieras.", "orden:view.arrange", ""),
        ("analizar", "info", "Analizar el proyecto", "Editar › Analizar el proyecto.", "Acordes y secciones arriba, en su sitio.",
         "Ctrl+Z lo quita.", "orden:view.arrange", "songLane"),
        ("auto", "crece", "Automatización", "Arreglo › Curvas, y dibuja en la pista.", "El volumen o el efecto sigue la curva.",
         "Cualquier parámetro de un efecto se automatiza desde su dispositivo.", "orden:view.arrange", "arrCurves"),
    ]),
    ("notas", "notas", "Notas y batería", [
        ("roll", "piano", "Piano roll", "Doble clic pone una nota; arrastra para alargar.", "Suena cada nota al ponerla.",
         "La velocidad es la altura de su barra.", "piano", "midiRoll"),
        ("escala", "notas", "Escala y acordes", "Instrumento › Notas › Escala y Acorde.", "Un dedo toca el acorde, siempre en tono.",
         "Inversión, rasgueo y humanizar en la misma fila.", "inst", "instNotes"),
        ("arp", "respira", "Arpegiador", "Instrumento › Arpegio.", "El acorde, nota a nota, a tempo.", "Modo, velocidad, octavas y largo.",
         "inst", "instArp"),
        ("patron", "plan", "Generar patrón", "Piano roll › Patrón.", "Un bajo o un arpegio distinto cada vez.",
         "Reglas musicales, no IA. «Volver a las notas de antes» lo quita.", "piano", "patBtn"),
        ("cuant", "fijo", "Cuantizar", "Q, con la pista elegida.", "Las notas caen en la rejilla.",
         "Fuerza y finales, junto a la rejilla.", "piano", "quantizeBtn"),
        ("bateria", "drum", "Batería de 16 pasos", "Cada casilla es un golpe.", "El ritmo cambia al momento.",
         "Cada carril tiene tono, caída, nivel y paneo.", "drums", "stepMode"),
        ("pads", "perc", "Tus sonidos en los pads", "Batería › Cargar, en el carril.", "Suena tu muestra en vez del sintetizador.",
         "«Corta» hace que dos carriles se callen entre sí (hi-hat).", "drums", "padLoad"),
    ]),
    ("ia", "chispa", "IA en tu equipo", [
        ("cancionia", "cancion", "Canción con IA", "+ Pista › IA: cuéntale la canción.", "Una canción entera con tu idea.",
         "ACE-Step, en tu tarjeta gráfica. Entra como pista.", "orden:track.generate", "songGen"),
        ("notasia", "notas", "Notas con IA", "Clip › Escribir notas con IA.", "Notas en tono, en el tramo marcado.",
         "Pistas normales: se editan en el Piano roll.", "piano", "aiNotesBtn"),
        ("capasia", "capas", "Capas con IA", "+ Pista › Capas: un instrumento.", "Toca encima, a tempo y en tono.",
         "En el Inspector salen las marcas A tiempo, En tono y Nivel.", "orden:track.layers", "partGen"),
        ("pedir", "letra", "Pedirlo con palabras", "Capas › «guitarra suave en la estrofa».", "La capa sale como la pediste.",
         "Entiende instrumento, sección, estilo y movimiento.", "orden:track.layers", "layerAsk"),
        ("piezas", "piezas", "Instrumental por piezas", "Pista › Instrumental por piezas (F8).", "Varias versiones de cada familia.",
         "Las variantes quedan como tomas.", "orden:view.lab", ""),
        ("rehacer", "rehacer", "Rehacer un trozo", "Clip › Rehacer con IA…", "Otro trozo, con el mismo aire.",
         "Entra como toma nueva: la de antes sigue ahí.", "orden:view.arrange", ""),
        ("version", "cancion", "Versión con IA", "Clip › Versión con IA…", "Lo mismo, con otro estilo.",
         "En una pista de la carpeta de la original.", "orden:view.arrange", ""),
        ("separar", "capas", "Separar en pistas", "Pista › Separar en pistas.", "Voz, batería, bajo… cada uno en su pista.",
         "Sumadas suenan como la original.", "orden:view.arrange", ""),
        ("regen", "rehacer", "Regenerar", "Inspector › Regenerar.", "Otra toma de la misma capa.",
         "Con los mismos ajustes o con otros.", "pista", "inspRegen"),
    ]),
    ("mezclar", "nivel", "Mezclar", [
        ("tira", "nivel", "Fader, paneo, M y S", "Mezclador (F6).", "Cada pista en su sitio y a su nivel.",
         "Los medidores cambian entre dB, LUFS y RMS.", "mezcla", "mixConsole"),
        ("envios", "bus", "Envíos y buses", "+ AUX y sube el envío en la tira.", "La misma reverb para varias pistas.",
         "Antes o después del fader.", "mezcla", "mixAddAux"),
        ("salida", "altavoz", "Salida de una pista", "Inspector › Salida (tarjetas de más de 2 salidas).", "La pista suena por otra salida.",
         "No pasa por el master ni entra en la mezcla exportada.", "orden:view.mixer", "inspOut"),
        ("vca", "nivel", "Grupos VCA", "+ VCA y añádele pistas.", "Un fader sube todas, sin juntarlas.",
         "Cada pista conserva sus envíos y efectos.", "mezcla", "mixAddVca"),
        ("carpetas", "seccion", "Carpetas", "La carpeta de la cabecera de la pista.", "Se pliegan y se oyen o callan juntas.",
         "Las pistas separadas llegan ya en una.", "orden:view.arrange", "folderBtn"),
        ("cadena", "piezas", "Cadena de efectos", "Pista › Ver su cadena de efectos.", "Se arrastra y cambia el orden.",
         "Antes y después, medidos, bajo la cadena.", "fx", "review"),
        ("lateral", "bus", "Cadena lateral", "Efecto con «Cadena lateral»: elige la pista.", "Baja cuando suena la otra.",
         "Compresor, Ducker, Puerta y más.", "fx", "keyRow"),
        ("autoafina", "tono", "Afinador de voz", "Efectos › «IA: afinar» en su tarjeta.", "La voz cae en la escala de la canción.",
         "De natural a robot con Velocidad.", "fx", ""),
        ("plugins", "mas", "Plugins VST3", "Navegador › Efectos › VST3.", "Tu plugin, con su ventana.",
         "Se buscan en las carpetas normales de Windows.", "fxlist", ""),
        ("mixauto", "plan", "Mezcla automática", "Mezclador › Mezcla automática…", "La voz delante y nada tapado.",
         "A/B compara; se cambia todo a mano.", "mezcla", "mixAutoBtn"),
    ]),
    ("acabar", "sinte", "Master y entrega", [
        ("masterauto", "plan", "Master automático", "Master › Efectos › Master automático.", "Más fuerte, sin aplastar ni cortar.",
         "Llega a la sonoridad del objetivo con el pico real por debajo del techo.", "fxm", "masterIaRun"),
        ("versiones", "capas", "Versiones del master", "Inspector › Master.", "Cada intento, con sus medidas.",
         "Se vuelve a cualquiera con un clic.", "master", ""),
        ("exportar", "bajar", "Exportar", "Archivo › Exportar mezcla…", "El archivo suena igual que aquí.",
         "WAV de 16, 24 o 32 bits, FLAC, MP3 y OGG: se elige al guardar. Archivo › Exportar el tramo del bucle… saca solo un trozo.", "orden:view.arrange", "menu_Archivo"),
        ("copia", "piezas", "Copia con todo", "Archivo › Guardar copia con todo…", "Se abre entera en otro equipo.",
         "Copia cada audio; si algo falta, al abrir te ayuda a buscarlo.", "orden:view.arrange", "menu_Archivo"),
        ("scripts", "letra", "Scripts", "Scripts › Abrir la carpeta de scripts.", "Tu orden sale en el menú.",
         "Python con la API afo, aparte del motor. Ctrl+Z los deshace.", "orden:view.arrange", "menu_Scripts"),
        ("recuperar", "deshacer", "Si se cierra de golpe", "Al volver: Inicio › Recuperar.", "La canción, como estaba.",
         "Copia automática cada pocos segundos.", "orden:file.home", "recoverBar"),
    ]),
]

# ---------------------------------------------------------------- efectos
# clave: (pista donde se oye, preset de fábrica, qué se tiene que oír)
_SRC = {"drums": "la batería", "bass": "el bajo", "chords": "el piano", "pad": "el pad", "lead": "las campanas",
        "voz": "la voz", "master": "el master"}
FX: dict[str, tuple[str, str, str]] = {
    "gain": ("chords", "Recorte −6 dB", "El piano, la mitad de fuerte. Nada más cambia."),
    "phasealign": ("drums", "Micro lejano (+1 ms)", "La batería, un pelín tarde."),
    "stereotool": ("pad", "Más ancho", "El pad se abre a los lados; en mono no se pierde."),
    "tuner": ("bass", "La 440", "No cambia el sonido. La nota del bajo, a la vista."),
    "routing": ("chords", "Cambiar lados", "Lo de la izquierda, a la derecha."),
    "strip": ("drums", "Caja", "La batería más cerca y con más cuerpo."),
    "fxlab": ("chords", "Paralelo con seco", "Vacío no cambia: mete efectos en A y B y cruza."),
    "eq": ("chords", "Teléfono", "El piano suena por un teléfono."),
    "lineareq": ("master", "Master: abrir", "Más aire arriba, sin cambiar el golpe."),
    "graphiceq": ("drums", "Sonrisa", "Más bombo y más platillos; menos medio."),
    "tilteq": ("chords", "Más oscuro", "El piano más apagado y cálido."),
    "resonance": ("lead", "Guitarra chillona", "Las campanas pitan menos y siguen claras."),
    "compressor": ("drums", "Batería paralela", "La batería más densa; los golpes siguen."),
    "glue": ("drums", "Bus de batería", "La batería suena a una sola cosa."),
    "limiter": ("master", "Fuerte", "Más fuerte, sin chasquidos ni bombeo feo."),
    "gate": ("drums", "Batería: cerrar", "Entre golpes, silencio. No corta el golpe."),
    "deesser": ("voz", "Fuerte (ancha)", "Las eses bajan; el resto de la voz, igual."),
    "transient": ("drums", "Batería con más golpe", "Más ataque en cada golpe."),
    "analogcomp": ("bass", "Válvula bus", "El bajo más parejo, sin notarse el efecto."),
    "multiband": ("master", "Grave firme", "El grave, quieto; lo demás, libre."),
    "upward": ("drums", "Batería con sala", "Sube la cola y lo flojo; los golpes, igual."),
    "expander": ("drums", "Batería seca", "Menos cola entre golpes, sin cortes bruscos."),
    "deplosive": ("voz", "Normal", "Las P y las B ya no golpean."),
    "ducker": ("pad", "Bombeo corto", "El pad se aparta con cada golpe de batería."),
    "rider": ("voz", "Voz", "La voz, siempre a la misma altura."),
    "envshaper": ("pad", "Bombeo", "El pad respira a negras con la canción."),
    "saturator": ("bass", "Tubo cálido", "El bajo más gordo, al mismo volumen."),
    "tape": ("drums", "7,5 ips cálida", "Más redonda y con menos brillo."),
    "clipper": ("drums", "Duro", "Golpes más fuertes y algo rotos."),
    "waveshaper": ("bass", "Fuzz", "El bajo, distorsionado del todo."),
    "bitcrusher": ("drums", "8 bits", "Batería de consola antigua."),
    "exciter": ("chords", "Aire", "Más brillo arriba, casi al mismo volumen."),
    "subgen": ("bass", "808 con peso", "Un grave nuevo, una octava por debajo."),
    "amp": ("chords", "Crunch", "El piano por un amplificador de guitarra."),
    "lofi": ("chords", "Vinilo viejo", "Crujidos y vaivén de disco viejo."),
    "delay": ("lead", "Ping-pong", "Ecos a un lado y a otro, a tempo."),
    "multitap": ("lead", "Crecida hacia la caja", "Ecos que van subiendo."),
    "tapeecho": ("lead", "Dub", "Ecos cada vez más oscuros y gastados."),
    "pitchdelay": ("lead", "Octava arriba", "Cada eco, una octava más agudo."),
    "diffdelay": ("lead", "Nube", "El eco se deshace en una nube."),
    "revdelay": ("lead", "Al revés", "Vuelve lo que sonó, al revés."),
    "space": ("lead", "Hall grande", "Las campanas en una sala grande, sin metal."),
    "shimmer": ("lead", "Octava celestial", "La cola sube como un coro de cristal."),
    "textureverb": ("pad", "Seda", "Una cola que ondula despacio."),
    "infinity": ("pad", "Cola eterna", "Al parar, la cola sigue y sigue."),
    "gatedverb": ("drums", "Caja de los 80", "Reverb grande que se corta de golpe."),
    "convolution": ("lead", "Catedral", "Las campanas en una catedral."),
    "analyzer": ("master", "Estándar", "No cambia el sonido. El espectro se mueve."),
    "tune": ("voz", "Robot (trap)", "La voz salta de nota en nota, muy afinada."),
    "harmonizer": ("voz", "Terceras arriba", "Una segunda voz encima, en tono."),
    "doubler": ("voz", "Estribillo ancho", "La voz doblada y abierta a los lados."),
    "dyneq": ("bass", "Bajo: graves controlados", "Las notas que retumban ya no sobresalen."),
    "denoise": ("voz", "Escuchar lo que quita", "Solo se oye el soplido que va a quitar."),
    "vocalrepair": ("voz", "Normal", "Menos chasquidos y respiraciones."),
    "vocalstudio": ("voz", "Voz lista", "Voz de disco con un solo módulo."),
    "trancegate": ("pad", "Trance clásico", "El pad cortado a semicorcheas."),
    "glitch": ("drums", "Final de compás", "El final de cada compás se repite."),
    "tapestop": ("drums", "Suena", "Igual; pulsa «Parar» y se frena como una cinta."),
    "granular": ("pad", "Cristales", "El pad roto en granos agudos."),
    "spectral": ("chords", "Robot", "El piano, en una sola nota metálica."),
    "chorus": ("chords", "Ensemble", "El piano más ancho y en movimiento."),
    "flanger": ("chords", "Avión", "El barrido de un avión que pasa."),
    "phaser": ("chords", "Profundo", "Olas que suben y bajan."),
    "tremolo": ("chords", "AutoPan", "El piano va de un lado a otro."),
    "rotary": ("chords", "Rápido", "Órgano de altavoz giratorio."),
    "freqshift": ("lead", "Campana", "Las campanas, desafinadas y metálicas."),
    "vocoder": ("chords", "Robot grave", "El piano habla como un robot."),
    "resonator": ("drums", "Acorde mayor", "La batería hace sonar un acorde."),
    "filtermotion": ("pad", "Barrido", "El filtro se abre y se cierra."),
    "masterdyn": ("master", "Centro firme", "Bombo y voz quietos; los lados, vivos."),
    "imager": ("master", "Agudo abierto", "Arriba más ancho; el grave, en el centro."),
    "oscilloscope": ("bass", "Grave", "No cambia el sonido. La onda, quieta."),
    "phasemeter": ("master", "Normal", "No cambia el sonido. La aguja, en positivo."),
    "dither": ("master", "CD 16 bits", "No se nota; solo un soplo bajísimo en silencio."),
    "matcheq": ("master", "Tono cálido", "La canción, algo más cálida."),
    "reference": ("master", "Igualada", "Carga una canción y cambia entre ella y la tuya."),
    "creativeconv": ("lead", "Cuerdas de fondo", "Detrás de cada nota, cuerdas."),
}
_KEY = {"ducker": "drums"}                              # los que necesitan oír a otra pista
_FX_ICON = {"Utilidades y señal": "ajustes", "Racks y cadenas": "piezas", "Ecualización y resonancias": "abre",
            "Dinámica y transitorios": "nivel", "Saturación y color": "sinte", "Delays y ecos": "rehacer",
            "Reverberación y espacios": "respira", "Medición y análisis": "info", "Voz profesional": "voz",
            "Ritmo y glitch": "tiempo", "Granular y espectral": "chispa", "Modulación y tono": "tono",
            "Filtros creativos": "bajo", "Mastering y análisis": "ancho", "FX creativos y sound design": "plan"}
_FX_PARTS = ("fxlab_b", "fxlab_end")                    # van dentro de FX Lab

# ---------------------------------------------------------------- instrumentos (Sequencer.insts): frase y qué se oye
INST: list[tuple[str, str]] = [
    ("chords", "Un piano de cola: golpe claro y cola natural."),
    ("bass", "Un bajo redondo, cada nota bien clara."),
    ("chords", "Golpes de batería, uno distinto por nota."),
    ("chords", "Una guitarra eléctrica pulsada."),
    ("pad", "Un colchón suave que entra despacio."),
    ("pad", "Una sección de cuerdas frotadas."),
    ("pad", "Un coro que canta vocales."),
    ("lead", "Campanas con cola larga y clara."),
    ("bass", "Un 808 grave que se desliza entre notas."),
    ("lead", "Un sinte con filtro y cuerpo."),
    ("lead", "Un timbre que cambia por dentro al sonar."),
    ("lead", "Carga un sonido tuyo: se toca con el teclado."),
    ("chords", "Un timbre de FM, de campana a piano eléctrico."),
    ("pad", "Carga un sonido tuyo: se vuelve una nube."),
    ("chords", "Teclas de órgano o piano eléctrico."),
    ("lead", "Una cuerda pulsada, calculada, no grabada."),
]


def chapters(catalog: list[dict], insts: list) -> list[dict]:
    """Capítulos con sus lecciones. `catalog` es el del motor e `insts` el de Sequencer.qml: salen todos."""
    out = []
    for cid, icon, title, rows in _FLOWS:
        out.append({"id": cid, "icon": icon, "title": title, "lessons": [
            {"id": f"{cid}.{i}", "kind": "flow", "icon": ic, "title": t, "text": x, "hear": h, "more": m, "go": go, "show": sh}
            for i, ic, t, x, h, m, go, sh in rows]})
    rows = []
    for v, pair in enumerate(insts):
        phrase, hear = INST[v] if v < len(INST) else ("chords", "")
        rows.append({"id": f"inst.{v}", "kind": "inst", "icon": "inst", "title": pair[0], "voice": v, "phrase": phrase,
                     "text": "Toca una frase de la canción en una pista suya.", "hear": hear,
                     "more": f"{pair[1]}. Sus perillas, abajo en Instrumento.", "go": "inst", "show": "instCard_" + str(v)})
    out.append({"id": "inst", "icon": "inst", "title": "Instrumentos", "lessons": rows})
    fams: dict[str, list] = {}
    for d in catalog:
        if d["key"] not in _FX_PARTS:
            fams.setdefault(d["family"], []).append(d)
    for fam, ds in fams.items():
        rows = []
        for d in ds:
            src, preset, hear = FX.get(d["key"], ("chords", "", ""))
            rows.append({"id": "fx." + d["key"], "kind": "fx", "icon": _FX_ICON.get(fam, "piezas"),
                         "title": d["name"].removeprefix("AFO "), "key": d["key"], "src": src, "preset": preset,
                         "side": _KEY.get(d["key"], ""), "text": f"En {_SRC[src]}" + (f", con «{preset}»." if preset else "."),
                         "hear": hear, "more": d["summary"], "go": "fx", "show": ""})
        out.append({"id": "fx:" + fam, "icon": _FX_ICON.get(fam, "piezas"), "title": fam, "lessons": rows})
    return out


# ---------------------------------------------------------------- lista de escucha
def _file() -> Path:
    return paths.user_data_dir() / "escucha.json"


def verdicts() -> dict:
    try:
        d = json.loads(_file().read_text(encoding="utf-8"))
        return {k: v for k, v in d.items() if isinstance(v, dict)} if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def set_verdict(lid: str, ok: bool | None, note: str = "") -> dict:
    """ok: True suena bien, False algo falla, None sin responder."""
    d = verdicts()
    if ok is None:
        d.pop(lid, None)
    else:
        d[lid] = {"ok": bool(ok), "note": note.strip()[:400], "when": time.strftime("%d-%m-%Y %H:%M")}
    tmp = _file().with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(_file())
    return d


def report(chs: list[dict], version: str = "") -> str:
    """La lista de escucha como texto: lo que falla primero, después lo aprobado y lo que falta."""
    d = verdicts()
    alls = [(c["title"], x) for c in chs for x in c["lessons"]]
    bad = [(t, x) for t, x in alls if d.get(x["id"], {}).get("ok") is False]
    good = [(t, x) for t, x in alls if d.get(x["id"], {}).get("ok") is True]
    left = [(t, x) for t, x in alls if x["id"] not in d]
    out = ["# Lista de escucha de AllForOne" + (f" {version}" if version else ""), "",
           f"{len(good)} bien · {len(bad)} con fallo · {len(left)} por escuchar · {len(alls)} en total", "", "## Algo falla", ""]
    out += [f"- **{x['title']}** ({t}): {d[x['id']]['note'] or 'sin nota'} — {d[x['id']]['when']}" for t, x in bad] or ["Nada."]
    out += ["", "## Suena bien", ""]
    out += [f"- {x['title']} ({t})" + (f": {d[x['id']]['note']}" if d[x["id"]]["note"] else "") for t, x in good] or ["Nada todavía."]
    out += ["", "## Por escuchar", ""]
    out += [f"- {x['title']} ({t}): {x['hear']}" for t, x in left] or ["Nada."]
    return "\n".join(out) + "\n"
