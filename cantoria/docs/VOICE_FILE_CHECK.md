# VOZ-02 · Archivo real y configuración · 29-11-2026

Petición: configurar la academia, localizar voces en `C:/Users/Zirkanyo/Music/PPPP/CM-Z - VOZ P.wav` y verificar recepción. Fuente leída sin modificar, 217.087895833 s, estéreo 48 kHz, IEEE float64, 166724238 bytes.

## Problemas encontrados y corregidos

1. El lector WAV de JUCE del workspace rechazaba IEEE float64. Se añadió decodificación nativa RIFF/WAVE float64 (también GUID extensible IEEE), acotada a 10 minutos, con comprobación de truncamiento, canales, frecuencia y muestras finitas. Conserva el archivo original. Selecciona el canal de mayor energía; no suma canales en contrafase. Los demás formatos siguen usando JUCE.
2. La aplicación inicializaba JUCE sin entradas y reutilizaba los canales de entrada predeterminados al abrir el dispositivo. Por eso podía abrir un driver ASIO con cero entradas aunque ofreciera canales. Ahora solicita explícitamente los canales hasta el elegido y comprueba que el canal quedó activo. Las pruebas previas con cero entradas no demostraban que un driver ASIO careciera de ellas.
3. El gráfico mostraba los primeros 12 segundos silenciosos. Ahora localiza regiones de actividad, permite elegirlas y desplazar la curva en el laboratorio, reproduce desde el tramo seleccionado y conserva el último archivo y los nombres de entrada/salida/canal en SQLite. `--analyze-file ruta` carga un archivo y `--open-audio` abre la configuración guardada.

## Resultado del archivo real

Análisis nativo directo del original: 5426 ventanas de 80 ms, salto 40 ms; 1241 ventanas con altura YIN fiable, aproximadamente 49.64 s de tiempo con altura. No equivale a duración total de palabras: consonantes, aire y señal aperiódica no suelen tener altura estable.

Regiones de nivel RMS ≥ 0.003 (≈−50.46 dBFS), agrupando pausas menores de 0.6 s y descartando regiones menores de 0.25 s:

| Inicio | Fin | Ventanas con altura | Frecuencia mediana |
|---|---|---|---|
| 00:20.68 | 01:24.36 | 739 | 132.85 Hz |
| 02:06.36 | 02:49.72 | 440 | 141.23 Hz |
| 02:51.36 | 03:01.76 | 62 | 139.74 Hz |

Estos tramos son actividad acústica estimada en una pista vocal suministrada por el usuario. No hay transcripción, separación de cantantes, evaluación de inteligibilidad, clasificación de voz ni diagnóstico de tesitura cómoda. No se guardaron puntos de micrófono por analizar el archivo.

## Entrada física

Pruebas aisladas y acotadas, sin modificar la configuración global de Windows:

- WASAPI: sigue sin enumerar entradas físicas; salida SMART TV.
- DirectSound: error de captura `No driver`.
- ASIO4ALL: abre 1 canal a 48 kHz / 512 muestras; 94720 muestras en la prueba, pico/RMS exactamente 0.
- FL Studio ASIO: abre 1 canal a 48 kHz / 512 muestras; 95232 muestras en la prueba, pico/RMS exactamente 0. Latencia de entrada declarada por el driver: 2317 muestras; no es calibración física de ida/vuelta.
- Steinberg built-in: no activa el canal solicitado; ahora se informa como error, no como entrada válida.

Configuración guardada por petición del usuario: ASIO → FL Studio ASIO, entrada y salida de ese driver, canal 1. No se altera compensación temporal ni límites cómodos del perfil. La aplicación puede recibir muestras del driver, pero no se observó voz en esas muestras durante las pruebas. No hubo una prueba coordinada con el usuario hablando: el silencio no demuestra que el micrófono esté averiado o desconectado.

## Verificación y entrega

Versión 0.1.1. 29 pruebas propias correctas, incluidas nuevas pruebas de WAV float64 estéreo con primer canal silencioso, nombres Unicode, fragmento JUNK impar, archivo truncado y agrupación de regiones. Recorrido Qt real con el archivo: 5426 ventanas, 3 regiones, historial de puntuaciones sin cambios; reproducción Qt `PlayingState` sin error (no prueba de escucha acústica). Copia SQLite previa a configuración en `logs/cantoria/voice-check/perfil-before.sqlite3`.

Evidencias: `logs/cantoria/voice-check/` contiene compilación, pruebas, dispositivos, pruebas anteriores y posteriores al arreglo, `real-ui.json`, instalación y empaquetado. El informe, CSV y gráficas del usuario están en `outputs/CM-Z-analisis/` del chat. El audio original no se incluye en instalador, Git ni entregables. Datos de perfil y último archivo no se incrustan en la distribución.
