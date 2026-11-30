"""Contenido inicial original. Cada respuesta incluye una explicación."""
from dataclasses import dataclass
from afcore.music import NOTES, note_color
import random

@dataclass(frozen=True)
class Exercise:
    id: str
    academy: str
    question: str
    choices: tuple[str, ...]
    answer: int
    explanation: str
    midi: int | None = None
    notes: tuple = ()
    bpm: int = 120
    wave: int = 4
    pan: float = 0
    effects: tuple = ()
    color: str = ""

EXERCISES = (
    Exercise("voz-01", "Vocal", "Una nota sostenida baja de afinación. ¿Qué cambió?", ("Altura", "Paneo", "Tempo"), 0, "La afinación describe la altura respecto a una referencia; no diagnostica la salud vocal."),
    Exercise("oido-01", "Oído musical", "¿Cuántos semitonos tiene una quinta justa?", ("5", "7", "12"), 1, "Do a Sol: siete semitonos."),
    Exercise("tecnico-01", "Oído técnico", "¿Qué controla el ataque de un compresor?", ("La rapidez de reducción de ganancia", "La nota raíz", "El tempo"), 0, "El ataque determina la rapidez con que responde la reducción de ganancia."),
    Exercise("teoria-01", "Teoría", "¿Qué notas forman Do mayor?", ("Do-Mib-Sol", "Do-Mi-Sol", "Do-Fa-La"), 1, "La tríada mayor tiene raíz, tercera mayor y quinta justa."),
    Exercise("instrumentos-01", "Instrumentos", "En un teclado, ¿qué hay un semitono encima de Mi?", ("Fa", "Fa#", "Re#"), 0, "Mi y Fa son teclas blancas adyacentes separadas por un semitono."),
    Exercise("composicion-01", "Composición", "En Do mayor, ¿qué acorde es el dominante (V)?", ("Fa mayor", "Sol mayor", "La menor"), 1, "Sol es el quinto grado; su tríada es Sol-Si-Re."),
    Exercise("produccion-01", "Producción", "¿Para qué sirve una pista de referencia?", ("Comparar decisiones de producción", "Evitar guardar", "Aumentar automáticamente la calidad"), 0, "Permite comparar balance y arreglo a un volumen comparable."),
    Exercise("mezcla-01", "Mezcla y mastering", "¿Qué mide LUFS integrado?", ("Frecuencia fundamental", "Sonoridad a lo largo del programa", "Velocidad MIDI"), 1, "Es una medida de sonoridad del programa, distinta de su pico máximo."),
    Exercise("herramientas-01", "Herramientas", "La referencia La4 estándar corresponde a…", ("220 Hz", "440 Hz", "880 Hz"), 1, "Con referencia de 440 Hz, La4 es la nota MIDI 69."),
)

def color_exercise(midi: int = 60) -> Exercise:
    color = note_color(midi)
    return Exercise(f"color-{midi}", "Oído musical · nota-color", f"Escucha la nota y elige su nombre. Color de asociación: {color}", NOTES, midi % 12, "El color es una asociación mnemotécnica configurable; no implica sinestesia ni oído absoluto.", midi)

def grade(exercise: Exercise, choice: int) -> bool:
    if type(choice) is not int or not 0 <= choice < len(exercise.choices):
        raise ValueError("Respuesta fuera de rango")
    return choice == exercise.answer

PRACTICES = ("Nota-color", "Notas sin color", "Intervalos", "Acordes", "Escalas", "Ritmo", "Paneo", "Dinámica", "Ecualización", "Timbres")

