# Guía de diseño de interfaz de AllForOne

Resumen de estudio (noviembre 2026) aplicado a un DAW de zonas fijas. Cada regla dice de dónde sale y cómo se
comprueba en AllForOne. Lo que se puede medir, se mide en `--selftest` (contraste y tamaño de los
botones); lo demás se revisa con esta lista antes de dar un módulo por terminado.

Fuentes:
- Jakob Nielsen, *10 Usability Heuristics* — nngroup.com/articles/ten-usability-heuristics
- Ben Shneiderman, *Eight Golden Rules of Interface Design* — cs.umd.edu/~ben/goldenrules.html
- W3C, WCAG 2.2: 1.4.3 *Contrast (Minimum)* y 2.5.8 *Target Size (Minimum)*
- NN/g, *Progressive Disclosure* y *Visual Hierarchy*
- Laws of UX: Fitts, Hick y Proximidad — lawsofux.com
- Manual de Ableton Live 12, cap. 23 (*Working with Instruments and Effects*): convenciones de la vista
  de dispositivos.

## 1. Estado siempre visible (Nielsen 1, Shneiderman 3)

- **Barra de estado fija** abajo: dispositivo de audio (driver, salida, frecuencia, búfer y latencia),
  proyecto y si hay cambios sin guardar, y la ayuda del sitio donde está el ratón. Sin salida de audio,
  la barra lo dice en rojo, con texto e icono (no solo color), y lleva a «⚙ Audio».
- Toda acción responde al momento. Las menores, con un cambio en el propio control; las importantes
  (guardar, masterizar, exportar), con un aviso que dice el resultado («Guardado: canción.afo»).
- Las tareas largas (mezcla automática, master, búsqueda de plugins) muestran progreso y terminan con
  un cierre claro (Shneiderman 4).

## 2. El lenguaje del músico (Nielsen 2)

- Términos de estudio: pista, canal, rack, cadena, envío, master, bypass, preset. Nada de nombres
  internos (`fx~2`, `uid`, códigos de error).
- **Cada valor con su unidad** junto al control: dB, Hz, kHz, ms, s, %, BPM, LUFS.
- Mapeo natural: el orden de la cadena en pantalla es el orden de la señal (izquierda → derecha); los
  cables siguen el camino del sonido.

## 3. Control, deshacer y prevención de errores (Nielsen 3 y 5, Shneiderman 5 y 6)

- Lo destructivo y sin deshacer (borrar una pista, una versión de master) pide **confirmación en el
  mismo sitio**: el primer clic convierte el botón en «¿Borrar?», el segundo lo hace; si no, vuelve solo.
- Las ediciones de clip tienen deshacer / rehacer (Ctrl+Z / Ctrl+Y). Esc cierra o restaura.
- Los campos numéricos solo aceptan valores válidos (validador y rango); lo que no se puede hacer se
  desactiva y su ayuda dice por qué.
- Un error del programa nunca deja la interfaz rota: el puente devuelve `{"ok": false}` y el aviso
  dice qué pasó y qué hacer (Nielsen 9), y el detalle va a `logs/allforone.log`.

## 4. Consistencia (Nielsen 4, Shneiderman 1)

- Todos los módulos tienen la misma cabecera: color del módulo, título, modelo, □ maximizar, ✕ cerrar.
- Todos los dispositivos de efecto tienen la misma cabecera (como en Ableton): activador (círculo
  encendido = procesa; apagado = la señal pasa sin tocar), nombre, mover ◀ ▶, detalle ≡ y quitar ✕;
  doble clic en el nombre lo pliega.
- Mismo icono, color y sitio para el mismo concepto en todas partes. Colores reservados: el acento
  para la acción principal y la selección; el rojo, solo para grabar, recortes y errores.
- Colores y medidas salen del tema (`Theme.qml`), nunca fijos en un módulo.

## 5. Reconocer mejor que recordar (Nielsen 6, Shneiderman 8)

- Lo necesario para decidir está a la vista: el rack muestra de qué canal es; el master, su LUFS.
- Ayudas emergentes en todo botón con símbolo: qué hace y su atajo de teclado entre paréntesis.
- Estados vacíos con la acción siguiente visible («Sin efectos. + Agregar efecto»).

## 6. Expertos y principiantes (Nielsen 7, Shneiderman 2)

- Atajos estándar: Espacio reproducir / pausa, Ctrl+S guardar, Ctrl+O abrir, Ctrl+Z / Ctrl+Y
  deshacer / rehacer, Supr borrar, Ctrl+D duplicar, S dividir, Esc salir del maximizado.
- Los atajos nunca son la única vía: todo tiene botón.

## 7. Jerarquía, espacio y revelación progresiva (Nielsen 8, NN/g)

- **Rejilla de 4 px**: márgenes y separaciones en 4, 8, 12, 16, 24.
- **Tres tamaños de texto** por vista: etiqueta (11–12 px), valor / cuerpo (13–14 px) y título
  (16–19 px). Pesos 500–700.
- Proximidad: más espacio entre grupos que dentro de un grupo; el título de un grupo pegado a él. Un
  recuadro solo cuando el espacio no basta.
- Primero lo frecuente; lo avanzado (presets propios, automatización, latencia) en el detalle (≡).
  Como mucho dos niveles.
- Prueba del entrecerrado: con la vista desenfocada se ve primero lo más importante del módulo.

## 8. Contraste y tamaño (WCAG 2.2 AA) — se mide

