# EX-01 · Cantoria 0.3.0 · Ejercicios por escala y canto libre

## Funciones y recorrido

Inicio → Crear una práctica, Aprender → Explorar ejercicios por escala, o navegación → Ejercicios. Escala, nota de inicio y extensión comparten una pantalla con tres modos:

- **Predeterminados:** nueve patrones construidos en los grados de la escala: subir/bajar, ascendente, descendente, tres notas, cinco notas, grados alternos, saltos 1–3–5, escalera de agilidad y nota sostenida. Velocidad, duración, vueltas y zona cómoda ajustables. No son escalas mayores disfrazadas: los intervalos proceden de la escala elegida.
- **Personalizado:** añadir notas de la escala y silencios, cambiar duración individual (¼, ½, 1, 2 o 4 pulsos), ordenar, quitar y deshacer; vista previa y escucha nativa. Se guardan con nombre y se recuperan en Mis ejercicios. El menú junto a Guardar exporta melodía MIDI.
- **Libre:** el usuario elige una escala y canta una canción propia o improvisa. Guías horizontales de la escala, curva real en directo, nombre de nota, cents y pertenencia a la escala. No hay secuencia objetivo, reloj de ejercicio ni puntuación de interpretación. Se guarda una toma al detener; sesión limitada a unos 9 min 50 s por el límite de captura existente. Volver a cantar crea una toma nueva.

15 escalas/modos: mayor/jónico, menor natural/eólico, menor armónica, menor melódica ascendente, dórico, frigio, lidio, mixolidio, locrio, pentatónica mayor y menor, blues mayor y menor, cromática y tonos enteros. «Grados alternos» se nombra así porque saltar un grado no siempre constituye una tercera en una pentatónica o cromática.

## Implementación

`exercises.py` valida definiciones versionadas, genera eventos y localiza notas en la escala por temperamento igual. Predeterminados/personalizados conservan la tonalidad al ajustar octavas para respetar la zona confirmada. Rechazan patrones imposibles y sesiones de más de 570 s. Los nombres del editor corresponden a la octava efectiva, también cuando se ajusta el inicio. Libre conserva la tónica seleccionada y permite notas fuera de la escala; no las califica como errores.

`exercise_editor.py` presenta los tres modos. El borrador se guarda en settings y la biblioteca en la tabla SQLite `vocal_exercises`, sin tocar intentos o puntuaciones. Guardar actualiza el ejercicio cargado; Nuevo inicia otro. Edición de secuencia reversible hasta 50 cambios. Solo admite 1–128 elementos personalizados, con al menos una nota. La interfaz conserva desplazamiento vertical a tamaños reducidos para evitar superposición; opciones de exportación secundarias en menú y zona cómoda en diálogo explícito.

`experience.py` reutiliza la captura JUCE y el analizador C++ existentes. Libre usa el modo de monitorización y nunca el evaluador de objetivos. La curva amplía su rango visual si la voz sale del rango mostrado, sin cambiar límites confirmados del perfil. Al navegar se detiene la captura y se conserva la toma. Se corrigió el regreso de un ejercicio externo/libre a la misma lección que estaba seleccionada, para regenerar sus notas y no heredar una secuencia vacía. La importación MIDI restablece también el estado normal de práctica.

## Evidencia

194 pruebas ejecutadas correctamente: incluyen las 135 combinaciones de 15 escalas × 9 patrones, pertenencia de notas a escala y rango, orden temporal, silencios/duraciones y MIDI ida-vuelta, biblioteca tras reabrir SQLite, actualización y copia, parámetros inválidos/NaN/límites de sesión, Libre en las 15 escalas y notas fuera de escala sin puntuación. Las pruebas Qt cubren edición, deshacer, guardado/carga, práctica, retorno al editor y cambio de Libre a lección normal. Los datos sintéticos pertenecen solo a pruebas; no se muestran como recepción de micrófono.

`verify_exercises.py` recorre los modos, guarda un ejercicio en un perfil de prueba y revisa capturas a 1320×880 y 1080×780. Prueba física acotada de unos 2 s con FL Studio ASIO: 1 entrada, 48 kHz, búfer 512, 47 ventanas, RMS máximo 0 y sin pérdidas. Libre se ejecuta y recibe silencio: sin curva inventada ni puntuaciones. Esto no demuestra recepción de una voz real; falta prueba coordinada con el usuario cantando. Capturas e informe JSON en `outputs/Cantoria-ejercicios` del chat; logs en `logs/cantoria/exercise-*`.

## Distribución y límites

Runtime `Programs/Cantoria-0.3.0`, instalador `release/Cantoria-0.3.0-Setup.exe`. Se conservan versiones anteriores y copias de launchers. AFO DAW no se modifica. Instalar/abrir/desinstalar en carpeta aislada se registra en `logs/cantoria/exercise-installer.log`. Continúan pendientes la validación de micrófono con voz, pYIN, cursos pedagógicos completos y sincronizar una base de canción con captura de Libre en un único transporte. En Libre las indicaciones de escala son referencias musicales, no diagnóstico ni juicio sobre decisiones expresivas.

Los cambios propios de `cantoria/` se confirman con EX-01; apéndices de Documentation y tablero siguen locales para no mezclar cambios anteriores. No se ha contactado ni ejecutado Claude.
