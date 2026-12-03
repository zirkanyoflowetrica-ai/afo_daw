# Pruebas y auditoría real · 28-11-2026

## Entorno observado
E:/AFO, rama main, HEAD inicial 4284a8c. Repositorio con cambios rastreados y no rastreados previos, conservados. AGENTS.md presente; CLAUDE.md no existía y se incorpora como entrada al protocolo. Build existente Ninja/Release, entorno .venv. No se descargan dependencias.

## Evidencia ejecutada
| Comando desde E:/AFO | Resultado | Registro |
|---|---|---|
| cmake --build build/win-release --parallel 2 | Código 0; ninja no work to do | logs/ecosystem/build-baseline.log |
| ctest --test-dir build/win-release --output-on-failure | 1/1 aprobado, 9,90 s | logs/ecosystem/ctest-baseline.log |
| .venv/Scripts/python.exe -m pytest tests/test_homologacion.py tests/mixer_v42 tests/test_live_mix.py tests/test_live_automation.py -q | 19 aprobadas, 1 omitida, 28,68 s | logs/ecosystem/pytest-baseline.log |
| .venv/Scripts/python.exe -m pytest tests/test_ecosystem.py -q | 12 aprobadas, 2,27 s | logs/ecosystem/pytest-ecosystem.log |

Para Python, establecer PYTHONPATH=E:/AFO/app. Las pruebas nuevas verifican SQLite tras reapertura, nota La4 renderizada por C++ y medida con FFT, actualización/reparación preservando versiones, corrupción, traversal/rutas Windows, bloqueo concurrente y fallo de activación conservando registro previo.

## Uso
TrainingM.bat abre el recorrido inicial. AFHub.bat abre el panel. AFHub.bat --help muestra CLI; list lista paquetes. install CARPETA, update CARPETA y repair CARPETA validan un paquete local confiable (package.json + archivos). verify ID informa archivos ausentes/corruptos. No borrar manualmente versiones o datos sin revisar sus referencias.

No se afirma suite completa, audición humana, captura vocal, latencia de hardware, funcionamiento offline de instaladores independientes ni calidad pedagógica avanzada. La compilación incremental sin trabajo confirma consistencia del árbol compilado, no es recompilación limpia.

## Verificación visual y autoprueba final
- Ventanas Training M y AF Hub cargadas con Qt offscreen, capturadas y revisadas. Registros ui-training.log y ui-hub.log, capturas training_m.png y af_hub.png en logs/ecosystem/. Se corrigieron fuentes y estilo Basic compartido para evitar controles ilegibles en captura.
- AFO --selftest terminó con código 1. Un [FAIL]: distribución del mezclador con tiras cortadas a 1600×900, 1920×1061 y 1924×1061. Registro logs/ecosystem/afo-selftest.log; informe JSON y capturas en logs/ecosystem/afo-selftest-data/logs/. En esta ejecución grabación de prueba, exportación de stems y congelación avanzaron; no equivale a captura física con UMC22.
- No se ha recompilado desde cero ni empaquetado ninguno de los programas nuevos.

Repetición tras cambios de interfaz: 12 pruebas nuevas aprobadas en 2,32 s (pytest-ecosystem-final.log); QML Training M recargado y capturado sin errores. Commit de implementación c9b3691 incluye exclusivamente ECO-01; los cambios previos del tablero se mantuvieron fuera del commit. Comparación del diff previo confirma preservación de cambios rastreados ajenos.

## ECO-02 · Verificación ampliada y distribución 0.2.0
Requisito reforzado del usuario: sin BAT para usar las apps, prioridad a Training M y experiencia de academia con rutas e interpretación visual, tomando Yousician como referente funcional.

| Verificación ejecutada | Resultado | Evidencia |
|---|---|---|
| pytest test_ecosystem + test_ecosystem_training | 40 aprobadas en 52,21 s | logs/ecosystem/revision2/training-tests.log |
| Recorrido Qt con reloj y motor reales | 16 comprobaciones aprobadas, incluida interpretación, exportación y reapertura | functional/report.json, functional-final.log |
| Notas MIDI 60–71 | Audio C++ medido con FFT, cada frecuencia dentro de ±6 Hz | pruebas parametrizadas |
| A/B de ganancia, panorama y EQ | −12 dB medidos; separación estéreo y filtro comprobados | test_ecosystem_training.py |
| Ejecución visible de TrainingM.exe | Ventana cargada sin PYTHONPATH ni entorno virtual; reproduce por Windows Audio a 48 kHz/480 muestras; recupera 2 intentos/1 acierto de la prueba previa | observación de UI nativa y visible-data/training_m/progress.sqlite3 |
| Uso sin tocar | Práctica finalizada al 0%; no genera aciertos por animación | observación de UI nativa |
| AFHub.exe | Ventana ejecutada, instalación gráfica, comprobación, corrupción controlada de recurso de prueba y reparación correctas; revisión anterior conservada | visible-data/af_hub/installed.json |
| Compilación Nuitka y launchers C++ | Código 0; ejecutables root TrainingM.exe/AFHub.exe/AllForOne.exe; runtime autónomo Programs/AFRuntime-0.2 | package.log y nuitka.xml |
| Inno Setup | Instalador generado; instalación silenciosa de prueba código 0 en .cache/ecosystem-install-test | installer-build.log, install-test.log |
| Voz desde archivo existente de AFO | Horizonte - Voz.wav, 40 s; 69,4% de frames con altura detectada, mediana MIDI 60,112 | vocal-file-analysis.json |
| Micrófono | No validado: el driver Windows Audio enumera inputs=[]; la UI informa ausencia de entrada | inspección real del motor; no sustituida por audio falso |