- Texto normal ≥ **4,5 : 1** con su fondo; texto grande (≥ 24 px, o ≥ 18,5 px en negrita) ≥ 3 : 1.
  Sin redondear. Nada de bajar la opacidad del texto por debajo de eso.
- Controles e indicadores sin texto (bordes de campos, perillas, medidores) ≥ 3 : 1 con lo de al lado.
- **Objetivos de clic ≥ 24 × 24 px**; los de uso continuo (transporte) ≥ 32 px de alto.
- `--selftest` calcula el contraste de los pares de cada tema (texto sobre fondo, cabecera, cuerpo de
  cada módulo, dispositivos, campos) y falla si alguno no llega.

## 9. Fitts y Hick

- Lo frecuente, grande y cerca: transporte arriba a la izquierda; acciones de un módulo dentro de él.
- Pocas opciones a la vez y una recomendada (el botón principal lleva el acento).

## 10. Organización de un DAW (H1, 29-11-2026) — se mide

Lo que repiten los manuales de los DAW de uso diario y cómo queda aquí:

| Manual | Regla | En AllForOne |
|---|---|---|
| Logic Pro (barra de control), Cubase y Nuendo (barra de la ventana de proyecto) | Grupos con orden fijo: vistas, transporte y contadores, modos, dispositivo | Cabecera: vistas · transporte, tempo y tono · dispositivo, en una fila y sin pisarse (`headVistas`, `headTransporte`, `headDispositivo`) |
| Cubase (zonas) y Ableton Live (Detail View) | Lo elegido manda sobre el editor de abajo | Una pista recién creada queda elegida: el editor, el Inspector y la cabecera hablan de ella (`followSelection`) |
| Ableton Live (navegador y vista de ayuda) | La ayuda y las lecciones viven dentro del programa | Navegador › Tutorial (F1) |
| Logic Pro, Cubase (MixConsole) | La salida estéreo, siempre a la vista en el mezclador | Tira MASTER fija a la derecha: el desplazamiento no se la lleva |
| Los cuatro | Deshacer y rehacer, siempre en el mismo sitio | Siempre a la vista en la barra del Arreglo |
| Cubase y Logic (Key Editor, Piano Roll) | Las notas se editan con el ratón en la rejilla | Piano roll de notas con duración propia (`MidiRoll.qml`) |

- Una barra no corta textos a 1280 × 720: o cabe en su fila o pasa a otra.
- Un panel estrecho tiene un solo paso abierto y lo lleva a la vista; los cerrados ocupan 28 px.
- La ayuda de un botón se dibuja en la capa de la ventana: ninguna zona la recorta.
- El tutorial no es una copia de la interfaz: cada paso se comprueba mirando el proyecto, «Muéstrame»
  señala el control de verdad y «Hazlo por mí» llama a su misma función.
- La mezcla y el master son los de siempre: los instrumentos y la batería entran en la Mezcla automática
  con el audio que escribe el motor y siguen siendo notas.
- `--selftest` (líneas «H1:») mide la cabecera y las barras a 1280 × 720 y 1600 × 900, la tira MASTER, la
  selección y el Piano roll. `tools/seguir_tutorial.py` hace el tutorial entero con clics de ratón reales.

Fuentes: [Logic Pro](https://support.apple.com/en-kg/guide/logicpro/lgcp9ede81be/10.7.3/mac),
[Cubase Pro 15](https://www.steinberg.help/r/cubase-pro/15.0/en/cubase_nuendo/topics/project_window/project_window_toolbar_r.html),
[Nuendo 12](https://steinberg.help/nuendo/v12/en/cubase_nuendo/topics/project_window/project_window_overview_r.html),
[Ableton Live 12](https://www.ableton.com/en/live-manual/12/live-concepts/) y su
[Arrangement View](https://www.ableton.com/en/live-manual/12/arrangement-view),
[Sound On Sound (Cubase Pro 9)](https://www.soundonsound.com/reviews/steinberg-cubase-pro-9).

## 11. Símbolos y color antes que texto (H2, 29-11-2026) — se mide

- Ningún texto fijo pasa de 64 letras (el selftest recorre las vistas). Lo demás va en la ayuda del ratón:
  `Hint.qml` = icono + pocas palabras + explicación al pasar el cursor.
- Los iconos salen de `Icon.qml` (trazos, color del tema). Un botón solo con icono lleva siempre ayuda y atajo.
- Un instrumento tiene el mismo icono y color en Arreglo, Mezclador, Inspector y Pista nueva (`Main.qml · trackKind`).
- El estado es forma + color (✓ · ! · ×), nunca solo color.

## Lista de revisión de un módulo

1. ¿Dice lo que pasa (estado, progreso, resultado)?
2. ¿Usa palabras de músico y unidades en cada valor?
3. ¿Lo destructivo se confirma o se deshace?
4. ¿Su cabecera y sus controles son iguales a los demás?
5. ¿Tiene estado vacío con la acción siguiente?
6. ¿Cada botón de símbolo tiene ayuda (y atajo si lo hay)?
7. ¿Respeta la rejilla de 4 px, tres tamaños de texto y la proximidad?
8. ¿Contraste ≥ 4,5 : 1 y botones ≥ 24 px en los tres temas?
9. ¿Cabe en un símbolo y 64 letras, y lo demás va en la ayuda?
10. ¿Funciona igual en AllForOne, AllForOne Oscuro y Professional?
