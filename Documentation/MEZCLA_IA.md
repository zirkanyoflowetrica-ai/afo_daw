# Mezcla y master con IA: qué aporta, qué se construye y si conviene un modelo propio

Análisis del 2026-12-01. Los objetivos marcados «consenso» no son cifras oficiales de la plataforma.

## 1. Cómo trabajan los profesionales

**Compresión paralela en la voz.** La copia se comprime fuerte (8:1 o más), con ataque medio y liberación rápida, se sube hasta que se nota y se baja un poco ([iZotope](https://www.izotope.com/en/learn/3-uses-for-parallel-compression-in-audio-mastering), [Armada](https://www.armadamusic.com/university/music-production-articles/parallel-compression-explanation-use-and-tips)). Sirve para levantar lo débil sin aplastar los picos. Una voz ya densa no la necesita: añadirla siempre es el error habitual.

**Bus de mezcla.** Todo suma en una salida que une: compresor suave (ataque lento, liberación rápida o automática, paso alto en la detección) con 1–2 dB de reducción, y después ecualización y color ([MusicRadar](https://www.musicradar.com/how-to/compress-mix-bus), [EDMProd](https://www.edmprod.com/what-is-a-mix-bus/)).

**Master.** Va después y aparte, uno por destino. Cada plataforma normaliza a un nivel distinto:

| Destino | Objetivo | Techo | Fuente |
|---|---|---|---|
| Spotify | −14 LUFS | −1 dBTP (−2 si va más fuerte) | [oficial](https://support.spotify.com/artists/article/loudness-normalization/) |
| Apple Music | −16 LUFS | −1 dBTP | consenso, [iZotope](https://www.izotope.com/en/learn/mastering-for-streaming-platforms) |
| YouTube | −14 LUFS (solo baja) | −1 dBTP | consenso |
| TIDAL | −14 LUFS | −1 dBTP | consenso |
| Amazon | −14 LUFS | −2 dBTP | consenso, [MeterPlugs](https://www.meterplugs.com/blog/streaming-loudness.html) |
| Deezer | −15 LUFS | −1 dBTP | consenso |
| Club / DJ | alrededor de −8,5 LUFS, graves en mono | −0,8 dBTP | criterio propio |

## 2. Ventajas reales de mezclar con IA

1. Medir todo a la vez: nivel, bandas, dinámica y quién tapa a quién, en segundos.
2. Constancia: la misma voz sale con el mismo criterio en todas las canciones.
3. Volver atrás sin coste: cada decisión es un efecto normal, con su nombre, y se deshace.
4. Deja al artista la parte que no se mide: intención, emoción y riesgo.

Lo que no hace bien: entender la intención, saber si un defecto es estilo y decidir qué instrumento cuenta la historia. Por eso AFO propone y explica; no bloquea.

## 3. Herramientas que se implementan

| Herramienta | Por qué | Estado |
|---|---|---|
| Género por medidas de las pistas | El mismo ajuste no vale para trap y para balada | Hecho: GEN-01 |
| Compresión paralela con dosis medida | Solo la necesaria; ninguna si la voz ya es densa | Hecho: PAR-01 |
| Bus de mezcla | Une antes del master | Hecho: MAS-01 |
| Un master por plataforma, en su rack | Se compara y se exporta cada uno; ninguno suena si no se elige | Hecho: MAS-01 |
| Afinador con fuerza según el género | Hecho: es un efecto más de la cadena | AFI-01 |
| Aprendizaje local de tus correcciones | Ver §4 | Propuesto |

Flujo: crear (género → estilo e instrumentos) → mezclar (género → estilo, afinación, paralela, bus) → masterizar (un master por destino). El género se calcula una vez y lo usan los tres pasos.

## 4. ¿Un modelo propio entrenado con los usuarios?

**Viable, si predice ajustes y no audio.** Un modelo que reciba las medidas que AFO ya calcula y devuelva los valores de sus propios efectos es pequeño (menos de 1 MB), corre en CPU y se entiende: lo que decide se ve en la cadena. Es la línea de Diff-MST, que predice parámetros de una consola diferenciable ([arXiv 2407.08889](https://arxiv.org/abs/2407.08889)). Generar el audio mezclado con una red exige muchos más datos y no deja nada que editar.

**Datos que hacen falta** (estimación propia, por comprobar):

| Fase | Datos | Resultado esperable |
|---|---|---|
| 1. Preferencias por usuario, en su PC | 10–20 mezclas corregidas | Sesgos por tipo de pista y género («tus voces +1 dB») |
| 2. Modelo común | 1.000–2.000 mezclas con consentimiento | Predicción inicial mejor que las reglas |
| 3. Con referencia | miles de multipistas con su mezcla final | Acercarse a una canción dada |

Como orden de magnitud, un trabajo con datos fuera de dominio usó MUSDB18 más 1.505 multipistas privadas ([arXiv 2208.11428](https://arxiv.org/pdf/2208.11428)).

**Licencias.** MUSDB18 y MedleyDB son para uso educativo o no comercial: no sirven para un producto. Un conjunto sintético abierto de 2026, SPDMX ([arXiv 2611.09140](https://arxiv.org/pdf/2611.09140)), puede servir para preentrenar tras revisar su licencia. Los modelos de género de Essentia (CC BY-NC-ND) y MERT (NC) quedan fuera; por eso el género se calcula con medidas propias.

**Privacidad, condición para recoger nada:**

- Apagado de fábrica; se activa con una casilla clara y se puede retirar.
- Solo números (medidas, valor propuesto y valor final). Nunca audio, letras, nombres ni rutas.
- Se ve el contenido exacto antes de enviarlo y se puede borrar lo enviado.

**Recomendación.** Empezar por la fase 1, que no envía nada, y guardar desde ya el par «propuesto → final» en el PC del usuario. La fase 2 solo con servidor propio, política de privacidad y usuarios suficientes.
