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
