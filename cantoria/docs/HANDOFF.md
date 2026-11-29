# Relevo Cantoria · VOZ-01 · 29-11-2026

## Instrucción vigente

Fusionar Training M y Vocalis, centrarse en voz y canto, retirar las otras disciplinas y conservar AllForOne DAW. Nombre de trabajo: Cantoria. No se ha comprobado disponibilidad comercial del nombre. No se ha contactado ni ejecutado Claude.

Leer E:/AFO/AGENTS.md y docs/TAREAS.md. El checkout ya contenía cambios amplios en main; no incluirlos en commits de Cantoria. Cantoria es independiente en `cantoria/`, con runtime en `Programs/Cantoria-0.1.0`. Datos anteriores conservados; código de Training M retenido como respaldo histórico y sin entrada activa a las demás disciplinas. `main()` de Training M redirige a Cantoria. El antiguo runtime AFRuntime se conserva y no se borra. La distribución nueva de AF Hub contiene solo Cantoria y AFO; el antiguo gestor de paquetes se conserva en código para una futura integración revisada.

El commit VOZ-01 contiene únicamente el proyecto nuevo `cantoria/`. Las modificaciones de integración en `app/training_m/__main__.py`, `app/af_hub/` y apéndices de `Documentation/`/`docs/TAREAS.md` están aplicadas localmente sobre los lotes ECO previos sin confirmar. No se confirman archivos completos que mezclen esos trabajos. Copias exactas previas a esta intervención en `logs/cantoria/*before*` y `training_main.before.py`/`hub_gui.before.py`/`hub_Main.before.qml`. Los launchers anteriores también tienen copia; dos primeros runtimes de Cantoria están conservados para recuperar revisiones.

## Estado comprobado

- Compilación C++20/JUCE con MSVC 19.51 y Ninja: correcta. JUCE y ASIO SDK reutilizados del workspace.
- 27 pruebas propias: pasan. Señales declaradas sintéticas de 65–1046 Hz a 44.1/48/96 kHz, rechazo de silencio/ruido/DC/NaN, armónicos, desafinación, RMS/FFT, límites del generador, puntuación de silencio/nota equivocada/desplazamiento temporal, MIDI ida/vuelta y rechazo polifónico, persistencia/adaptación, actividad guiada y descansos, WAV nativo y análisis de archivo con puntuación integral. No son resultados de micrófono.
- 54 regresiones existentes: pasan (`test_ecosystem.py`, `test_ecosystem_training.py`, `test_vocal_training.py`). No se ejecutó autoprueba global AFO ni se reclaman reparados sus fallos heredados.
- Recorrido Qt por los 24 módulos y cuatro pestañas: correcto. Capturas en `logs/cantoria/ui`; contraste texto/fondo medido entre 7.44 y 16.11 según combinación. Revisión visual a 1240×840 y 1000×720; se corrigió altura mínima del gráfico y densidad de etiquetas.
- Ejecutables empaquetados Cantoria y AF Hub: abren y terminan `--smoke-test` con código 0. Evidencias `logs/cantoria/packaged-smoke`.
- WASAPI enumera cero entradas físicas en este equipo y una salida SMART TV. ASIO enumera ASIO4ALL v2, FL Studio ASIO y Steinberg built-in ASIO Driver, pero su presencia no prueba un micrófono funcional. No se abrió un panel de terceros ni se modificó configuración Windows para forzar una entrada.
- Instalador Inno Setup creado. Instalación aislada, ejecución de Cantoria/TrainingM/Vocalis/AFHub y desinstalación con código 0; perfil SQLite y archivo de usuario conservados. SHA256 del DAW antes/después idéntico: `2F42C35F8D042243F4EBA5ABF639942D93512F9AFFF223CE324B0619A5491066`. Evidencia: `logs/cantoria/installer-verification.log`, `install.log` y `uninstall.log`. No es una prueba en máquina limpia sin dependencias del desarrollador.

## Matriz funcional y límites