La mediana del archivo vocal no evalúa la interpretación de una melodía contra una nota fija ni certifica salud vocal. Las tomas físicas requieren entrada de micrófono.

AFO empaquetado: una ejecución anterior generó informe passed=true pero falló al imprimir sin consola. Una ejecución posterior con stdout/stderr redirigidos terminó en código 1 con fallos de parallax y distribución. Qt offscreen tampoco cerró la autoprueba: AttributeError en _native_mixer_checks. No se afirma homologación completa de AFO. Su EXE original se conserva; solo se actualizó MixBody.qml con copia anterior en revision2/MixBody-installed-before.qml.

Las rutas «revision2/…» anteriores son relativas a logs/ecosystem/. Las pruebas no usan los datos normales del alumno. Los BAT creados en ECO-01 se retiraron; los BAT históricos de desarrollo de AFO permanecen.

Actualización de distribución: reinstalar el instalador final en la carpeta de prueba dio código 0 y conservó data/preserve-test.txt. Desinstalar dio código 0, quitó TrainingM.exe y mantuvo ese dato. Se verificó que el destino resuelto estaba dentro de E:/AFO/.cache. No se desinstaló la instalación normal.

Corrección durante QA de AFO: copiar el MixBody.qml completo del source al EXE introdujo dependencia de mixer.lanes inexistente en su versión empaquetada. Se restauró MixBody-installed-before.qml y se aplicó únicamente la expresión de altura. El source y sus cambios previos permanecen intactos. No se publicará esa mezcla incompatible como entrega.

## ECO-03 · Voz
26 pruebas aprobadas entre vocal y ecosistema. Se midió altura con señales armónicas, rechazo de silencio y ruido, orden de las notas y reinicio de la duración si se pierde afinación. Qt abrió la pantalla de voz, reprodujo la referencia nativa y comprobó el diagnóstico sin entrada. Windows enumera solo el televisor como dispositivo de audio. Captura y resultados en logs/ecosystem/revision3/. La prueba física de canto requiere una entrada habilitada.

AFO 0.3.0 ejecutó su autoprueba en primer plano y reportó SELFTEST OK con el panel compatible y la corrección de altura. Informe en logs/ecosystem/revision2/afo-foreground-data/logs/selftest_report.json.

El recorrido general de interfaz pasó 17 comprobaciones al incorporar la pantalla Voz. Una prueba de extremo a extremo alimentó PCM estéreo por el mismo lector de la aplicación, comprobó la desviación de una nota incorrecta y que el expediente se guardara solo al terminar la frase.

TrainingM.exe 0.2.1 abrió sin entorno virtual. Con la ventana visible se pulsaron Voz, Escuchar frase y Probar micrófono. La referencia reprodujo y la app mostró el diagnóstico de entrada vacía. El instalador 0.2.1 compiló y se instaló en .cache/ecosystem-install-021 con código 0. Se verificó la presencia del ejecutable y de la pantalla Voz en esa copia.

## VOZ-01 · Cantoria 0.1.0 · 29-11-2026
27 pruebas propias y 54 regresiones existentes ejecutadas y correctas; compilación MSVC C++20/JUCE correcta; recorrido Qt de 24 módulos y 4 pestañas, contraste mínimo medido 7.44:1; Cantoria/Hub empaquetados --smoke-test código 0. Logs en logs/cantoria. WASAPI inputs=[]; ASIO enumera drivers pero micrófono físico sin validar. No se ejecutó homologación completa AFO. Detalles y límites en cantoria/docs/HANDOFF.md.


Instalador: instalación aislada, ejecución de las cuatro entradas y desinstalación correctas; perfil SQLite y archivo de datos conservados. SHA256 del DAW sin cambios. Evidencia: logs/cantoria/installer-verification.log. Esta prueba comparte el Windows de desarrollo; no sustituye una máquina limpia.

## VOZ-02 · Cantoria 0.1.1 · 29-11-2026
Archivo vocal real: 3 regiones de actividad (00:20.68–01:24.36, 02:06.36–02:49.72, 02:51.36–03:01.76), 5426 ventanas / 1241 con altura. Se corrige rechazo WAV float64 y la apertura ASIO con cero canales solicitados. ASIO ahora abre 1 entrada; las pruebas recibieron silencio digital. Configuración FL Studio ASIO/canal 1 guardada; archivo recordado, selector de regiones y curva visible en laboratorio. 29 pruebas propias correctas. Relevo completo: cantoria/docs/VOICE_FILE_CHECK.md. No se convirtió el archivo en resultados ficticios de micrófono ni se modificó el original.