def practice(kind, level=1, rng=None, palette=None):
    rng = rng or random.SystemRandom()
    if kind not in PRACTICES or level not in (1, 2, 3):
        raise ValueError("Práctica o nivel desconocido")
    root = rng.choice(range(60, 72))
    notes, bpm, wave, pan, fx, color = (), 120, 4, 0, (), ""
    academy = "Oído musical"
    if kind in ("Nota-color", "Notas sin color"):
        choices = list(NOTES)
        correct = NOTES[root % 12]
        notes = ((0., root),)
        if kind == "Nota-color":
            color = note_color(root, palette) if palette else note_color(root)
        question = "Escucha la nota. ¿Cuál es?"
        explanation = f"La nota era {correct}. Escúchala otra vez antes de pasar a la siguiente. Los colores son asociaciones personales."
    elif kind == "Intervalos":
        options = [("Segunda mayor", 2), ("Tercera mayor", 4), ("Quinta justa", 7)]
        if level > 1:
            options += [("Tercera menor", 3), ("Cuarta justa", 5), ("Octava", 12)]
        correct, semitones = rng.choice(options)
        choices = [x[0] for x in options]
        notes = ((0., root), (1., root + semitones))
        question = "¿Qué intervalo ascendente escuchas?"
        explanation = f"{correct}: {semitones} semitonos desde la primera nota."
    elif kind == "Acordes":
        options = [("Mayor", (0, 4, 7)), ("Menor", (0, 3, 7))]
        if level > 1:
            options += [("Disminuido", (0, 3, 6)), ("Aumentado", (0, 4, 8))]
        correct, steps = rng.choice(options)
        choices = [x[0] for x in options]
        notes = tuple((0., root + n) for n in steps)
        question = "¿Qué tipo de tríada escuchas?"
        explanation = f"Tríada {correct.lower()}: semitonos {', '.join(map(str, steps))} respecto a la raíz."
    elif kind == "Escalas":
        options = [("Mayor", (0, 2, 4, 5, 7, 9, 11, 12)), ("Menor natural", (0, 2, 3, 5, 7, 8, 10, 12)), ("Pentatónica mayor", (0, 2, 4, 7, 9, 12))]
        correct, steps = rng.choice(options)
        choices = [x[0] for x in options]
        notes = tuple((i * .6, root + n) for i, n in enumerate(steps))
        question = "¿Qué escala asciende en el ejemplo?"
        explanation = f"Era {correct.lower()}. Su estructura en semitonos desde la raíz es {steps}."
    elif kind == "Ritmo":
        correct, bpm = rng.choice([("Lento · 60 BPM", 60), ("Medio · 100 BPM", 100), ("Rápido · 160 BPM", 160)])
        choices = ["Lento · 60 BPM", "Medio · 100 BPM", "Rápido · 160 BPM"]
        notes = tuple((float(i), 72) for i in range(4))
        question = "Escucha los cuatro pulsos y reconoce el tempo."
        explanation = f"El ejemplo está a {bpm} pulsos por minuto; cada ataque marca una negra."
    elif kind == "Paneo":
        academy = "Oído técnico"
        choices = ["Izquierda", "Centro", "Derecha"]
        correct, pan = rng.choice(list(zip(choices, (-.9, 0, .9))))
        notes = ((0., root), (1., root + 7))
        question = "Con auriculares estéreo, ¿dónde se sitúa el sonido?"
        explanation = f"El panorama estaba en {correct.lower()}. En una salida mono esta diferencia no se conserva."
    elif kind == "Dinámica":
        academy = "Oído técnico"
        choices = ["Nivel reducido · −12 dB", "Nivel de referencia · 0 dB"]
        correct, gain = rng.choice(list(zip(choices, (-12, 0))))
        notes = ((0., root), (1., root + 7))
        fx = (("gain", {"output": gain}),)
        question = "Compara con Referencia A. ¿Cómo cambia el nivel en B?"
        explanation = f"B tenía {gain} dB respecto a la referencia; es ganancia real aplicada por AF-01."
    elif kind == "Ecualización":
        academy = "Oído técnico"
        choices = ["Graves recortados", "Sin filtro", "Agudos recortados"]
        correct = rng.choice(choices)
        parameters = {"hpf": 900} if correct == choices[0] else ({"lpf": 1000} if correct == choices[2] else {})
        fx = (("eq", parameters),)
        notes = ((0., 48), (1., 60), (2., 67), (3., 72))
        wave = 0
        question = "Compara A con B. ¿Qué región atenúa el filtro en B?"
        explanation = f"{correct}. AF-07 procesa el sonido real; compara nuevamente con A."
    else:
        choices = ["Seno suave", "Onda con armónicos"]
        correct, wave = rng.choice(list(zip(choices, (4, 0))))
        notes = ((0., root), (1., root + 7))
        question = "¿Qué timbre escuchas?"
        explanation = f"{correct}: misma familia de notas, distinta forma de onda del sintetizador nativo."
    rng.shuffle(choices)
    return Exercise(f"practica-{kind}", academy, question, tuple(choices), choices.index(correct), explanation,
                    notes=notes, bpm=bpm, wave=wave, pan=pan, effects=fx, color=color)
