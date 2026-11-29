# Cantoria · Academia de voz y canto

Nombre provisional adoptado el 29-11-2026. Fusiona Training M y Vocalis y retira las demás disciplinas de la aplicación activa. AllForOne sigue siendo el DAW independiente. Versión 0.1.1: primera entrega funcional, no academia completa homologada.

Entradas en E:/AFO: `Cantoria.exe`; `TrainingM.exe` y `Vocalis.exe` son alias compatibles. `AFHub.exe` abre el panel Cantoria + AllForOne. No requieren Python del sistema. Instalador: `release/Cantoria-0.1.1-Setup.exe`.

## Uso

1. Audio → actualizar, seleccionar controlador, entrada, salida y canal → Abrir dispositivo.
2. Comprobar entrada: el nivel y la nota deben reaccionar a tu señal. Si no hay entrada, no hay medición. ASIO/WASAPI dependen del dispositivo instalado.
3. Academia → módulo, variante, tónica, tempo, vueltas y límites cómodos → Generar. Escuchar reproduce una referencia sintetizada en C++. Cantar apaga la referencia, cuenta dos segundos y sigue el reloj del ejercicio. Usar auriculares.
4. Detener guarda una toma real en WAV. Una práctica interrumpida no recibe una puntuación de completada. Las técnicas guiadas registran actividad, sin certificar una técnica vocal.
5. Laboratorio: analizar audio monofónico, reproducir la última toma, importar/exportar una melodía MIDI, reproducir una base y sincronizar letras LRC. Los archivos analizados no se convierten automáticamente en progreso cantado.
6. Perfil: resultados medidos y actividad guiada en SQLite. La selección de dificultad usa los tres últimos resultados por módulo. Los límites de rango se confirman manualmente.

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

Ver [estado y relevo](docs/HANDOFF.md) para limitaciones, evidencias y fases pendientes.
