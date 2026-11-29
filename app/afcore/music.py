"""Teoría en temperamento igual; colores mnemotécnicos personalizables."""
import math

NOTES = ("Do", "Do#", "Re", "Re#", "Mi", "Fa", "Fa#", "Sol", "Sol#", "La", "La#", "Si")
COLORS = ("#D64545", "#CF6936", "#BC8C2F", "#9C9E36", "#58A044", "#339B75", "#27979F", "#377BC0", "#5D62C4", "#8D52BE", "#B34D9D", "#C74C71")

def frequency(midi: int, reference: float = 440.0) -> float:
    if type(midi) is not int or not 0 <= midi <= 127:
        raise ValueError("La nota MIDI debe estar entre 0 y 127")
    if not math.isfinite(reference) or reference <= 0:
        raise ValueError("Referencia inválida")
    return reference * 2 ** ((midi - 69) / 12)

def note_color(midi: int, palette=COLORS) -> str:
    frequency(midi)
    if len(palette) != 12:
        raise ValueError("Se requieren doce colores")
    return palette[midi % 12]
