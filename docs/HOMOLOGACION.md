# Homologación de AllForOne

## Criterio

Una pista tiene una identidad, un audio vigente, una cadena de efectos, sus envíos y sus tomas.
Arreglo, Mezclador e Inspector muestran y modifican esos mismos datos.
La mezcla automática aplica decisiones sobre ellos; después pueden editarse manualmente.
El master automático se integra en la cadena de salida existente.

## Referencias de DAW consultadas

Consultadas el 27 de noviembre de 2026:

- [Pro Tools: Edit Window](https://www.avid.com/pro-tools/user-guide/edit-window): controles de armado, monitor, solo/mute y E/S junto a las pistas; clips y reglas temporales en el arreglo.
- [Pro Tools: Mix Window](https://www.avid.com/es/pro-tools/user-guide/mix-window): tiras de canal, envíos, inserts, panorama y faders.
- [Ableton Live 12: grabación de nuevos clips](https://www.ableton.com/es/live-manual/12/recording-new-clips/): selección de entrada, armado compartido entre vistas, monitorización y grabación multipista desde el transporte; conservación de tomas en bucle.

Aplicación: REC visible en la pista; entrada y escucha en su Inspector; Grabar en el transporte.
La selección de otra pista no cambia automáticamente la pista de audio armada.
El modo de automatización dice Read/Touch/Latch/Write para que «R» no se confunda con grabar.
Los controles avanzados de punch y tomas deben seguir usando el mismo grabador del motor.
Actualmente las pistas armadas comparten la entrada y el modo de monitorización: no se promete un selector independiente por pista.

## Identidad Horizonte

Filosofía: «Una idea. Todo un sonido». Superficies de grafito azul para separar zonas sin competir con el material; turquesa para selección y acciones principales. El rojo identifica grabación y problemas. Los temas Claro y Grafito comparten semántica con Oscuro.
El icono círculo-cable enlaza la idea de continuidad con una f central. SVG como fuente; iconos e ICO derivados por Qt.
Los colores viven en Theme.qml y los temas, no en cada panel.

## UMC22: dos rutas de escucha

| Ruta | Ajuste | Lo que se escucha |
|---|---|---|
| Directa | Direct Monitor físico encendido; monitor del DAW apagado | Entrada sin efectos del ordenador, junto a la reproducción del DAW |
| Procesada | Direct Monitor físico apagado; monitor del DAW encendido | Entrada a través de los efectos de la pista y la salida del proyecto |

La [página oficial de UMC22](https://www.behringer.com/fr/products/0805-AAJ) especifica monitorización directa y enlaza ASIO4ALL para Windows. El interruptor físico no se controla desde AllForOne. La UMC22 admite hasta 48 kHz.

ASIO4ALL gestiona la entrada/salida; no ejecuta autotune ni elimina el tiempo de cálculo de los efectos.
Punto de partida para pruebas: 48 kHz y 128 muestras si el controlador ofrece esa opción; probar 64 únicamente si resulta estable. A 48 kHz, 128 muestras representan 2,67 ms **por bloque**, no la latencia total.
Hay que sumar entrada, salida, conversiones, búferes adicionales y efectos. Medir con bucle físico para conocer la ida y vuelta real.

AF-60 actualmente usa una ventana de 30 ms y declara 15 ms de latencia en `native/src/fx/FxPlugins.h`. La velocidad de corrección musical es otro parámetro; ponerla a cero no elimina la latencia de procesamiento.
La optimización de afinación en vivo queda explícitamente pendiente; no se modifica precipitadamente el DSP existente.

## Verificación y límites

`tests/test_homologacion.py` ejercita el QML y motor reales con una canción de prueba: identidad de pistas, tomas, fuentes, sends, inserts, persistencia y armado desde audio.
`tools/verify_tutorial.py` sigue las órdenes de la interfaz para importar, mezclar, comparar, masterizar, guardar y reabrir Horizonte. No sustituye una audición ni una revisión manual de todos los controles.
Los bloqueos actuales y resultados se resumen en [ESTADO_ACTUAL.md](ESTADO_ACTUAL.md).
