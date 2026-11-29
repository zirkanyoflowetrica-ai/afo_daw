"""Contenido inicial original. Cada respuesta incluye una explicación."""
from dataclasses import dataclass
from afcore.music import NOTES, note_color

@dataclass(frozen=True)
class Exercise:
    id: str
    academy: str
    question: str
    choices: tuple[str, ...]
    answer: int
    explanation: str
    midi: int | None = None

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
