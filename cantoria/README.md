# Cantoria · Academia de voz y canto

Nombre provisional adoptado el 29-11-2026. Fusiona Training M y Vocalis y retira las demás disciplinas de la aplicación activa. AllForOne sigue siendo el DAW independiente. Versión 0.3.0: primera entrega funcional, no academia completa homologada.

Entradas en E:/AFO: `Cantoria.exe`; `TrainingM.exe` y `Vocalis.exe` son alias compatibles. `AFHub.exe` abre el panel Cantoria + AllForOne. No requieren Python del sistema. Instalador: `release/Cantoria-0.3.0-Setup.exe`.

## Uso

1. Inicio → Empezar a cantar. Escucha la frase y pulsa Cantar ahora cuando sea tu turno.
2. Probar mi voz comprueba tres segundos de señal real; la entrada silenciosa no se presenta como voz detectada. Configuración conserva las opciones avanzadas de dispositivo.
3. Aprender agrupa los 24 módulos por objetivo. Personalizar práctica permite cambiar patrón, tono, velocidad, repeticiones, zona cómoda y exportar MIDI; también ofrece notas de referencia.
4. La práctica muestra notas a seguir, voz real y corrección sencilla. Detener guarda la toma; una práctica sin señal no recibe puntuación. Usar auriculares.
5. Mi voz permite grabar, abrir un archivo y explorar sus tramos y curva. Canciones reúne base, letras LRC y melodía MIDI. Los detalles técnicos quedan detrás de una acción explícita.
6. Progreso conserva resultados reales y actividad guiada en SQLite. La adaptación usa tres últimos resultados por módulo; los límites cómodos los confirma la persona.

7. Ejercicios ofrece 15 escalas y 9 patrones, un editor personal con notas/silencios y duraciones y guardado local. Libre usa la escala como guía para cantar una canción propia: nota y curva en vivo, sin objetivo fijo ni puntuación. Las notas fuera de la escala se describen sin penalización. El menú junto a Guardar exporta melodías MIDI de los ejercicios con secuencia.

Datos: `%LOCALAPPDATA%/Cantoria/`, sobrescribible con `CANTORIA_DATA`. No se borran `E:/AFO/data`, proyectos ni modelos. Los datos de teoría anteriores no se reinterpretan como habilidades de canto.

## Arquitectura

- C++20 + JUCE ya fijado por AFO, SDK ASIO existente. Captura, síntesis de referencia, YIN, FFT, RMS y lectura/escritura de audio nativos. Callback sin Python, sin asignaciones ni espera: cola SPSC de tamaño fijo y oscilador. Python consume fuera del callback; desbordamiento invalida la evaluación.
- Python + PySide6/Qt6 Widgets para coordinación e interfaz; SQLite local. Se reutiliza el entorno y las dependencias de AFO. No se duplica Tracktion ni se modifica su motor; no hay paquetes de audio circulando por un puente QML.
- Cambio deliberado a Widgets para aislar el nuevo producto de los QML del DAW y Training M. Tema central en `gui.py`, contraste medido y gráficos nativos. La arquitectura Qt6/Python es compatible con el workspace; no se afirma que toda la app sea C++.
- `academy.py`: currículo, generador, evaluación temporal por reloj, perfil e intercambio SMF 0/1 monofónico. No hay nube ni modelos obligatorios.
- `native/module.cpp`: extensión independiente, no enlaza con afo_engine ni modifica el audio de AllForOne.

## Construcción y pruebas

Desde PowerShell: `E:/AFO/cantoria/package.ps1`. Usa MSVC, CMake, JUCE y ASIO SDK locales, Python de `.venv`, pybind11, PyInstaller e Inno Setup. No sobrescribe un runtime de destino existente: conservar/versionar antes. El script conserva copias de los launchers anteriores en `logs/cantoria`. Dependencia añadida al entorno: PyInstaller 6.16.0.

Pruebas: `PYTHONPATH=E:/AFO/cantoria` y `.venv/Scripts/python.exe -m pytest cantoria/tests -q` desde E:/AFO. Recorrido Qt: `python cantoria/verify_ui.py logs/cantoria/ui`. Autoprueba de ejecutable: `Cantoria.exe --smoke-test`. Esa opción solo abre, captura una imagen y cierra; no mide voz ni demuestra captura de hardware.

Ver [diseño de experiencia](docs/DISENO_EXPERIENCIA.md), [estado y relevo](docs/HANDOFF.md) y [prueba de voz real](docs/VOICE_FILE_CHECK.md).