## UX-01 · Cantoria 0.2.0 · 29-11-2026
Se organiza y muestra una propuesta visual antes de implementar. Nueva experiencia nativa: Inicio, Aprender, Canciones, Mi voz y Progreso; práctica Escuchar→Cantar→Revisar; personalización y configuración avanzada apartadas del flujo inicial. Notas con nombres, curva real, mensajes comprensibles y recuperación sin señal sin puntuación. Se conservan los 24 módulos, grabación, MIDI, análisis del archivo real y datos. 30 pruebas pasan; recorrido y capturas normal/mínimo, contraste mínimo 6.80:1. Relevo: cantoria/docs/UX_HANDOFF.md; diseño previo: cantoria/docs/DISENO_EXPERIENCIA.md. El micrófono físico y los cursos completos continúan pendientes de validación/desarrollo.

## EX-01 · Cantoria 0.3.0 · Ejercicios y Libre
Ejercicios incorpora 15 escalas/modos y 9 patrones predeterminados, editor de notas/silencios/duraciones con deshacer, vista previa, guardado/carga SQLite y exportación MIDI. Tercera opción Libre para canción propia: guías de escala y posición de voz en directo, sin melodía obligatoria ni puntuación; toma local al detener. Presentación revisada normal/mínimo con desplazamiento cuando hace falta. 194 pruebas pasan; comprobación ASIO real recibe silencio sin inventar curva ni puntos. Detalles y relevo: cantoria/docs/EXERCISES_HANDOFF.md. Versiones anteriores y DAW conservados.

## HUB-01 · AF Hub 0.4.0 · 29-11-2026
Launcher independiente renovado, dos tarjetas con estados reales Instalar/Abrir, detección de programas existentes y vínculo manual. Instalación offline de Cantoria/AFO con paquetes incluidos, hashes, aislamiento y activación de versiones. Instalador con identidad AF propia, asistente español y accesos directos. 15 pruebas unitarias y pruebas reales de instalación/verificación de ambos programas; Cantoria empaquetado abre, AFO abre su GUI real con perfil de prueba. Instalación/apertura/desinstalación de AF Hub verificadas, datos y DAW original conservados. Paquete completo ~473 MB; sin servidor ni actualización remota ficticia. Empaquetado futuro de Cantoria deja de reemplazar AFHub.exe. Relevo: afhub/docs/HANDOFF.md.
# Pruebas y auditoría real · 28-11-2026

## Entorno observado
E:/AFO, rama main, HEAD inicial 4284a8c. Repositorio con cambios rastreados y no rastreados previos, conservados. AGENTS.md presente; CLAUDE.md no existía y se incorpora como entrada al protocolo. Build existente Ninja/Release, entorno .venv. No se descargan dependencias.

## Evidencia ejecutada
| Comando desde E:/AFO | Resultado | Registro |
|---|---|---|
| cmake --build build/win-release --parallel 2 | Código 0; ninja no work to do | logs/ecosystem/build-baseline.log |
| ctest --test-dir build/win-release --output-on-failure | 1/1 aprobado, 9,90 s | logs/ecosystem/ctest-baseline.log |
| .venv/Scripts/python.exe -m pytest tests/test_homologacion.py tests/mixer_v42 tests/test_live_mix.py tests/test_live_automation.py -q | 19 aprobadas, 1 omitida, 28,68 s | logs/ecosystem/pytest-baseline.log |
| .venv/Scripts/python.exe -m pytest tests/test_ecosystem.py -q | 12 aprobadas, 2,27 s | logs/ecosystem/pytest-ecosystem.log |

Para Python, establecer PYTHONPATH=E:/AFO/app. Las pruebas nuevas verifican SQLite tras reapertura, nota La4 renderizada por C++ y medida con FFT, actualización/reparación preservando versiones, corrupción, traversal/rutas Windows, bloqueo concurrente y fallo de activación conservando registro previo.

## Uso
TrainingM.bat abre el recorrido inicial. AFHub.bat abre el panel. AFHub.bat --help muestra CLI; list lista paquetes. install CARPETA, update CARPETA y repair CARPETA validan un paquete local confiable (package.json + archivos). verify ID informa archivos ausentes/corruptos. No borrar manualmente versiones o datos sin revisar sus referencias.

No se afirma suite completa, audición humana, captura vocal, latencia de hardware, funcionamiento offline de instaladores independientes ni calidad pedagógica avanzada. La compilación incremental sin trabajo confirma consistencia del árbol compilado, no es recompilación limpia.

## Verificación visual y autoprueba final
- Ventanas Training M y AF Hub cargadas con Qt offscreen, capturadas y revisadas. Registros ui-training.log y ui-hub.log, capturas training_m.png y af_hub.png en logs/ecosystem/. Se corrigieron fuentes y estilo Basic compartido para evitar controles ilegibles en captura.
- AFO --selftest terminó con código 1. Un [FAIL]: distribución del mezclador con tiras cortadas a 1600×900, 1920×1061 y 1924×1061. Registro logs/ecosystem/afo-selftest.log; informe JSON y capturas en logs/ecosystem/afo-selftest-data/logs/. En esta ejecución grabación de prueba, exportación de stems y congelación avanzaron; no equivale a captura física con UMC22.
- No se ha recompilado desde cero ni empaquetado ninguno de los programas nuevos.

