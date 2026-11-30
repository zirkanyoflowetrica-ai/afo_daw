# Componentes de terceros y licencias

> Esto es un resumen técnico, no asesoría legal. Revísalo antes de publicar AllForOne.

## Consecuencia principal

AllForOne enlaza **JUCE 8** (AGPLv3 o licencia comercial) y **Tracktion Engine** (GPLv3+ o licencia
comercial). Por eso **AllForOne se publica bajo la AGPLv3** (`LICENSE`), como proyecto gratuito y
de código abierto en GitHub. Requisito práctico: cada binario que se distribuya (por ejemplo el ZIP
de una release) debe ir acompañado del código fuente correspondiente, lo que se cumple publicando
el repositorio y etiquetando cada versión.

| Componente | Versión | Licencia | Uso |
|---|---|---|---|
| JUCE | commit `19edd538` (8.0.6+19) | AGPLv3 / JUCE 8 EULA comercial | Audio, dispositivos, formatos, hosting VST3 |
| Tracktion Engine | v3.2.0 | GPLv3 o posterior / comercial | Motor DAW (Edit, pistas, transporte, render) |
| pybind11 | 3.1.0 | BSD-3-Clause | Extensión `afo_audio` |
| Qt / PySide6 (Qt Quick; sin Qt WebEngine ni Chromium en la distribución) | 6.12.0 | LGPLv3 (Qt) | Ventana e interfaz QML. Se distribuye como DLL separadas (sustituibles) |
| NumPy | 2.5.4 | BSD-3-Clause | Verificación y análisis |
| soundfile / libsndfile | 0.14.0 | BSD-3-Clause / LGPL-2.1 | Lectura de audio en Python |
| Nuitka (runtime) | 4.3.4 | Apache-2.0 | Empaquetado del ejecutable |
| acestep.cpp (motor de IA, `EXE\motores\acestep`) | commit `973517b` | MIT (`LICENSE-acestep.cpp.txt` junto al motor) | Instrumentales con ACE-Step 1.5 (GGML + Vulkan), en procesos aparte |
| llama.cpp (motor de notas, `motores/llama`) | fijado en `tools/build_llama.bat` | MIT | Composición MIDI en un proceso aparte, solo en 127.0.0.1 |
| demucs.cpp (separador, `motores/demucs`) | fijado en `tools/build_demucs.ps1` | MIT | Separación de pistas en un proceso aparte |
| pedalboard | 0.9.26 | GPLv3 | Efectos de la mezcla automática |
| praat-parselmouth | 0.4.7 | GPLv3 | Análisis de la voz |
| librosa, numba, llvmlite, scipy, scikit-learn, soxr, pyloudnorm | los de `licencias/LEEME.md` | ISC / BSD / Apache-2.0 / LGPL-2.1 (soxr) / MIT | Análisis de audio |
| FFmpeg (con Qt Multimedia) | 8 | LGPL-2.1 o posterior | Visuales y máster en Inicio; DLL sustituibles |
| Modelo MIDI-LLM (GGUF, no se distribuye) | mradermacher/MIDI-LLM_Llama-3.2-1B-GGUF | Llama 3.2 Community License («Built with Llama», lo dice el programa antes de descargarlo) | Notas con IA |
| Modelo Demucs v4 (ggml, no se distribuye) | Retrobear/demucs.cpp | MIT | Separación de pistas |
| Modelos ACE-Step 1.5 (GGUF, no se distribuyen: se descargan desde el programa) | Serveurperso/ACE-Step-1.5-GGUF | MIT (ACE-Step 1.5) / Apache-2.0 (Qwen3-Embedding) | Compositor, sintetizador y VAE |
| Space Grotesk | fontsource 5.2.10 | SIL OFL 1.1 (`app/allforone/qml/assets/fonts/OFL-SpaceGrotesk.txt`) | Tipografía de la interfaz |
| VST3 SDK (incluido en JUCE) | — | GPLv3 / MIT según versión del SDK en JUCE | Hosting VST3 |
| Steinberg ASIO SDK | 2.3.4 (2025-10-15) | Doble licencia: propietaria de Steinberg **o GPLv3** (`LICENSE.txt` del SDK); aquí se usa bajo **GPLv3**, compatible con la AGPLv3 de AllForOne | Drivers ASIO (ASIO4ALL, los de cada interfaz…). Se descarga al compilar (`cmake/deps.cmake`, SHA-256 fijado); no se guarda en el repositorio |

Los textos completos van en `licencias/` dentro de cada paquete (`tools/licencias.py`; sin ellos no se
empaqueta) y se abren en Ayuda › Licencias y código fuente. El paquete no lleva los módulos de Qt que son
solo GPL (Charts, DataVisualization, VirtualKeyboard…) ni Chromium: la interfaz no los usa. Los pesos
opcionales de DrumSep tienen términos no aclarados: ni se distribuyen ni se descargan. ASIO está activado con el SDK de Steinberg bajo GPLv3 (ver la
tabla); también se usan WASAPI y DirectSound. «ASIO» es una marca de Steinberg Media Technologies
GmbH. AllForOne no incluye ni redistribuye ningún driver ASIO (ASIO4ALL se instala aparte).

No se redistribuyen plugins VST comerciales de terceros.
