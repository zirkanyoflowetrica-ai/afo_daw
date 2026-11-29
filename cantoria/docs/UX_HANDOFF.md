# UX-01 · Experiencia aplicada · Cantoria 0.2.0

## Orden del trabajo

Se escribió primero `DISENO_EXPERIENCIA.md` y se preparó una propuesta visual de Inicio→Práctica→Resultado, mostrada al usuario antes de cambiar la aplicación. Después se implementó `experience.py`, una presentación Qt nativa sobre el coordinador y motor existentes. El diseño previo y las capturas posteriores están en `outputs/Cantoria-diseno/` del chat.

## Cambios de uso

- Inicio con una acción principal y accesos a calentar, afinar y abrir una grabación. Sin números de progreso inventados ni parámetros de audio.
- Biblioteca con cinco familias y acceso a los 24 módulos. La práctica comienza en una frase sencilla de afinación.
- Secuencia guiada Escuchar→Cantar→Revisar. El reloj real de reproducción habilita el turno de canto. Detener sigue accesible. Notas objetivo con nombres y curva de voz; correcciones expresadas como buscar una nota más grave/aguda o mantenerla.
- Sin señal: mensaje de recuperación y ninguna puntuación guardada. Los resultados con audio conservan afinación/cobertura; las técnicas guiadas mantienen autoescucha sin certificar técnica.
- Personalización en un diálogo: patrón, tono, velocidad, repeticiones, límites cómodos, notas de referencia y exportación MIDI.
- Mi voz concentra apertura, grabación, selección de tramos, curva real y escucha. El detalle técnico es opcional. Canciones reúne base, LRC y melodía MIDI.
- Progreso usa el historial SQLite existente. Configuración muestra una prueba sencilla con opciones de dispositivo desplegables. Estado de entrada comprobado separado de apertura del controlador.
- El lanzamiento normal usa la nueva experiencia; la clase `Window` anterior permanece como coordinador compatible, sin entrada de usuario a su interfaz anterior.

## Validación ejecutada

30 pruebas pasan: 29 de motor/generador/archivos y una prueba de recorrido Qt que comprueba inicio, jerarquía de tipografía aplicada, cobertura de módulos, escucha→turno, recuperación sin señal sin puntuación, personalización y ajustes. El reloj de la referencia se adelanta solo dentro de esa prueba de estados; no se generan muestras ni resultados de micrófono.

`verify_experience.py` abrió las seis secciones, recorrió los estados relevantes y analizó el WAV real del usuario: 5426 ventanas / 3 regiones, conservando el historial sin puntos artificiales. Capturas revisadas a 1320×880 y 1080×780. Se corrigió una caché de estilos tras reubicar widgets Qt. Contraste medido para texto, textos secundarios, lima y lila sobre los fondos: mínimo 6.80:1; botones principales ≥44 px. Archivo `contraste.json` junto a las capturas.

Los análisis y la síntesis siguen en C++. No se cambiaron AFO, dispositivos globales, proyectos ni modelos. El micrófono físico sigue pendiente de una prueba coordinada con el usuario: las comprobaciones ASIO anteriores entregaron silencio. La nueva interfaz no sustituye esa validación ni completa los cursos y análisis DSP pendientes.

## Distribución

Runtime nuevo `Programs/Cantoria-0.2.0`; anteriores conservados. Los launchers Cantoria/TrainingM/Vocalis/AFHub se versionan y guardan copia anterior al reemplazarse. Instalador `release/Cantoria-0.2.0-Setup.exe`. La comprobación aislada de instalación/desinstalación y apertura de las cuatro entradas se registra en `logs/cantoria/ux-installer.log` al cerrar este lote.

El commit UX-01 contiene solo `cantoria/`. Los apéndices de Documentation y tablero se mantienen como cambios locales sobre trabajos anteriores, sin confirmar cambios ajenos. No se ha ejecutado ni contactado Claude.