| Área | Implementado | Pendiente |
|---|---|---|
| Afinación/tesitura | YIN nativo, notas/cents/confianza, RMS, curva en tiempo real, percentiles observados y rango confirmado | Validación con voz y distintos micrófonos, calibración física; no clasificar tenor/soprano por extremos |
| Generador | 24 módulos; variantes de escalas/modos, intervalos 1–24 semitonos, arpegios, runs, eco, parámetros/rango/repeticiones/descansos | Cursos largos revisados, demostraciones vocales, más patrones rítmicos y progresión pedagógica validada |
| Técnica | Instrucciones y prácticas de respiración, calentamiento, registros, transiciones, resonancia, vibrato, dinámica, dicción, interpretación, improvisación y resistencia | No se detectan registros, técnica anatómica, pronunciación, fatiga ni calidad interpretativa; no hay diagnóstico médico |
| Evaluación | Afinación/cobertura por nota y ataque temporal aproximado, silencio sin puntos, compensación manual | Latencia de ida/vuelta, análisis de ataques dedicado y DTW; el onset actual es primera ventana sonora, no detector especializado |
| Perfil | SQLite, rango confirmado, historial por módulo, actividad guiada sin nota y dificultad según últimos 3 intentos | Identidad multiusuario, objetivos y rutinas de varias sesiones; migración semántica del historial antiguo |
| Laboratorio | WAV real, análisis de archivo hasta 10 min, RMS/pico/FFT/altura/dispersión descriptiva, reproducción | pYIN probabilístico, LPC/formantes, vibrato dedicado, comparación A/B y DTW; no llamar vibrato a desviación estándar |
| Canciones | Base local, LRC sincronizado, melodía MIDI 0/1 monofónica, exportación MIDI | Base+melodía+captura en un único transporte, separación vocal, importación de MIDI con mapa de tempo variable, piano roll/notación completa |
| Géneros | 14 patrones iniciales y guía; pop, rock, metal, rap, trap, R&B, soul, jazz, blues, ópera, teatro, reguetón, gospel, coral | Cursos especializados, criterio interpretativo por género, material musical revisado/licenciado |
| MIDI | Archivos monofónicos, eventos y tempo constante 40–220 BPM | Hardware MIDI en vivo y armonización polifónica |
| Integración | Alias de Training M/Vocalis, Hub de dos apps, instalador independiente y datos conservados | Intercambio editable de proyecto .afo y actualización/reparación autenticada |

La puntuación de módulos guiados no se presenta como evaluación objetiva de esa técnica. Los cantos especializados de mayor exigencia se mencionan como contenido pendiente de acompañamiento cualificado; no se dan ejercicios de distorsión ni resultados de salud. Los 24 módulos son una biblioteca inicial operativa, no 24 cursos completos.

## Fases siguientes para colaboración

1. Validar captura ASIO/WASAPI con hardware y voz real; medir latencia, desconexión, estabilidad y pérdidas. Nunca sustituir esta fase por tonos.
2. Crear un conjunto de voz consentido y anotado; mejorar YIN y añadir pYIN probabilístico con pruebas de octavas/ruido/voz soplada.
3. Sesión de evaluación inicial por notas sostenidas, cobertura mínima y confirmación de comodidad. No asignar clasificación vocal automática.
4. Pistas/notación y ejercicios rítmicos con subdivisiones y ataques; DTW y calibración por bucle físico.
5. Laboratorio de vibrato, LPC y A/B con límites explícitos; análisis fuera del hilo de presentación cuando haga falta.
6. Karaoke con transporte único para base, melodía, LRC y toma, conservando origen de toda puntuación.
7. Cursos por nivel y género revisados por docente vocal; rutinas de descanso y progreso sin sobreesfuerzo.
8. Intercambio con AFO, MIDI externo, accesibilidad y pruebas de rendimiento con sesiones largas.
9. Revisión de licencias y firma; instalar/actualizar/desinstalar en máquina limpia sin entorno de desarrollo ni unidad E.
10. Solo tras evidencia de esas fases, publicar como academia completa.

## Precauciones para el siguiente lote

No activar el runtime histórico de Training M en accesos directos nuevos. No borrar datos antiguos ni redefinir aciertos de teoría como afinación. No añadir DSP Python. La cola SPSC descarta muestras cuando se llena: una evaluación con pérdidas se invalida. El laboratorio de archivo toma el primer canal: usar voz mono aislada. La ventana YIN es de 80 ms con salto de 40 ms, con límites aproximados 55–1200 Hz. No prometer latencia física no medida.

## Actualización VOZ-02
La versión vigente es 0.1.1. Leer VOICE_FILE_CHECK.md: lectura float64 nativa y corrección de solicitud de canales ASIO; la entrada abre, pero las pruebas de 2 s recibieron silencio. Los 29 tests actuales pasan. La afirmación anterior de que ASIO no activaba entradas estaba afectada por un fallo de configuración ya corregido.

## UX-01 vigente
Cantoria 0.2.0 usa la experiencia descrita en DISENO_EXPERIENCIA.md y UX_HANDOFF.md. El coordinador anterior conserva las operaciones; el arranque normal muestra Inicio, sin formularios técnicos. No confundir el rediseño con homologación del micrófono o currículo completo.

## EX-01 vigente
Versión 0.3.0: leer EXERCISES_HANDOFF.md. Ejercicios por escala con modos Predeterminados, Personalizado y Libre. No se puntúa Libre y no se ha demostrado voz real en la entrada (pruebas ASIO en silencio).
