# Tutorial «Tu primera canción» (H1)

Está dentro del programa: Navegador › Tutorial (F1). Once pasos en la ventana de verdad, con la canción de
`app/allforone/tutorial.py`, escrita para AllForOne y sin ningún audio de fuera (92 BPM, La menor, 24
compases, batería, bajo, piano, pad, campanas y voz).

| Paso | Qué se hace | Cuándo se da por hecho |
|---|---|---|
| 1 | Proyecto, tempo y tono | 92 BPM y La menor |
| 2 a 4 | Batería, bajo, piano, pad y campanas | pistas con notas |
| 5 | Secciones | marcadores en la regla |
| 6 | Voz cantada (IA local) o grabada | pista de audio con voz |
| 7 | Capas con IA: un instrumento en audio por sección, con movimiento | una pista de audio por capa |
| 8 | Escucharla | se reprodujo |
| 9 | Mezcla automática | terminó en este proyecto |
| 10 | Master automático | hay cadena automática en el master |
| 11 | Guardar y exportar | proyecto guardado |

«Muéstrame» lleva al control; «Hazlo por mí» usa la misma función que ese control. «Abrir la canción
terminada» abre `ejemplos/Tu primera cancion` si viene con el programa.

## Emularlo

```
python tools/seguir_tutorial.py                        # lo hace con clics y deja capturas en logs/tutorial
python tools/seguir_tutorial.py --sin-voz              # sin la voz ni las capas de la IA
python tools/seguir_tutorial.py --size 1280x720
python tools/seguir_tutorial.py --ejemplo "ejemplos/Tu primera cancion"   # regenera el ejemplo
```

La voz la canta ACE-Step en el equipo (modelo base, `docs/IA_LOCAL.md`); sin él, el paso ofrece grabarla.

## Tutorial de todo (ALFA-03)

En el mismo sitio (Navegador › Tutorial), una lista de capítulos: la ventana, grabar, audio y clips, notas y
batería, IA en tu equipo, mezclar, master y entrega, los 16 instrumentos y los efectos, familia por familia
(`app/allforone/lecciones.py`). Cada lección dice qué hacer y **qué tienes que oír**, en una línea cada cosa.

| Botón | Qué hace |
|---|---|
| Muéstrame | Abre el sitio y marca el control |
| Escuchar | Pone el efecto o el instrumento en el proyecto, con una frase que suena en bucle |
| Con efecto / Sin efecto | Compara al momento |
| Parar y quitar | Deja el proyecto exactamente como estaba |
| Bien / Algo falla | Apunta tu veredicto, con una nota si quieres |
| Guardar lista de escucha… | Un archivo de texto con lo oído, lo que falla y lo que queda |

Los veredictos se guardan en la carpeta de datos (`escucha.json`) y sobreviven a las actualizaciones. Este
tutorial es la **lista de escucha** del punto 3 de `Documentation/ALFA_1_0.md`: las pruebas comprueban que
cada lección se abre, suena, se quita y no toca el proyecto; si gusta o no, solo puede decirlo una persona.

`tests/test_lecciones.py` recorre todas; `tests/ventana_historial.py lecciones` lo hace en la ventana real.