Repetición tras cambios de interfaz: 12 pruebas nuevas aprobadas en 2,32 s (pytest-ecosystem-final.log); QML Training M recargado y capturado sin errores. Commit de implementación c9b3691 incluye exclusivamente ECO-01; los cambios previos del tablero se mantuvieron fuera del commit. Comparación del diff previo confirma preservación de cambios rastreados ajenos.

## PRO-01 · 29-11-2026
selftest 223/223; tests/test_productor.py, test_live_mix.py y test_live_automation.py: 28 aprobadas; test_ai_fit.py con el productor: 62. Producción real con IA en la ventana: 13/13, La menor, 86 BPM, −15,0 LUFS. Mezcla de 10 pistas reales: −14,7 LUFS, −2 dB. Nada se ha escuchado: son medidas.

## FX-01 · 29-11-2026
Primera pasada de tests/test_fx_nuevos.py: 29 aprobadas y 8 fallos (4 del motor: afinador, de-plosive, de-ess y signo del desplazador; 4 de las propias pruebas). Corregidos y repetidos: 9/9. Autoprueba: 222/222. Son medidas de señal, sin audición humana.

## FX-02 · 29-11-2026
Primera pasada de tests/test_modulos_finales.py: 25 aprobadas y 3 fallos (una llamada de la propia prueba, caída de la marimba y altura del granular, que se iba al múltiplo del ritmo de granos). Corregidos. autoprueba 224/224 y 82 pruebas (módulos, motor de efectos, proyecto, cadena lateral, diseño sonoro). Medidas de señal, sin audición humana.

## 29-11-2026 · PKG-02 y ALFA-01
61 partes de `package_partes.ps1` aprobadas sobre bcef751; la autoprueba del EXE falló una comprobación (H2, párrafos sin
modelos) y pasó tras el arreglo. Tras los dos arreglos NO se repitieron las 61 partes: se ejecutaron `test_project.py` y
`test_tempo_tonalidad.py` (13 aprobadas; la nueva fallaba antes del arreglo) y la autoprueba completa del EXE.
Hub: pruebas propias, instalación aislada de Cantoria y AllForOne, e instalar/abrir/desinstalar el Setup. Programa
instalado abierto: Inicio muestra las dos canciones y «Chico melancólico» abre con sus 12 pistas. Datos del usuario:
111 archivos con la misma suma SHA-256 antes y después de instalar. Sin escucha humana ni equipo limpio.

## 29-11-2026 · ALFA-02 y ALFA-04
`tests/test_historial.py` con la ventana real: 37 operaciones deshechas y rehechas una a una, vuelta al principio y al final
y guardar → abrir → comparar, sin diferencias. Caída: proceso matado a mitad de la canción y recuperada en otra sesión sin
diferencias (la primera pasada falló por la propia prueba). test_project, test_actions, test_tutorial y test_scripts
aprobadas. Autoprueba 215/215. Barra de recuperación revisada en captura. No se ha matado el EXE instalado.

## 29-11-2026 · ALFA-06, ALFA-07 y ALFA-15
34 pruebas aprobadas (historial, project, actions, rendimiento, tutorial, scripts): viaje de un proyecto a otra carpeta con los
originales movidos, búsqueda de lo que falta, latencia a la muestra sobre grabaciones sintéticas (ruido, inversión, rebote) y
sin señal no inventa. Dos procesos reales: el segundo `.afo` llega a la ventana abierta y el segundo proceso termina.
Autoprueba de la ventana aprobada. Ensayo de aguante: 64 pistas, 124 efectos, CPU media 7,2 % y máxima 7,9 %, 0 cortes a 480
muestras, abrir 8,7–9,0 s, memoria estable en 2,4 GB. Falta: 1 h y 50 aperturas; latencia con hardware real; `.afo` desde el EXE.

## 30-11-2026 · Alpha 1.0 completo
**Aguante (ALFA-06):** 64 pistas, 124 efectos, 60 min sonando a 480 muestras: CPU media 7,3 %, máxima 17,5 %, memoria de 2007 a
2058 MB. **1 corte** en el minuto 12, mientras corrían otras pruebas en el mismo equipo. Después, abrir y guardar 50 veces: 50 de
50 bien, 8,8 a 10,3 s por apertura, memoria de 2413 a 2751 MB (crece al principio y se queda).
**Autoprueba de la ventana:** 224 comprobaciones, ninguna falla. **Suite por partes**, 72 archivos, 538 aprobadas, 1 omitida, 0 fallos.
**Sin comprobar aquí:** salida por pista sonando (solo hay 2 canales), perilla física (el camino del mensaje MIDI sí: se inyecta
por el mismo sitio), latencia con UMC22, Windows limpio, escucha humana, pruebas en GitHub (corren al subir).

## 30-11-2026 · Pruebas de GitHub (ALFA-20), ensayadas aquí
Copia limpia del repositorio sin motor, modelos ni dependencias de compilación: 207 aprobadas; lo que necesita el motor o las
fuentes de JUCE se omite (342). En GitHub correrán por primera vez al subir.

