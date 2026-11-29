# IA local: canciones (audio) y composiciones MIDI dentro de AllForOne

El módulo **Pistas con IA** tiene dos modos, que se eligen arriba del módulo y no se mezclan:

- **Canción (audio)**: ACE-Step genera una canción entera, instrumental o **con voz cantando tu letra**,
  como un WAV (las secciones de abajo).
- **Solo MIDI**: MIDI-LLM compone **solo las notas**. Cada instrumento entra como su propia pista de
  Instrumento o Batería, editable, que suena con el sintetizador del motor o con el VST3 que elijas
  (sección «Composición MIDI» al final). También importa archivos `.mid`.

## Canción en audio (ACE-Step)

El modo **Canción (audio)** (Cerebro AI-1) compone y sintetiza canciones de verdad en tu equipo,
sin internet (salvo para bajar los modelos una vez) y sin programas aparte. El resultado es un WAV
estéreo de 48 kHz que entra como **pista de audio** en Pistas: se mezcla, se le ponen efectos y se
masteriza como cualquier otra.

## Cómo funciona

| Pieza | Dónde | Qué hace |
|---|---|---|
| Motor | `EXE\motores\acestep\` (`ace-lm.exe`, `ace-synth.exe`, DLL de GGML con Vulkan) | [acestep.cpp](https://github.com/ServeurpersoCom/acestep.cpp) (MIT), commit `973517b`, compilado con `tools\build_acestep.bat` |
| Modelos | `EXE\modelos\acestep\` | GGUF de [Serveurperso/ACE-Step-1.5-GGUF](https://huggingface.co/Serveurperso/ACE-Step-1.5-GGUF), descargados desde el módulo |
| Servicio | `app/allforone/ai_music.py` | Rutas, paquetes de modelos, descarga reanudable, petición y avance |
| Puente | `bridge.py`: `aiStatus`, `aiDownload`, `aiCancelDownload`, `aiGenerate`, `aiCancel`; señal `aiEvent` | Solo viajan textos de estado; el audio nunca pasa por el puente |
| Interfaz | `qml/modules/IaBody.qml`, `qml/state/Sequencer.qml` (sección «Pistas con IA») | Descripción, estilo, tonalidad, duración, tempo, voz, avance e historial |

Generar son dos procesos del motor, uno tras otro (si uno falla o se cancela, AllForOne sigue):

1. `ace-lm` (el compositor, un LM de 4B o 1,7B) escribe la estructura, la letra si la hay y los
   códigos de audio a 5 por segundo.
2. `ace-synth` (DiT turbo de 8 pasos + VAE) convierte esos códigos en audio.

El avance sale del registro de cada proceso (`progress_of`: pasos del compositor, pasos del DiT,
VAE) y llega a la barra del módulo y a la barra de estado («● IA generando 42 %»). En una RX 7800 XT
(16 GB, Vulkan) 30 s de música tardan unos 12 s con los modelos ya en caché del disco.

Cada generación se guarda en `datos\media\ia\` como `<fecha>_<estilo>_<descripción>.wav` y un `.json`
con lo que pediste y lo que decidió el compositor (tempo, tonalidad, duración, semilla). El módulo
lista las últimas y «+ Pista» las vuelve a añadir al proyecto. Si algo falla, el registro de cada
paso queda en `datos\media\ia\.trabajo_<nombre>\` (`lm.log`, `synth.log`).

## Modelos

| Paquete | Archivos | Tamaño | Para |
|---|---|---|---|
| Calidad | Qwen3-Embedding-0.6B-Q8_0, acestep-5Hz-lm-4B-Q8_0, acestep-v15-turbo-Q8_0, vae-BF16 | 7,6 GB | perfil Alto |
| Ligero | igual, con acestep-5Hz-lm-1.7B-Q8_0 | 5,3 GB | perfiles Medio, Bajo y Solo procesador |

### Perfil del equipo (`hardware.py`, 23-11-2026)

El programa detecta la tarjeta (nombre y memoria, registro de Windows), la RAM y los hilos del
procesador, y elige un perfil que decide el compositor y cuánto se carga la gráfica:

| Perfil | Cuándo | Compositor | `--vae-chunk` | Descanso tras cada trabajo | Duración máx. |
|---|---|---|---|---|---|
| Alto | gráfica ≥ 16 GB y RAM ≥ 32 GB | 4B (Calidad) | 1024 | 25 % de lo que tardó | 4 min |
| Medio | gráfica ≥ 10 GB y RAM ≥ 16 GB | 1,7B (Ligero) | 512 | 50 % | 2 min 30 s |
| Bajo | gráfica de 6 a 10 GB y RAM ≥ 12 GB | 1,7B | 256 | 100 % | 1 min |
| Solo procesador | lo demás | 1,7B (`--device CPU`) | 256 | — | 30 s |

* Un solo trabajo de IA en la gráfica a la vez (`GUARD`, compartido por Pistas con IA y el Laboratorio).
  Tras cada paso de `ace-lm` o `ace-synth`, la gráfica descansa la fracción del perfil (en una tanda de
  variantes también); la barra de estado dice «La gráfica descansa N s».
* Antes de cada paso se lee la memoria de vídeo ya ocupada (contador de Windows «GPU Adapter Memory»):
  si no caben el modelo y su margen (4B ≈ 6 GB, 1,7B ≈ 3,5 GB, sintetizador ≈ 4,5 GB), no se lanza y
  se pide cerrar lo que la esté usando.
* Si el compositor del perfil no está instalado se usa el otro (el 4B solo si la tarjeta tiene memoria
  para él) y la vista de IA ofrece descargar el recomendado.
* Demucs usa como mucho los hilos del procesador menos dos (y nunca más de 8).
* El perfil se puede fijar a mano en la vista de IA («Perfil del equipo»); se guarda en `equipo.json`.
* Medido en el equipo de desarrollo (RX 7800 XT de 16 GB, Ryzen 5 5600X, 16 GB de RAM): perfil Medio.
  No hay lectura de temperatura (AMD no la da sin su SDK): la protección es el descanso y la memoria.
* Pruebas: `tests/test_hardware.py` (perfiles por memoria, compositor según lo instalado, opciones
  del motor, descanso medido, memoria de vídeo ocupada).

El módulo recomienda el compositor del perfil. La descarga escribe en
`<archivo>.parte` y, si se corta o la pausas, «Reanudar» pide solo lo que falta (cabecera `Range`);
al terminar se comprueba el tamaño exacto. `package.ps1` conserva `EXE\modelos` al actualizar.

## Qué se le pide al modelo

`build_request` traduce el módulo a la petición de ACE-Step:

- **Descripción + estilo** → `caption` (el estilo añade etiquetas en inglés, como se entrenó el modelo).
- **Tonalidad** → `keyscale` («La elige la IA» la deja libre).
- **Tempo** → `bpm` del proyecto o libre.
- **Duración** → 30 s a 3 min (`duration`, límite 10–240 s).
- **Creatividad** → `lm_temperature` de 0,60 a 1,10.
- **Instrumental** → `lyrics: "[Instrumental]"`; **Con voz** canta tu letra o, vacía, la que escriba el compositor.

## Pruebas

`tests/test_ai_music.py`: la petición, el avance leído del registro, nombres sin acentos, estado de
los paquetes, la descarga reanudable contra un servidor local que corta la conexión a mitad, y una
**generación real** de 10 s en la GPU (se salta si el motor o los modelos no están instalados) que
comprueba WAV estéreo de 48 kHz, duración, que no es silencio, avance siempre hacia delante y que el
compositor respetó tempo y tonalidad. `--selftest` comprueba que el estado se lee y que «+ IA» lleva
al generador sin crear pistas vacías.

## Composición MIDI (MIDI-LLM)

| Pieza | Dónde | Qué hace |
|---|---|---|
| Motor | `motores\llama\llama-server.exe` + DLL de GGML (Vulkan) | llama.cpp v1.0.0 (MIT), compilado con `tools\build_llama.bat`; proceso aparte que solo escucha en 127.0.0.1 |
| Modelo | `modelos\midi\MIDI-LLM_Llama-3.2-1B.Q8_0.gguf` (1,84 GB) | Llama 3.2 1B con 55 030 fichas de notas (vocabulario de Anticipatory Music Transformer); se descarga desde el módulo, reanudable |
| `app/allforone/midi_ai.py` | | arranca el servidor con la primera composición (y lo cierra al salir), pide las fichas en tandas para avisar del avance y poder cancelar, las decodifica y guarda el `.mid` |

- **Qué se le pide**: la frase de MIDI-LLM («You are a world-class composer…» + tu descripción) y la
  ficha de inicio de música; muestreo con temperatura 0,7–1,2 según «Creatividad» y top-p 0,98. Entiende
  mejor descripciones en inglés.
- **Qué devuelve**: tríos (tiempo en centésimas de segundo, duración, instrumento·128 + nota). Se
  descartan las fichas sueltas, se quitan notas repetidas y, si sale algo roto (más de 64 notas a la
  vez, como en el MIDI-LLM original), se vuelve a intentar con otra semilla.
- **En el DAW**: una pista por instrumento General MIDI. Las familias van al sonido más cercano del
  sintetizador (pianos → Piano de cola, bajos → Bajo sintético, cuerdas y metales → Cuerdas, coros →
  Voz coral…) y la percusión del canal 10 a los 8 carriles de la Batería (bombo, caja, hi-hats…).
  Los segundos se conservan al tempo del proyecto. Las notas llevan **duración y velocidad propias**:
  el motor tiene `set_synth_midi` y el sintetizador sostiene la nota hasta el note-off (con el release
  de cada sonido); las pistas de la rejilla de 16 pasos siguen sonando como siempre.
- **Edición**: una pista con MIDI no se edita en la rejilla de 16 pasos (lo avisa); se le puede poner
  cualquier VST3 como instrumento, mezclar y automatizar como las demás. El proyecto guarda las notas.
- Las composiciones quedan en `datos\media\ia\*.mid` (con un `.mid.json` al lado) y «+ Pistas» las
  vuelve a añadir.

Pruebas: `tests/test_midi_ai.py` (vocabulario, decodificación, reparto en pistas, `.mid` de ida y
vuelta, render del motor con notas largas, release y velocidad, y el puente) y `--selftest`
(importar un `.mid` crea una pista por instrumento).

## Pendiente

- Hacer una versión de un audio (`cover`) desde Pistas.
- Un editor de piano roll libre (notas de cualquier duración) para las pistas MIDI: hoy se ven en
  Pistas y suenan, pero se cambian con un VST3 o regenerando.
- MIDI-LLM no sabe de tempo ni de compases: sus notas no caen en la rejilla del proyecto.

## Rehacer con IA (ACE-Step «repaint», 24-11-2026)
Pistas › clip elegido › «Rehacer con IA»: `ace-synth` (tarea `repaint`, sintetizador turbo, campos
`repainting_start` / `repainting_end` en segundos del archivo, `--src-audio` el archivo de la pista)
vuelve a tocar ese trozo con el estilo de la canción y deja el resto igual. El trozo es el clip: se
acota con «Dividir» (S). La pista pasa al archivo rehecho con sus mismos clips; Ctrl+Z vuelve al
original. Máximo seguido: el del perfil del equipo. `tests/test_repaint.py` lo mide con un rock completo.

## Partes para el proyecto (ACE-Step «lego», 23-11-2026)
Módulo IA › «Parte para el proyecto»: renderiza lo que suena y `ace-synth` (tarea `lego`, campo
`track`: guitar, keyboard, bass, strings, synth, brass, woodwinds, percussion, drums, backing_vocals;
`guidance_scale` 7) escribe un instrumento nuevo encima, al tempo del proyecto y en la tonalidad
confirmada. Necesita el **modelo base** `acestep-v15-base-Q8_0.gguf` (2,55 GB, paquete «Partes»);
el turbo no hace `lego` ni `extract`. `tests/test_partes_ia.py` lo mide con un rock completo.
`extract` (separar stems) se midió y no separa bien: no se ofrece.

### Capas (H2, 29-11-2026): instrumentos en audio dentro de la canción
Pista nueva › **Capas** (menú Pista › «Capas con IA…»). Se elige instrumento, **tramo** (toda la canción, el bucle
o una sección de la regla) y **movimiento**; varias capas se ponen en cola y «Plan» propone una por sección.

1. *Contexto* (`bridge.aiPart`): el proyecto se renderiza sin la pista que se regenera. La IA oye unos compases
   antes y lo que sigue (hasta 24 s); con 10 s sueltos se iba de tono (medido en trap y balada).
2. *Encaje* (`ai_fit.py`): retraso de los ataques, notas dentro del tono (solo máximos del croma, para que el
   vibrato no cuente como otra nota), nivel y copia del original. Hasta 3 semillas; queda la mejor.
3. *Sitio*: el clip entra en su compás, corregido (solo con parecido claro), con fundidos, color de su familia y fader.
4. *Movimiento*: automatización normal de un Gain o un EQ del motor, editable en sus carriles.
5. *Marcas* en el Inspector: tiempo, tono y nivel (verde, naranja, rojo); ↻ hace otra toma.

`tests/test_ai_fit.py` (8 géneros, sin gráfica) y `tests/test_capas_ia.py` (trap, balada y house: dos capas reales
cada una, mezcla y master). El encaje se mide; si gusta, hay que escucharlo.

### El productor (PRO-01, 29-11-2026): de una frase a una instrumental por pistas
Pista nueva › **Canción**: se escribe el pedido («Boom bap con piano y contrabajo a 86 bpm en La menor; flauta en el
coro que crece, guitarra cortada en la intro») y debajo se ve lo entendido, editable: estilo, tempo, tono, duración,
instrumentos de la base y una melodía por cada instrumento con **sección**, **movimiento** y **sample** (entero, cortes,
filtrado, octava abajo). Sin melodías pedidas, propone las del estilo. Tres interruptores: Pistas, Arreglo, Melodías.
«Pedir» en **Capas** entiende las mismas frases sobre un proyecto que ya tiene música.

1. *Base*: ACE-Step genera la instrumental (`ai_music.py`).
2. *Medida* (`ai_producer.prepare`): tempo, primer pulso (se alinea a la rejilla), secciones por repetición y energía, tono.
   El modelo no siempre obedece el tono: el pedido manda si encaja casi igual; si no, el medido más cercano.
3. *Pistas*: Demucs, en la carpeta de la original (silenciada). Una pista separada que no suena no se queda.
4. *Arreglo*: bombo, caja o bajo callan en intro, puente y final, salvo que la sección quede vacía.
5. *Melodías*: una capa por instrumento y sección con el encaje medido de H2. Si la sección no existe, la más parecida.

`tests/test_productor.py` (texto, 8 géneros, cortes, puente) y `tools/producir.py instrumental "…" --out CARPETA` (la
ventana real: genera, mezcla, masteriza, guarda y exporta). Ejemplo: `ejemplos/Boom bap del productor (DEMO IA)`.
No va en git (33 MB): se rehace con `--ejemplo`.
`tools/producir.py mezclar CARPETA` hace lo mismo con stems grabados; `tools/visuales.py` pinta el vídeo reactivo.

### Voz cantada (H1, 29-11-2026)
La misma tarea `lego` con la pista `vocals` canta la letra que escriba el usuario (`vocal_language`, español
de fábrica) encima de lo que suena. Sin letra no se lanza. Lo que canta no se transcribe en ninguna prueba:
que la letra se entienda hay que escucharlo; el resultado cambia con cada semilla.

## Dividir en pistas (Demucs, 23-11-2026)
Botón «Dividir» de cada pista de audio: `motores/demucs/afo-demucs.exe` (demucs.cpp, Demucs v4 de 6
fuentes, CPU con OpenMP; un hilo por cada 5 s de audio, de 1 a 8: con más hilos que trozos se cae) y el modelo `modelos/demucs/ggml-model-htdemucs-6s-f16.bin`
(55 MB, se descarga desde la app). Salen Batería (dividida en Bombo, Caja / Clap y Platos por bandas
complementarias), Bajo, Voz, Guitarra, Piano y Otros; las que salen en silencio no se cargan y la
original queda silenciada. 16 s de canción tardan 58 s (3 hilos). Compilar: `tools/build_demucs.ps1`.
`tests/test_stems.py` lo mide con trap y rock completos.

## Instrumental Lab (23-11-2026)
`lab.py` (diseño en `docs/INSTRUMENTAL_LAB.md`): sesiones en `datos/media/lab/<fecha>_<nombre>/lab.json`
con el contexto (tempo, compás, tonalidad, compases, estilo), una fila por familia y sus variantes.
- Guía: ACE-Step `text2music` (unos 75–95 s para 11 s) o el audio del proyecto; Demucs da la V1 de
  Batería, Bajo, Piano y Guitarra.
- Variantes: ACE-Step `lego` (modelo base) sobre las variantes elegidas de las demás familias, con el
  tempo también en la descripción. Unos 7–12 s por variante de 7–13 s.
- «A tempo»: cada variante guarda cuánto caen sus ataques en la rejilla de corcheas (1 = azar; la
  batería real da 3–10). Batería y Percusión se reintentan hasta 2 veces si quedan por debajo de 2.
- Bloquear, regenerar (lo no bloqueado pasa al historial), «parecida» (`cover`), favoritas y papelera.
- `tests/test_lab.py`: hip-hop, trap, lo-fi, house y cinematográfica completos; guía compuesta y
  «parecida» (similitud del espectro 0,89).
