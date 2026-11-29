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