## 30-11-2026 · Paquete final e instalación
EXE, ZIP (348 MB), instalador (241 MB) y Hub rehechos con todo lo anterior; carpeta `licencias` dentro (44). Prueba del Hub: instala,
verifica, abre y desinstala las dos aplicaciones. Instalado en `E:\AFO`: 114 archivos de datos antes y después, modelos intactos,
trabajo sin confirmar de `E:\AFO` intacto. El EXE instalado arranca y abre un `.afo` pasado por argumento (la ruta del doble clic).
Para ello se abrió «Tu primera cancion» en la copia instalada: sale en Recientes. La segunda hora de aguante corre sola.

## 30-11-2026 · ALFA-06 cerrado
**Una hora sola:** 64 pistas, 124 efectos: 0 cortes, CPU media 6,9 % y máxima 8,7 %, memoria de 2038 a 2088 MB. Es el código de
PKG-03; lo que cambia después es solo la lista de fichas (interfaz), no el motor.
**Abrir y guardar 50 veces** con la corrección: 50 de 50 bien, 4,4 a 5,4 s por apertura, de 1958 a 2175 MB; las últimas 20, estables
(2170-2182). Antes de corregir: 12,8-17,2 s y hasta 3607 MB.
**Pruebas afectadas por partes:** 25 archivos, 137 aprobadas, 1 omitida, 0 fallos (incluye una nueva en `test_homologacion.py`);
autoprueba de la ventana sin fallos.

## 30-11-2026 · Paquete con ALFA-06 corregido
Paquete y Hub verificados, instalado en `E:\AFO` (114 archivos de datos antes y después). El programa instalado abre «Tu primera
cancion» y cierra con 0; el primer arranque tras instalar tardó 18 s. Instalador `880e8240f65476a3…`.

## 30-11-2026 · Primera ejecución en GitHub
Subido a main (b131e4e). Las pruebas de GitHub fallaron (ejecución 46407013472) y el registro pide sesión: **causa aún sin saber**.
Ensayo local con copia limpia, sin datos ni herramientas y otra carpeta temporal: 207 aprobadas, 343 omitidas, 0 fallos. De paso,
`test_ai_fit.py` elegía el instrumento por la ruta entera y fallaba si la carpeta contenía «pad»: ahora mira el nombre del archivo.
Cada fallo sale ya como aviso de la ejecución (`conftest.py`), para leerlo sin abrir el registro. ALFA-20 sigue abierto hasta verlas pasar.

## 30-11-2026 · ALFA-20 cerrado: pruebas en GitHub en verde
Causa del fallo: `test_ai_music.py` pedía 45 s y el equipo de GitHub, sin gráfica, limita a 30 s (perfil correcto). La prueba usa
ahora un equipo fijo. Ejecución 46457461170 correcta en 7 min. Lo que necesita el motor o la gráfica se omite allí.

## 30-11-2026 · PKG-04 · Instalador en Windows limpio (Windows Sandbox)
Windows 11 Enterprise 26100, 6 GB, sin Python, sin vcruntime, sin red. Setup 9e29f661… sobre el commit 27a736b, guion
`logs/sandbox/entrada/probar.ps1`: instala (49 s), accesos, tipo `.afo` y licencias; abre en 9,7 s y cierra con 0; autoprueba del
instalado con 223 resultados y 0 fallos (109 s); doble clic en un `.afo` tras ella, 3 s (antes se colgaba); instalar encima conserva
datos y modelos; desinstalar deja solo `datos` y `modelos`. Fallos hallados y corregidos: congelación por el servicio MIDI (tres
caminos), ventana mayor que la pantalla, reinicio/plugins/scripts con un python.exe inexistente y proceso auxiliar huérfano que
impedía reinstalar. Local: 64 pruebas de motor, MIDI y grabación y autoprueba sin fallos en c721449; 18 de motor y MIDI en 27a736b.
Búsqueda VST3 con el EXE: 104 plugins; Fender se colgó, quedó en la lista negra y al relanzar terminó.
Sin probar: aviso de SmartScreen (sin firma), sonido oído, descarga de modelos, GPU sin controlador, actualizar desde otra versión.
Los accesos inválidos de `cierre.log` dentro del Sandbox desaparecen con dibujo por software: los atribuimos a su gráfica virtual AMD.

## AFI-01 · 01-12-2026
Autoprueba completa con código 0 (añade: tarjeta la primera, la IA la ajusta, nota recibida del motor, tónica y quitar). Partes g9, 14
archivos: 13 en verde y `test_afinador_ia.py` con un fallo de orden de la propia prueba, corregido (3 pasan). Captura revisada:
`data/logs/selftest_afinador.png`. Sin probar: escucha humana; la decisión por estilo viene del estilo elegido, no del audio.

## INI-01 · COL-01 · 01-12-2026
`test_colaboraciones` y `test_library`: 5 pasan. Autoprueba completa con código 0; captura `data/logs/selftest_inicio.png` revisada.
Una pasada anterior falló en el parallax porque la ventana no estaba delante (entonces el fondo se queda quieto a propósito): la
prueba ahora pide el foco y comprueba un caso o el otro.

## GEN-01 · PAR-01 · 01-12-2026
`test_genero` 13, `test_paralela` 5, `test_live_mix` 3, `test_live_automation` 3, `test_afinador_ia` 3, `test_productor` 22 y
`test_homologacion` 5: pasan. Autoprueba con código 0. Audio real: CM-Z → boom bap 0,40 (dudoso), Boom bap de ejemplo → rap moderno
0,73, Tu primera canción → balada 0,56. Sin probar: escucha humana y canciones reales de los demás géneros.

## MAS-01 · 01-12-2026
Motor recompilado sin fallos. Grupo de 16 archivos en verde y `test_engine` con las claves nuevas; `test_bus_masters` y `test_live_mix`
dos pasadas seguidas (14 + 14) después del arreglo del cierre inesperado; autoprueba completa con código 0, también la exportación de
todos los masters. Captura revisada: `data/logs/selftest_masters.png`. Sin probar: escucha humana de cada master.

## ABL-01 · NUB-01 · 01-12-2026
`test_ableton` 9, `test_nube` 5, `test_accesible` 1, `test_homologacion` 5, `test_project` 8, `test_historial` 7, en verde; antes, con Ableton,
`native_ui`, `lecciones`, `tutorial` y `export_alineado` en verde. Autoprueba completa con código 0. Canción completa AFO → .als → AFO en la
ventana real: 0,02–0,08 dB por banda. Canción completa a la nube y abierta desde ella: documento igual y 0,01–0,08 dB por banda. Estado de 3 plugins
VST3 reales igual byte a byte. Captura revisada de la ventana Nube.
**Sin probar:** abrir el .als exportado en Ableton Live (no hay ninguno en este equipo) y un .als de Live real; sincronizar de verdad con un
servicio (las pruebas usan carpetas temporales, no se escribió en el OneDrive del usuario).

## ASP-01 · 01-12-2026
`test_aspecto` 9, `test_themes` 4, `test_fondo` 3, `test_homologacion` 5, `test_accesible` 1, `test_lecciones` 3, `test_tutorial` 5 y
`test_native_ui` 4, en verde. Autoprueba completa con código 0. Contraste ≥ 4,5:1 con 60 paletas por cada luz (36 colores sueltos y 24 de
imagen) y, en la ventana real con un proyecto completo, con 3 luces × 3 colores, 3 escenas y una imagen. Capturas revisadas.
**Sin probar:** la opinión de una persona sobre cómo se ve.

## WEB-01 · 01-12-2026
`test_web` 6 en verde: página guardada = generada, metadatos y datos estructurados, todo propio y existente, menos de 500 KB la primera carga. En el
navegador: contraste mínimo 6,14:1 en los 5 colores, 390 px sin desplazamiento lateral, consola sin avisos.
**Sin probar:** publicada (no se ha publicado), Rich Results Test y vista previa en redes.

## Paquetes · 01-12-2026
`AllForOne-0.4.0-Setup.exe`, ZIP y AF Hub 0.5.0 nuevos, con todo hasta WEB-01: la autoprueba del EXE empaquetado pasa y el Hub verifica
paquetes, biblioteca e instalador (código 0). Solo en la carpeta de trabajo: **no instalado** en `E:\AFO`.

## Instalación de cero en el equipo de desarrollo · 01-12-2026
Con confirmación del usuario: datos, modelos y canciones movidos (no copiados) a `E:/AFO_copia_datos` con el mismo número de archivos y
bytes; borrados el programa viejo, AF Hub 0.4/0.5, sus restos en AppData y los instaladores antiguos (4,9 GB). Instaladores nuevos
en silencio: AllForOne en `E:/AFO/EXE`, AF Hub en AppData. Autoprueba del programa instalado sin datos ni modelos: 232 de 232, código 0.
Sus restos quedaron en `E:/AFO_copia_datos/restos_autoprueba_instalacion` para que la primera apertura sea la de un equipo nuevo.
**Pendiente:** la prueba del usuario y devolver `datos` y `modelos` cuando lo pida.

## FIX-MENU · 01-12-2026
- `pytest tests/test_menus.py`: 1 passed con el arreglo; 1 failed con el Select.qml de v0.4.0-beta (se comprobó retirando el arreglo un momento).
- La misma comprobación contra E:/AFO/EXE/allforone/qml/controls: correcta tras copiar el archivo.
- Captura antes/después: logs/menu_antes.png, logs/menu_despues.png.

## FIX-HUB-DATOS · 01-12-2026
- `PYTHONPATH="app;afhub" pytest afhub/tests`: 22 passed, con la prueba nueva `test_abrir_desde_el_hub_usa_las_canciones_de_la_instalacion_existente`.

## PKG-06 · 01-12-2026
- Antes de empaquetar, por partes: 25 passed (menus, web, library, aspecto, historial) y 22 passed (afhub); con la prueba del lanzador, 23 passed en afhub.
- tools/package.ps1 (AllForOne 0.4.1): autoprueba del paquete correcta, instalador y ZIP generados.
- afhub/verify_library.py: correcta fuera del script (cantoria y allforone instalados y arrancados en la biblioteca aislada). Dentro de logs/hub.ps1 fallaba por el registro real; ya aislada.
- afhub/verify_installer.ps1: primero falló (lanzador apuntando a 0.5.0, colgado); tras el arreglo, «Instalación, apertura empaquetada y desinstalación de AF Hub correctas».
- Instalación real en el equipo (logs/instalar041.ps1): datos 117 archivos / 1311 MB antes y después; registro de Windows: AllForOne 0.4.1 en E:\AFO\EXE\; el Hub instalado resuelve datos E:\AFO\EXE\datos y modelos E:\AFO\EXE\modelos.

- Autoprueba del AllForOne 0.4.1 instalado (datos en logs/st041_datos, no los del usuario): 232 entradas, 223 ok, 9 informativas, 0 fallos; código 0.

## REV-01 · REV-02 · 02-12-2026
- tools/revisar_interfaz.py --solo nav (programa real, proyecto de ejemplo): 10/10 (zoom, rueda, Mayús, panel táctil a ambos lados, arrastre del fondo, barra, Mezclador sin Alt).
- --solo fx con el DeviceChain anterior: 6/9, falla «Efectos quietos» (zona 120×34 cambia sola) y «pista 7 aparece sin parpadear» (888×126). Con el arreglo: 9/9,
  y al reproducir 4 s el Piano automatizado mueve 48 valores con tarjetas_creadas [18, 18] (ninguna rehecha). Capturas en logs/revision_sin_arreglo y logs/revision_con_arreglo.
- --solo vistas (todas las vistas con la rueda común, solo las que se ven): 6/6 (Arreglo, página del Mezclador, tiras, inserts del master).
- tests/test_navegacion.py: 4 pruebas con eventos de rueda reales.

## REV-03 · 02-12-2026
- tests/test_plantillas.py: 7/7 con los dos proyectos completos (balada y boom bap): misma cadena de efectos y valores, mezcla y colores; sin automatización; audio → voz vacía; sin audio grabado dentro; con notas; guardar/listar/abrir; compartir copiando la carpeta; nombre vacío o con signos.
- tools/revisar_interfaz.py --solo plantillas (programa real): 16/16. Inicio › Plantillas abre la ventana; guardar, aparece en la lista, «Usar» da un proyecto nuevo sin archivo con las mismas pistas y cadenas; una canción nueva de la biblioteca queda en su carpeta.
- Arreglado el bucle de enlace de ZonePage (contentHeight); repetida la prueba: 16/16 sin ninguna línea «Binding loop».
- pytest test_plantillas + test_menus + test_project: 16 passed.

## REV-03 · reempaquetado · 02-12-2026
- tools/package_partes.ps1: 89/89 partes (motor, ctest, cada archivo de tests/, autoprueba, Nuitka). La primera pasada paró en test_grabacion_real: al abrir el dispositivo la lista de entradas tarda un momento, la prueba la veía vacía y pasaba a ASIO4ALL (8000 Hz), donde no queda archivo. La prueba ahora espera hasta 2 s; test_engine_fx 23/23.
- Instalado sobre E:\AFO\EXE con robocopy (sin datos ni modelos): datos 117 archivos / 1311 MB antes y después; temas del usuario intactos.
- Autoprueba del instalado (datos aparte en logs/st_rev03_datos): 232 entradas, 223 ok, 9 informativas, 0 fallos; código 0. El exe lleva plantillas (project-template, file.saveTemplate).

## REV-04 · recorrido de la interfaz · 02-12-2026
- Antes (logs/recorrido_1280 y _1280b, 1280×720, 31 pantallas): 34 fallos distintos (tamaño 42, cortado 114, encimado 56, contraste 28 contados por pantalla). Ventanas: 0.
- Después (logs/recorrido_1280c, 21 pantallas): solo quedaban A/B y un subtítulo (arreglados después) y el brillo del transporte (marcado adorno); logs/recorrido_1280d: Inicio, Arreglo y Mezclador sin fallos.
- tests/test_native_ui.py 4/4; tests/test_themes.py + test_aspecto.py 13/13; tools/revisar_interfaz.py --solo vistas 6/6.

- Temas (logs/recorrido_claro, _grafito): Claro 41 contraste («IA» 2,67:1), Grafito 33 (subtítulos 3,72:1). Tras arreglar: logs/recorrido_claro2 y _grafito2 sin fallos (el único caso en Claro era el aviso «Proyecto abierto» tapando una perilla durante la captura: el recorrido ahora lo quita antes de medir). test_native_ui 4/4.

## REV-04 · teclado y Mezclador a 720 px · 02-12-2026
- Recorrido con teclado antes (logs/recorrido_04g): Arreglo 249 paradas, 141 fuera de vista y 10 «sin marca» (la herramienta miraba ±4 px y el anillo de NeoButton está a 5); Mezclador 247, 131 fuera de vista.
- Con revealItem (logs/recorrido_tecla2): Arreglo 2 fuera de vista (S/M del Inspector, fallo real de alto), Mezclador 0. Tras el arreglo del medidor y Ctrl+Tab (logs/recorrido_tecla3): Arreglo 189 paradas y Mezclador 247, sin fallos; Ctrl+Tab pasa por las 7 zonas en las dos vistas.
- logs/recorrido_04g: los 9 modos del Editor y el Mezclador sin fallos (el Mezclador con el Editor plegado solo: vistas dice «sobra» vertical 0).
- La corrida Claro dada por limpia en REV-04i tenía 1 contraste bajo el aviso: el cierre del aviso en la herramienta era una orden JS inválida y nunca se probó. Corregido; logs/recorrido_claro3: Arreglo y Mezclador sin fallos.
- tests/test_native_ui.py 4/4 (dos veces); tools/revisar_interfaz.py --solo vistas 6/6.

## REV-04m · 1920×1080 · 02-12-2026
- La pantalla deja la ventana en 1920×1061 (marco de Windows). Primera corrida (logs/recorrido_1080, medida con 1080): contrastes falsos por el desfase; con el alto real: 33 pantallas, 2 cortados reales (VU, etiqueta de tipo «Gtr rít…») y los nombres de Archivos.
- Tras arreglar: logs/recorrido_1080b (paneles, Mezclador, teclado: Arreglo 181 y Mezclador 263 paradas sin fallos), logs/recorrido_1080c (paneles sin fallos, VU incluido), logs/recorrido_720m (paneles y Mezclador a 720 sin fallos). test_native_ui 4/4.
- Error mío al mover «VU»: un comentario en la misma línea se tragó el color y quedó negro sobre negro; lo vio el recorrido (1,13:1) y está corregido.

## REV-04 instalado · 02-12-2026 · Claude
- `tools/package_partes.ps1`: 89/89 partes (compilar, pruebas C++ 1/1, 86 archivos de pytest, autoprueba, Nuitka 18,3 min) sin fallos; commit 93c2e3f.
- `logs/instalar_rev04.ps1`: robocopy a E:\AFO\EXE, 837 archivos copiados, 0 errores; `datos` sin tocar (117 archivos, 1311 MB).
- `logs/ver_rev04.ps1`: `E:\AFO\EXE\AllForOne.exe --selftest` -> SELFTEST OK, 232 entradas (223 ok, 9 info). `view.zoneNext` (Ctrl+Tab) y ElideTip presentes en el instalado. Informe: logs/st_rev04.json.

## PR #1 · pruebas en GitHub · 02-12-2026 · Claude
- «pruebas / python» fallaba en main y en el PR. Nuevo: marca `motor` en tests/conftest.py (se omite sin afo_audio) en test_perillas_de_cada_efecto_en_grupos, test_ventana_completa y test_cancion_completa_sube_y_se_abre_igual; test_plantillas omite el ejemplo boom bap si falta.
- Local: test_plantillas 7 passed; sin el boom bap 4 passed, 3 skipped. perillas 1 passed con motor; con NATIVE_ERROR simulado, 3 skipped.

## REV-10 · ASIO4ALL a 8000 Hz · 02-12-2026 · Claude
- Repro (logs/rev10_asio.py): con ASIO4ALL v2 el dispositivo abre a 8000 Hz aunque se pidan 44100 o 48000; sus frecuencias son 8000/16000/32000/64000/128000 y sus canales de entrada «Wireless Controller 1/2». La grabación corre 1,4 s y el WAV queda en 784 bytes (solo cabecera): el driver no entrega audio de entrada.
- Arreglo: Bridge.recStop devuelve `why` («Sin audio de ASIO4ALL v2: revisa la entrada en Audio», ≤64 letras) y el Grabador lo muestra en vez de «La toma quedó vacía».
- tests/test_toma_vacia.py 3/3; repro con ASIO4ALL real da el aviso nuevo; test_engine_fx -k grabacion_real 1/1; qmllint de Sequencer.qml sin errores.

## REV-10 instalado · 03-12-2026 · Claude
- tools/package_partes.ps1 sin fallos (con tests/test_toma_vacia.py); Nuitka 18,7 min.
- logs/instalar_rev04.ps1: 815 archivos copiados, 0 errores; datos intactos (117 archivos, 1311 MB).
- logs/ver_rev10.ps1: SELFTEST OK, 232 entradas (223 ok, 9 info); el texto del aviso REV-10 está en el exe. Informe logs/st_rev10.json.
- Ojo: release/AllForOne-0.4.1-Setup.exe y -win64.zip se rehicieron con REV-10; los de la versión v0.4.1 publicada en GitHub son los de antes (sus SHA-256 de las notas ya no coinciden con release/).

## v0.4.1 actualizada · 03-12-2026 · Claude
- logs/actualizar_041.py: comprueba que las notas llevan las huellas locales, cambia Setup y ZIP y actualiza las notas. La API de GitHub da sha256 a6cdbfb7ac5e673b06df458929bb3371ee7289c4d4bac297c69be335ebdcd139 (Setup) y 9c823aa825324b4ddcb862441970649e998993d13c47acb741ee86b82142be7e (ZIP), iguales a los de release/.
