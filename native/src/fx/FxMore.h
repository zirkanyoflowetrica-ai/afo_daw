// AllForOne — segunda tanda de la biblioteca nativa (los módulos de la especificación que faltaban).
// Se incluye dentro de FxPlugins.h, después de los efectos base: usa FxBase, las piezas de FxDsp.h,
// DelayFx::echoSeconds y PitchTracker.
#pragma once

namespace afo::fx
{

inline const FxDesc& phasealignDesc()
{
    static const FxDesc d { "phasealign", "AF-03", "AFO Phase Align", "Utilidades y señal",
        "Alinea una toma con otra: retardo exacto en muestras, diferencia entre canales, polaridad y giro de fase.",
        { { "delay", "Retardo", 0, 20, 0, "ms", 4, nullptr, "Retrasa los dos canales" },
          { "lr", "L / R", -10, 10, 0, "ms", 0, nullptr, "Negativo retrasa el izquierdo, positivo el derecho" },
          { "polarity", "Polaridad", 0, 3, 0, "", 0, "Normal|Invertir L|Invertir R|Invertir las dos", "Invierte 180° un canal o los dos" },
          { "rotate", "Giro de fase", 0, 1, 0, "", 0, "Apagado|Encendido", "Pasa todo: gira la fase sin tocar el nivel" },
          { "freq", "Giro Hz", 30, 5000, 300, "Hz", 300, nullptr, "Frecuencia en la que el giro vale 90°" } },
        "correlación L/R" };
    return d;
}

inline const FxDesc& stereotoolDesc()
{
    static const FxDesc d { "stereotool", "AF-04", "AFO Stereo Tool", "Utilidades y señal",
        "Anchura centro/lados, graves en mono, giro de la imagen e intercambio de canales.",
        { { "width", "Anchura", 0, 200, 100, "%", 0, nullptr, "0 = mono, 100 = igual, 200 = el doble de lados" },
          { "mono", "Mono bajo", 20, 500, 20, "Hz", 120, nullptr, "Por debajo, los lados desaparecen (20 Hz = apagado)" },
          { "rotate", "Giro", -45, 45, 0, "°", 0, nullptr, "Gira toda la imagen a la izquierda o a la derecha" },
          { "swap", "Canales", 0, 1, 0, "", 0, "Normal|Intercambiados", "Cambia L por R" },
          { "mid", "Centro", -24, 12, 0, "dB", 0, nullptr, "Nivel del centro" },
          { "side", "Lados", -24, 12, 0, "dB", 0, nullptr, "Nivel de los lados" } },
        "correlación L/R" };
    return d;
}

inline const FxDesc& tunerDesc()
{
    static const FxDesc d { "tuner", "AF-06", "AFO Tuner", "Utilidades y señal",
        "Afinador de medida: nota, desviación en cents y frecuencia (detección YIN). No cambia el sonido.",
        { { "ref", "La de referencia", 430, 450, 440, "Hz", 0, nullptr, "Frecuencia del La4" },
          { "mute", "Salida", 0, 1, 0, "", 0, "Se oye|En silencio", "Silencia mientras afinas" } },
        "nota MIDI|cents|Hz" };
    return d;
}

inline const FxDesc& lineareqDesc()
{
    static const FxDesc d { "lineareq", "AF-09", "AFO Linear EQ", "Ecualización y resonancias",
        "Ecualizador de fase lineal para master: cambia el tono sin mover la fase (latencia compensada).",
        { { "hpf", "Paso alto", 20, 400, 20, "Hz", 60, nullptr, "Corta por debajo (20 Hz = apagado)" },
          { "lowFreq", "Grave Hz", 40, 500, 120, "Hz", 120, nullptr, "Estante de graves" },
          { "lowGain", "Grave", -12, 12, 0, "dB", 0, nullptr, "Suma o resta graves" },
          { "midFreq", "Medio Hz", 150, 8000, 1000, "Hz", 1000, nullptr, "Centro de la campana" },
          { "midGain", "Medio", -12, 12, 0, "dB", 0, nullptr, "Ganancia de la campana" },
          { "midQ", "Medio Q", 0.3f, 6, 1, "", 1, nullptr, "Anchura de la campana" },
          { "highFreq", "Agudo Hz", 2000, 16000, 8000, "Hz", 6000, nullptr, "Estante de agudos" },
          { "highGain", "Agudo", -12, 12, 0, "dB", 0, nullptr, "Suma o resta agudos" },
          { "output", "Salida", -24, 24, 0, "dB", 0, nullptr, "Nivel final" } },
        "" };
    return d;
}

inline const FxDesc& graphiceqDesc()
{
    static const FxDesc d { "graphiceq", "AF-10", "AFO Graphic EQ", "Ecualización y resonancias",
        "Ecualizador gráfico de 10 bandas por octavas, de 31 Hz a 16 kHz.",
        { { "b0", "31 Hz", -12, 12, 0, "dB", 0, nullptr, "Ganancia en 31 Hz" },
          { "b1", "62 Hz", -12, 12, 0, "dB", 0, nullptr, "Ganancia en 62 Hz" },
          { "b2", "125 Hz", -12, 12, 0, "dB", 0, nullptr, "Ganancia en 125 Hz" },
          { "b3", "250 Hz", -12, 12, 0, "dB", 0, nullptr, "Ganancia en 250 Hz" },
          { "b4", "500 Hz", -12, 12, 0, "dB", 0, nullptr, "Ganancia en 500 Hz" },
          { "b5", "1 kHz", -12, 12, 0, "dB", 0, nullptr, "Ganancia en 1 kHz" },
          { "b6", "2 kHz", -12, 12, 0, "dB", 0, nullptr, "Ganancia en 2 kHz" },
          { "b7", "4 kHz", -12, 12, 0, "dB", 0, nullptr, "Ganancia en 4 kHz" },
          { "b8", "8 kHz", -12, 12, 0, "dB", 0, nullptr, "Ganancia en 8 kHz" },
          { "b9", "16 kHz", -12, 12, 0, "dB", 0, nullptr, "Ganancia en 16 kHz" },
          { "output", "Salida", -24, 24, 0, "dB", 0, nullptr, "Nivel final" } },
        "" };
    return d;
}

inline const FxDesc& tilteqDesc()
{
    static const FxDesc d { "tilteq", "AF-11", "AFO Tilt EQ", "Ecualización y resonancias",
        "Inclina todo el espectro: más oscuro o más brillante alrededor de un punto.",
        { { "tilt", "Inclinación", -9, 9, 0, "dB", 0, nullptr, "Negativo oscurece, positivo aclara" },
          { "pivot", "Centro", 100, 5000, 700, "Hz", 700, nullptr, "Frecuencia que no cambia" },
          { "output", "Salida", -24, 24, 0, "dB", 0, nullptr, "Nivel final" } },
        "" };
    return d;
}

inline const FxDesc& resonanceDesc()
{
    static const FxDesc d { "resonance", "AF-12", "AFO Resonance Control", "Ecualización y resonancias",
        "Busca resonancias que sobresalen de su entorno y las baja solo cuando aparecen.",
        { { "depth", "Profundidad", 0, 100, 50, "%", 0, nullptr, "Qué parte del exceso quita" },
          { "sens", "Umbral", 1, 18, 5, "dB", 0, nullptr, "Cuánto debe sobresalir para actuar" },
          { "max", "Máximo", 3, 30, 12, "dB", 0, nullptr, "Reducción máxima" },
          { "low", "Desde", 60, 4000, 200, "Hz", 400, nullptr, "No toca nada por debajo" },
          { "high", "Hasta", 1000, 20000, 12000, "Hz", 6000, nullptr, "No toca nada por encima" },
          { "release", "Liberación", 5, 2000, 80, "ms", 120, nullptr, "Cuánto tarda en soltar" },
          { "listen", "Escuchar", 0, 1, 0, "", 0, "Señal|Lo que quita", "Oye solo lo que está quitando" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "reducción dB" };
    return d;
}

inline const FxDesc& analogcompDesc()
{
    static const FxDesc d { "analogcomp", "AF-14", "AFO Analog Compressor", "Dinámica y transitorios",
        "Compresor con carácter: óptico, FET o de válvula, con liberación que depende del material.",
        { { "type", "Tipo", 0, 2, 0, "", 0, "Óptico|FET|Válvula", "Óptico = suave; FET = rápido; Válvula = proporción que crece con el nivel" },
          { "amount", "Compresión", 0, 100, 40, "%", 0, nullptr, "Baja el umbral" },
          { "makeup", "Compensación", 0, 24, 0, "dB", 0, nullptr, "Recupera el nivel" },
          { "color", "Color", 0, 100, 0, "%", 0, nullptr, "Segundo armónico de la etapa de salida" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "reducción dB" };
    return d;
}

inline const FxDesc& multibandDesc()
{
    static const FxDesc d { "multiband", "AF-16", "AFO Multiband Dynamics", "Dinámica y transitorios",
        "Tres bandas (cruces Linkwitz-Riley de 24 dB/oct), cada una con su compresor y su nivel.",
        { { "f1", "Cruce 1", 60, 800, 200, "Hz", 200, nullptr, "Entre graves y medios" },
          { "f2", "Cruce 2", 1000, 12000, 3000, "Hz", 3000, nullptr, "Entre medios y agudos" },
          { "thrL", "Grave umbral", -60, 0, -20, "dB", 0, nullptr, "Umbral de la banda" },
          { "ratioL", "Grave ratio", 1, 10, 2, ":1", 3, nullptr, "Proporción de la banda" },
          { "gainL", "Grave nivel", -12, 12, 0, "dB", 0, nullptr, "Nivel de la banda" },
          { "thrM", "Medio umbral", -60, 0, -20, "dB", 0, nullptr, "Umbral de la banda" },
          { "ratioM", "Medio ratio", 1, 10, 2, ":1", 3, nullptr, "Proporción de la banda" },
          { "gainM", "Medio nivel", -12, 12, 0, "dB", 0, nullptr, "Nivel de la banda" },
          { "thrH", "Agudo umbral", -60, 0, -20, "dB", 0, nullptr, "Umbral de la banda" },
          { "ratioH", "Agudo ratio", 1, 10, 2, ":1", 3, nullptr, "Proporción de la banda" },
          { "gainH", "Agudo nivel", -12, 12, 0, "dB", 0, nullptr, "Nivel de la banda" },
          { "attack", "Ataque", 0.1f, 200, 15, "ms", 10, nullptr, "Cuánto tarda en actuar" },
          { "release", "Liberación", 5, 2000, 150, "ms", 120, nullptr, "Cuánto tarda en soltar" } },
        "grave dB|medio dB|agudo dB" };
    return d;
}

inline const FxDesc& upwardDesc()
{
    static const FxDesc d { "upward", "AF-17", "AFO Upward Compressor", "Dinámica y transitorios",
        "Sube lo que queda por debajo del umbral sin tocar los picos.",
        { { "threshold", "Umbral", -60, 0, -25, "dB", 0, nullptr, "Nivel a partir del que actúa" },
          { "ratio", "Ratio", 1, 8, 2, ":1", 2.5f, nullptr, "Cuánto acerca lo bajo al umbral" },
          { "range", "Máximo", 0, 24, 10, "dB", 0, nullptr, "Ganancia máxima" },
          { "floor", "Suelo", -90, -30, -60, "dB", 0, nullptr, "Por debajo no sube (no levanta el ruido)" },
          { "attack", "Ataque", 0.1f, 200, 10, "ms", 10, nullptr, "Cuánto tarda en actuar" },
          { "release", "Liberación", 5, 2000, 200, "ms", 120, nullptr, "Cuánto tarda en soltar" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "ganancia dB" };
    return d;
}

inline const FxDesc& expanderDesc()
{
    static const FxDesc d { "expander", "AF-19", "AFO Expander", "Dinámica y transitorios",
        "Aumenta la distancia entre lo fuerte y lo débil: una puerta gradual.",
        { { "threshold", "Umbral", -60, 0, -35, "dB", 0, nullptr, "Nivel a partir del que actúa" },
          { "ratio", "Ratio", 1, 10, 2, ":1", 2.5f, nullptr, "Cuánto baja cada dB por debajo del umbral" },
          { "range", "Rango", -80, 0, -30, "dB", 0, nullptr, "Atenuación máxima" },
          { "attack", "Ataque", 0.1f, 200, 3, "ms", 10, nullptr, "Cuánto tarda en actuar" },
          { "release", "Liberación", 5, 2000, 150, "ms", 120, nullptr, "Cuánto tarda en soltar" } },
        "reducción dB" };
    return d;
}

inline const FxDesc& deplosiveDesc()
{
    static const FxDesc d { "deplosive", "AF-21", "AFO De-Plosive", "Dinámica y transitorios",
        "Quita los golpes de aire de las P y B: baja los graves solo en la explosión.",
        { { "freq", "Frecuencia", 60, 300, 140, "Hz", 140, nullptr, "Hasta dónde llega el golpe" },
          { "sens", "Sensibilidad", 0, 100, 50, "%", 0, nullptr, "Qué explosiones detecta" },
          { "range", "Reducción", -36, 0, -18, "dB", 0, nullptr, "Cuánto baja el grave" },
          { "release", "Liberación", 5, 2000, 80, "ms", 120, nullptr, "Cuánto tarda en soltar" } },
        "reducción dB" };
    return d;
}

inline const FxDesc& duckerDesc()
{
    static const FxDesc d { "ducker", "AF-23", "AFO Ducker", "Dinámica y transitorios",
        "Baja esta pista cuando suena otra (Cadena lateral): música que deja sitio a la voz.",
        { { "threshold", "Umbral", -60, 0, -35, "dB", 0, nullptr, "Nivel a partir del que actúa" },
          { "depth", "Profundidad", -40, 0, -9, "dB", 0, nullptr, "Cuánto baja" },
          { "attack", "Ataque", 0.1f, 200, 15, "ms", 10, nullptr, "Cuánto tarda en actuar" },
          { "hold", "Mantener", 0, 1000, 80, "ms", 100, nullptr, "Cuánto sigue abajo tras callar la otra" },
          { "release", "Liberación", 5, 2000, 250, "ms", 120, nullptr, "Cuánto tarda en soltar" } },
        "reducción dB" };
    return d;
}

inline const FxDesc& riderDesc()
{
    static const FxDesc d { "rider", "AF-24", "AFO Vocal Rider", "Dinámica y transitorios",
        "Sube y baja el nivel como un dedo en el fader para que la voz se quede en su sitio.",
        { { "target", "Objetivo", -40, -6, -20, "dB", 0, nullptr, "Nivel RMS al que lleva la voz" },
          { "range", "Recorrido", 0, 18, 8, "dB", 0, nullptr, "Cuánto puede subir o bajar" },
          { "speed", "Velocidad", 50, 3000, 400, "ms", 400, nullptr, "Lo que tarda en moverse" },
          { "gate", "Silencio", -70, -25, -48, "dB", 0, nullptr, "Por debajo se queda quieto (no sube el ruido)" } },
        "fader dB" };
    return d;
}

inline const FxDesc& envshaperDesc()
{
    static const FxDesc d { "envshaper", "AF-25", "AFO Envelope Shaper", "Dinámica y transitorios",
        "Dibuja el volumen al ritmo del proyecto: bombeo, rampas y cortes.",
        { { "rate", "Figura", 0, 4, 2, "", 0, "1 compás|1/2|1/4|1/8|1/16", "Cada cuánto se repite la forma" },
          { "shape", "Forma", 0, 4, 0, "", 0, "Bombeo|Rampa abajo|Rampa arriba|Triángulo|Cuadrada", "Dibujo del volumen" },
          { "depth", "Profundidad", 0, 100, 80, "%", 0, nullptr, "Cuánto baja" },
          { "phase", "Desplazar", 0, 100, 0, "%", 0, nullptr, "Mueve el comienzo de la forma" },
          { "smooth", "Suavidad", 0.5f, 50, 3, "ms", 8, nullptr, "Evita chasquidos" } },
        "volumen dB" };
    return d;
}

inline const FxDesc& tapeDesc()
{
    static const FxDesc d { "tape", "AF-27", "AFO Tape", "Saturación y color",
        "Cinta: saturación suave, pérdida de agudos según la velocidad, refuerzo grave y vaivén.",
        { { "drive", "Grabación", 0, 24, 6, "dB", 0, nullptr, "Nivel con el que se graba en la cinta" },
          { "speed", "Velocidad", 0, 2, 1, "", 0, "7,5 ips|15 ips|30 ips", "Más lenta = menos agudos y más grave" },
          { "wow", "Vaivén", 0, 100, 0, "%", 0, nullptr, "Variación lenta y rápida del tono" },
          { "bias", "Asimetría", 0, 100, 15, "%", 0, nullptr, "Armónicos pares" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" },
          { "output", "Salida", -24, 24, 0, "dB", 0, nullptr, "Nivel final" } },
        "" };
    return d;
}

inline const FxDesc& clipperDesc()
{
    static const FxDesc d { "clipper", "AF-28", "AFO Clipper", "Saturación y color",
        "Recorta picos con sobremuestreo ×4: más volumen sin bombeo.",
        { { "drive", "Empuje", 0, 24, 0, "dB", 0, nullptr, "Sube contra el techo" },
          { "ceiling", "Techo", -12, 0, -1, "dBFS", 0, nullptr, "Nivel máximo" },
          { "soft", "Suavidad", 0, 100, 20, "%", 0, nullptr, "0 = recorte duro" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "recorte dB" };
    return d;
}

inline const FxDesc& waveshaperDesc()
{
    static const FxDesc d { "waveshaper", "AF-29", "AFO Waveshaper", "Saturación y color",
        "Cinco curvas de distorsión con sobremuestreo ×4.",
        { { "curve", "Curva", 0, 4, 0, "", 0, "Plegado|Seno|Asimétrica|Rectificada|Fuzz", "Forma de la distorsión" },
          { "drive", "Empuje", 0, 40, 12, "dB", 0, nullptr, "Cuánto entra en la curva" },
          { "tone", "Tono", 500, 20000, 20000, "Hz", 5000, nullptr, "Corta agudos tras distorsionar" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" },
          { "output", "Salida", -24, 24, 0, "dB", 0, nullptr, "Nivel final" } },
        "" };
    return d;
}

inline const FxDesc& bitcrusherDesc()
{
    static const FxDesc d { "bitcrusher", "AF-30", "AFO Bitcrusher", "Saturación y color",
        "Reduce bits y frecuencia de muestreo.",
        { { "bits", "Bits", 1, 16, 8, "bit", 0, nullptr, "Menos bits = más ruido y aspereza" },
          { "rate", "Muestreo", 300, 48000, 12000, "Hz", 6000, nullptr, "Frecuencia de muestreo simulada" },
          { "jitter", "Inestable", 0, 100, 0, "%", 0, nullptr, "Desordena el reloj" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" },
          { "output", "Salida", -24, 24, 0, "dB", 0, nullptr, "Nivel final" } },
        "" };
    return d;
}

inline const FxDesc& exciterDesc()
{
    static const FxDesc d { "exciter", "AF-31", "AFO Exciter", "Saturación y color",
        "Crea armónicos nuevos solo en los agudos y los suma.",
        { { "freq", "Desde", 1000, 10000, 3000, "Hz", 3000, nullptr, "Dónde empieza" },
          { "amount", "Cantidad", 0, 100, 30, "%", 0, nullptr, "Cuántos armónicos suma" },
          { "drive", "Empuje", 0, 30, 12, "dB", 0, nullptr, "Cuánto los genera" },
          { "kind", "Armónicos", 0, 1, 0, "", 0, "Impares|Pares", "Impares = brillo duro; pares = cálido" } },
        "" };
    return d;
}

inline const FxDesc& subgenDesc()
{
    static const FxDesc d { "subgen", "AF-32", "AFO Sub Generator", "Saturación y color",
        "Genera una octava por debajo del grave que entra.",
        { { "freq", "Escucha hasta", 50, 250, 120, "Hz", 120, nullptr, "El grave que se divide" },
          { "sub", "Sub", -40, 12, -6, "dB", 0, nullptr, "Nivel de la octava grave" },
          { "tone", "Redondez", 30, 150, 70, "Hz", 70, nullptr, "Corta los armónicos del sub" },
          { "dry", "Original", -60, 0, 0, "dB", 0, nullptr, "Nivel de la señal original" } },
        "sub dB" };
    return d;
}

inline const FxDesc& ampDesc()
{
    static const FxDesc d { "amp", "AF-33", "AFO Amp & Cabinet", "Saturación y color",
        "Amplificador de dos etapas con ecualización y caja modelada con filtros (sin respuestas de impulso).",
        { { "gain", "Ganancia", 0, 50, 20, "dB", 0, nullptr, "Distorsión del previo" },
          { "bass", "Graves", -12, 12, 0, "dB", 0, nullptr, "Ecualización de graves" },
          { "mid", "Medios", -12, 12, 0, "dB", 0, nullptr, "Ecualización de medios" },
          { "treble", "Agudos", -12, 12, 0, "dB", 0, nullptr, "Ecualización de agudos" },
          { "cab", "Caja", 0, 4, 2, "", 0, "Sin caja|1×12|2×12|4×12|Bajo 8×10", "Respuesta de la caja" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" },
          { "output", "Salida", -24, 24, 0, "dB", 0, nullptr, "Nivel final" } },
        "" };
    return d;
}

inline const FxDesc& lofiDesc()
{
    static const FxDesc d { "lofi", "AF-34", "AFO Lo-Fi", "Saturación y color",
        "Sonido gastado: banda estrecha, vaivén, soplo, crujidos y pocos bits.",
        { { "low", "Corte grave", 20, 1000, 120, "Hz", 150, nullptr, "Quita graves" },
          { "high", "Corte agudo", 1000, 20000, 6000, "Hz", 5000, nullptr, "Quita agudos" },
          { "wow", "Vaivén", 0, 100, 25, "%", 0, nullptr, "Variación de tono" },
          { "noise", "Soplo", -90, -30, -90, "dB", 0, nullptr, "Ruido de fondo (−90 = nada)" },
          { "crackle", "Crujidos", 0, 100, 0, "%", 0, nullptr, "Chasquidos de vinilo" },
          { "bits", "Bits", 4, 16, 12, "bit", 0, nullptr, "Resolución" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "" };
    return d;
}

inline const FxDesc& gatedverbDesc()
{
    static const FxDesc d { "gatedverb", "AF-39", "AFO Reverse & Gated Verb", "Reverberación y espacios",
        "Reverb cortada de golpe o reverb al revés.",
        { { "mode", "Modo", 0, 1, 0, "", 0, "Compuerta|Reversa", "Compuerta corta la cola; Reversa la hace crecer" },
          { "time", "Duración", 50, 1500, 250, "ms", 300, nullptr, "Largo de la cola o del tramo invertido" },
          { "size", "Tamaño", 0, 100, 50, "%", 0, nullptr, "Tamaño de la sala" },
          { "damp", "Amortiguación", 1000, 20000, 9000, "Hz", 6000, nullptr, "Corte de agudos" },
          { "threshold", "Umbral", -60, 0, -35, "dB", 0, nullptr, "Nivel a partir del que actúa" },
          { "mix", "Mezcla", 0, 100, 35, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "" };
    return d;
}

inline const FxDesc& tapeechoDesc()
{
    static const FxDesc d { "tapeecho", "AF-42", "AFO Tape Echo", "Delays y ecos",
        "Eco de cinta: saturación, pérdida de agudos y vaivén en cada repetición.",
        { { "time", "Tiempo", 20, 2000, 350, "ms", 350, nullptr, "Distancia entre ecos" },
          { "sync", "Tempo", 0, 6, 0, "", 0, "Libre|1/2|1/4|1/8 con puntillo|1/8|1/16|1/4 tresillo", "Libre usa el tiempo en ms; las figuras siguen el tempo del proyecto" },
          { "feedback", "Repetición", 0, 105, 40, "%", 0, nullptr, "Por encima de 100 se autooscila" },
          { "drive", "Saturación", 0, 100, 35, "%", 0, nullptr, "Calor del lazo" },
          { "wow", "Vaivén", 0, 100, 20, "%", 0, nullptr, "Variación de velocidad" },
          { "tone", "Tono", 800, 16000, 5000, "Hz", 4000, nullptr, "Agudos que pierde cada eco" },
          { "mix", "Mezcla", 0, 100, 30, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "eco ms" };
    return d;
}

inline const FxDesc& pitchdelayDesc()
{
    static const FxDesc d { "pitchdelay", "AF-44", "AFO Pitch Delay", "Delays y ecos",
        "Cada eco sale más agudo o más grave que el anterior.",
        { { "time", "Tiempo", 40, 2000, 350, "ms", 350, nullptr, "Distancia entre ecos" },
          { "sync", "Tempo", 0, 6, 0, "", 0, "Libre|1/2|1/4|1/8 con puntillo|1/8|1/16|1/4 tresillo", "Libre usa el tiempo en ms; las figuras siguen el tempo del proyecto" },
          { "pitch", "Tono", -12, 12, 12, "st", 0, nullptr, "Semitonos por eco" },
          { "feedback", "Repetición", 0, 90, 45, "%", 0, nullptr, "Cuántos ecos" },
          { "tone", "Tono Hz", 1000, 16000, 9000, "Hz", 5000, nullptr, "Agudos del lazo" },
          { "mix", "Mezcla", 0, 100, 30, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "" };
    return d;
}

inline const FxDesc& diffdelayDesc()
{
    static const FxDesc d { "diffdelay", "AF-45", "AFO Diffusion Delay", "Delays y ecos",
        "Ecos que se deshacen en una nube.",
        { { "time", "Tiempo", 40, 2000, 400, "ms", 350, nullptr, "Distancia entre ecos" },
          { "sync", "Tempo", 0, 6, 0, "", 0, "Libre|1/2|1/4|1/8 con puntillo|1/8|1/16|1/4 tresillo", "Libre usa el tiempo en ms; las figuras siguen el tempo del proyecto" },
          { "diffusion", "Difusión", 0, 100, 70, "%", 0, nullptr, "0 = eco limpio, 100 = nube" },
          { "feedback", "Repetición", 0, 95, 50, "%", 0, nullptr, "Cuántos ecos" },
          { "tone", "Tono", 1000, 16000, 7000, "Hz", 5000, nullptr, "Agudos del lazo" },
          { "mix", "Mezcla", 0, 100, 30, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "" };
    return d;
}

inline const FxDesc& revdelayDesc()
{
    static const FxDesc d { "revdelay", "AF-46", "AFO Reverse Delay", "Delays y ecos",
        "Devuelve lo que acabas de tocar, al revés.",
        { { "time", "Tiempo", 60, 2000, 500, "ms", 400, nullptr, "Largo del tramo invertido" },
          { "sync", "Tempo", 0, 6, 0, "", 0, "Libre|1/2|1/4|1/8 con puntillo|1/8|1/16|1/4 tresillo", "Libre usa el tiempo en ms; las figuras siguen el tempo del proyecto" },
          { "feedback", "Repetición", 0, 90, 20, "%", 0, nullptr, "Vuelve a invertir el resultado" },
          { "mix", "Mezcla", 0, 100, 40, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "" };
    return d;
}

inline const FxDesc& chorusDesc()
{
    static const FxDesc d { "chorus", "AF-47", "AFO Chorus / Ensemble", "Modulación y tono",
        "Copias que se mueven despacio y ensanchan.",
        { { "mode", "Modo", 0, 1, 0, "", 0, "Chorus|Ensemble", "Ensemble usa seis copias" },
          { "rate", "Velocidad", 0.05f, 8, 0.8f, "Hz", 0.8f, nullptr, "Rapidez del movimiento" },
          { "depth", "Profundidad", 0, 100, 40, "%", 0, nullptr, "Cuánto se mueven" },
          { "width", "Anchura", 0, 100, 100, "%", 0, nullptr, "Apertura estéreo" },
          { "mix", "Mezcla", 0, 100, 50, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "" };
    return d;
}

inline const FxDesc& flangerDesc()
{
    static const FxDesc d { "flanger", "AF-48", "AFO Flanger", "Modulación y tono",
        "Barrido de peine clásico.",
        { { "rate", "Velocidad", 0.02f, 8, 0.25f, "Hz", 0.5f, nullptr, "Rapidez del barrido" },
          { "sync", "Tempo", 0, 6, 0, "", 0, "Libre|2 compases|1 compás|1/2|1/4|1/8|1/16", "Libre usa la velocidad en Hz; las figuras siguen el tempo del proyecto" },
          { "delay", "Retardo", 0.2f, 12, 2, "ms", 2, nullptr, "Centro del barrido" },
          { "depth", "Profundidad", 0, 100, 70, "%", 0, nullptr, "Recorrido" },
          { "feedback", "Realimentación", -95, 95, 50, "%", 0, nullptr, "Negativo = más hueco" },
          { "mix", "Mezcla", 0, 100, 50, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "" };
    return d;
}

inline const FxDesc& phaserDesc()
{
    static const FxDesc d { "phaser", "AF-49", "AFO Phaser", "Modulación y tono",
        "Muescas que suben y bajan por el espectro.",
        { { "stages", "Etapas", 0, 3, 1, "", 0, "4|6|8|12", "Más etapas, más muescas" },
          { "rate", "Velocidad", 0.02f, 8, 0.4f, "Hz", 0.5f, nullptr, "Rapidez del barrido" },
          { "sync", "Tempo", 0, 6, 0, "", 0, "Libre|2 compases|1 compás|1/2|1/4|1/8|1/16", "Libre usa la velocidad en Hz; las figuras siguen el tempo del proyecto" },
          { "centre", "Centro", 100, 6000, 800, "Hz", 800, nullptr, "Frecuencia central" },
          { "depth", "Profundidad", 0, 100, 70, "%", 0, nullptr, "Recorrido" },
          { "feedback", "Realimentación", 0, 95, 40, "%", 0, nullptr, "Resonancia" },
          { "mix", "Mezcla", 0, 100, 50, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "" };
    return d;
}

inline const FxDesc& tremoloDesc()
{
    static const FxDesc d { "tremolo", "AF-50", "AFO Tremolo / AutoPan", "Modulación y tono",
        "Mueve el volumen o el panorama.",
        { { "mode", "Modo", 0, 1, 0, "", 0, "Trémolo|AutoPan", "Volumen o panorama" },
          { "rate", "Velocidad", 0.05f, 20, 4, "Hz", 3, nullptr, "Rapidez" },
          { "sync", "Tempo", 0, 6, 0, "", 0, "Libre|2 compases|1 compás|1/2|1/4|1/8|1/16", "Libre usa la velocidad en Hz; las figuras siguen el tempo del proyecto" },
          { "depth", "Profundidad", 0, 100, 60, "%", 0, nullptr, "Cuánto se mueve" },
          { "shape", "Forma", 0, 2, 0, "", 0, "Seno|Triángulo|Cuadrada", "Forma de la onda" } },
        "" };
    return d;
}

inline const FxDesc& rotaryDesc()
{
    static const FxDesc d { "rotary", "AF-51", "AFO Rotary / Vibrato", "Modulación y tono",
        "Altavoz giratorio de dos rotores o vibrato puro.",
        { { "mode", "Modo", 0, 1, 0, "", 0, "Rotary|Vibrato", "Altavoz giratorio o solo tono" },
          { "speed", "Giro", 0, 1, 0, "", 0, "Lento|Rápido", "Acelera y frena como el de verdad" },
          { "rate", "Vibrato", 0.5f, 10, 5.5f, "Hz", 5, nullptr, "Velocidad del vibrato" },
          { "depth", "Profundidad", 0, 100, 50, "%", 0, nullptr, "Cantidad de movimiento" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "giro Hz" };
    return d;
}

inline const FxDesc& freqshiftDesc()
{
    static const FxDesc d { "freqshift", "AF-52", "AFO Frequency Shifter / Ring Mod", "Modulación y tono",
        "Suma o multiplica frecuencias: campanas, metales y robots.",
        { { "mode", "Modo", 0, 1, 0, "", 0, "Desplazar|Anillo", "Desplazar suma hercios; Anillo multiplica" },
          { "freq", "Frecuencia", -2000, 2000, 100, "Hz", 0, nullptr, "Hercios" },
          { "feedback", "Realimentación", 0, 90, 0, "%", 0, nullptr, "Vuelve a entrar" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "" };
    return d;
}

inline const FxDesc& vocoderDesc()
{
    static const FxDesc d { "vocoder", "AF-53", "AFO Formant / Vocoder", "Modulación y tono",
        "Vocoder de 16 bandas con portadora propia; el timbre se puede mover aparte del tono.",
        { { "carrier", "Portadora", 0, 2, 0, "", 0, "Sierra|Pulso|Ruido", "Lo que habla" },
          { "pitchMode", "Nota", 0, 1, 0, "", 0, "Fija|Sigue la voz", "Nota fija o la que se canta" },
          { "note", "Nota MIDI", 24, 72, 45, "", 0, nullptr, "Nota de la portadora (45 = La2)" },
          { "formant", "Formante", -12, 12, 0, "st", 0, nullptr, "Agudo o grave el timbre sin cambiar la nota" },
          { "sibil", "Consonantes", 0, 100, 40, "%", 0, nullptr, "Deja pasar las eses" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "" };
    return d;
}

inline const FxDesc& resonatorDesc()
{
    static const FxDesc d { "resonator", "AF-54", "AFO Resonator", "Modulación y tono",
        "Cuatro cuerdas afinadas a un acorde que resuenan con lo que entra.",
        { { "note", "Nota", 36, 72, 48, "", 0, nullptr, "Nota MIDI (48 = Do3)" },
          { "chord", "Acorde", 0, 4, 2, "", 0, "Unísono|Quinta|Mayor|Menor|Séptima", "Notas de las cuerdas" },
          { "decay", "Caída", 0.1f, 10, 2, "s", 1.5f, nullptr, "Cuánto resuenan" },
          { "bright", "Brillo", 500, 16000, 6000, "Hz", 4000, nullptr, "Agudos de la cuerda" },
          { "mix", "Mezcla", 0, 100, 50, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "" };
    return d;
}

inline const FxDesc& glitchDesc()
{
    static const FxDesc d { "glitch", "AF-56", "AFO Glitch / Beat Repeat", "Ritmo y glitch",
        "Repite trozos al final de cada tramo, en la rejilla del proyecto.",
        { { "interval", "Cada", 0, 3, 1, "", 0, "1/2 compás|1 compás|2 compases|4 compases", "Cada cuánto ocurre" },
          { "length", "Durante", 0, 2, 0, "", 0, "1/4|1/2|1 compás", "Cuánto dura" },
          { "grid", "Rejilla", 0, 4, 2, "", 0, "1/4|1/8|1/16|1/32|1/8 tresillo", "Tamaño del trozo" },
          { "chance", "Azar", 0, 100, 100, "%", 0, nullptr, "Probabilidad (mismo resultado siempre)" },
          { "decay", "Caída", -12, 0, 0, "dB", 0, nullptr, "Cada repetición más baja" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "repite" };
    return d;
}

inline const FxDesc& filtermotionDesc()
{
    static const FxDesc d { "filtermotion", "AF-59", "AFO Filter Motion", "Filtros creativos",
        "Filtro que se mueve con un LFO o con la fuerza de la señal.",
        { { "type", "Filtro", 0, 2, 0, "", 0, "Paso bajo|Paso banda|Paso alto", "Tipo" },
          { "cutoff", "Corte", 30, 18000, 1200, "Hz", 1000, nullptr, "Frecuencia" },
          { "reso", "Resonancia", 0, 100, 30, "%", 0, nullptr, "Pico en el corte" },
          { "rate", "Velocidad", 0.02f, 20, 0.5f, "Hz", 1, nullptr, "LFO" },
          { "sync", "Tempo", 0, 6, 0, "", 0, "Libre|2 compases|1 compás|1/2|1/4|1/8|1/16", "Libre usa la velocidad en Hz; las figuras siguen el tempo del proyecto" },
          { "lfo", "LFO", 0, 100, 50, "%", 0, nullptr, "Cuánto mueve el corte (±4 octavas)" },
          { "env", "Envolvente", -100, 100, 0, "%", 0, nullptr, "El volumen abre (+) o cierra (−)" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "corte Hz" };
    return d;
}

inline const FxDesc& tapestopDesc()
{
    static const FxDesc d { "tapestop", "AF-60", "AFO Tape Stop / Time FX", "Ritmo y glitch",
        "Frena la música como una cinta que se para. Automatiza «Parar».",
        { { "stop", "Parar", 0, 1, 0, "", 0, "Suena|Parar", "Se puede automatizar" },
          { "down", "Frenada", 50, 4000, 800, "ms", 800, nullptr, "Lo que tarda en pararse" },
          { "up", "Vuelta", 1, 1000, 40, "ms", 60, nullptr, "Lo que tarda en volver" } },
        "velocidad %" };
    return d;
}

inline const FxDesc& vocalrepairDesc()
{
    static const FxDesc d { "vocalrepair", "AF-69", "AFO Vocal Repair", "Voz profesional",
        "Quita chasquidos de boca y baja las respiraciones.",
        { { "click", "Chasquidos", 0, 100, 50, "%", 0, nullptr, "Sensibilidad (0 = apagado)" },
          { "breath", "Respiración", -40, 0, -12, "dB", 0, nullptr, "Cuánto baja las respiraciones" },
          { "breathThr", "Umbral resp.", -60, -15, -32, "dB", 0, nullptr, "Por debajo de este nivel se consideran respiración" } },
        "chasquidos|respiración dB" };
    return d;
}

inline const FxDesc& vocalstudioDesc()
{
    static const FxDesc d { "vocalstudio", "AF-70", "AFO Vocal Studio", "Voz profesional",
        "Cadena de voz en un módulo: corte, eses, compresor, cuerpo, presencia, aire, color y espacio.",
        { { "hpf", "Corte", 20, 250, 85, "Hz", 90, nullptr, "Quita graves inútiles" },
          { "deess", "Eses", 0, 100, 30, "%", 0, nullptr, "Baja la sibilancia" },
          { "comp", "Compresión", 0, 100, 40, "%", 0, nullptr, "Nivela la voz" },
          { "body", "Cuerpo", -9, 9, 0, "dB", 0, nullptr, "200 Hz" },
          { "presence", "Presencia", -9, 9, 2, "dB", 0, nullptr, "3,5 kHz" },
          { "air", "Aire", -9, 9, 2, "dB", 0, nullptr, "12 kHz" },
          { "color", "Color", 0, 100, 10, "%", 0, nullptr, "Saturación suave" },
          { "space", "Espacio", 0, 100, 10, "%", 0, nullptr, "Reverb" },
          { "output", "Salida", -24, 24, 0, "dB", 0, nullptr, "Nivel final" } },
        "compresor dB|eses dB" };
    return d;
}

inline const FxDesc& masterdynDesc()
{
    static const FxDesc d { "masterdyn", "AF-72", "AFO Master Dynamics", "Mastering y análisis",
        "Compresor de master centro/lados con paso alto en la detección y mezcla en paralelo.",
        { { "thrM", "Centro umbral", -40, 0, -14, "dB", 0, nullptr, "Umbral del centro" },
          { "ratioM", "Centro ratio", 1, 6, 1.5f, ":1", 2, nullptr, "Proporción del centro" },
          { "gainM", "Centro nivel", -6, 6, 0, "dB", 0, nullptr, "Nivel del centro" },
          { "thrS", "Lados umbral", -50, 0, -20, "dB", 0, nullptr, "Umbral de los lados" },
          { "ratioS", "Lados ratio", 1, 6, 1.5f, ":1", 2, nullptr, "Proporción de los lados" },
          { "gainS", "Lados nivel", -6, 6, 0, "dB", 0, nullptr, "Nivel de los lados" },
          { "sidechain", "Filtro", 20, 300, 80, "Hz", 90, nullptr, "El grave no manda en la compresión" },
          { "attack", "Ataque", 0.1f, 200, 30, "ms", 10, nullptr, "Cuánto tarda en actuar" },
          { "release", "Liberación", 5, 2000, 200, "ms", 120, nullptr, "Cuánto tarda en soltar" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Cuánto del efecto se oye frente a la señal seca" } },
        "centro dB|lados dB" };
    return d;
}

inline const FxDesc& imagerDesc()
{
    static const FxDesc d { "imager", "AF-74", "AFO Master Imager", "Mastering y análisis",
        "Anchura estéreo por bandas con la correlación a la vista.",
        { { "f1", "Cruce 1", 60, 800, 200, "Hz", 200, nullptr, "Entre graves y medios" },
          { "f2", "Cruce 2", 1000, 12000, 4000, "Hz", 3000, nullptr, "Entre medios y agudos" },
          { "low", "Grave", 0, 200, 100, "%", 0, nullptr, "Anchura del grave (0 = mono)" },
          { "mid", "Medio", 0, 200, 100, "%", 0, nullptr, "Anchura del medio" },
          { "high", "Agudo", 0, 200, 100, "%", 0, nullptr, "Anchura del agudo" } },
        "correlación L/R" };
    return d;
}

inline const FxDesc& oscilloscopeDesc()
{
    static const FxDesc d { "oscilloscope", "AF-77", "AFO Oscilloscope", "Mastering y análisis",
        "Forma de onda real, enganchada al cruce por cero. No cambia el sonido.",
        { { "time", "Tiempo", 2, 40, 12, "ms", 10, nullptr, "Ancho de la pantalla" },
          { "zoom", "Zoom", 0, 36, 0, "dB", 0, nullptr, "Amplía el dibujo (no el sonido)" } },
        "" };
    return d;
}

inline const FxDesc& phasemeterDesc()
{
    static const FxDesc d { "phasemeter", "AF-78", "AFO Phase Meter", "Mastering y análisis",
        "Correlación, equilibrio y nivel de los lados. No cambia el sonido.",
        { { "time", "Respuesta", 50, 3000, 400, "ms", 400, nullptr, "Promedio de la medida" } },
        "correlación L/R|equilibrio dB|lados dB" };
    return d;
}

inline const FxDesc& ditherDesc()
{
    static const FxDesc d { "dither", "AF-80", "AFO Dither & Export", "Mastering y análisis",
        "Ruido de dither al pasar a menos bits; último de la cadena del master.",
        { { "bits", "Bits", 0, 2, 0, "", 0, "16|20|24", "Resolución de la entrega" },
          { "noise", "Dither", 0, 2, 1, "", 0, "Ninguno|TPDF|TPDF perfilado", "Perfilado manda el ruido a los agudos" },
          { "blank", "Silencio", 0, 1, 1, "", 0, "Con ruido|Sin ruido", "Sin señal, sin ruido" } },
        "" };
    return d;
}

//==============================================================================
// Piezas comunes
#define AFO_FX(Class, xml, descFn) \
public: \
    Class (te::PluginCreationInfo i) : FxBase (i, descFn()) {} \
    AFO_FX_TYPE (xml, descFn)

// Cronograma de un LFO: al tempo sigue la posición de la canción (cae siempre igual); libre, corre solo
struct Lfo
{
    double ph = 0.0;
    void reset() { ph = 0.0; }
    // Fase 0..1 en la muestra i del tramo; `sync` es el índice de «Libre|2 compases|1 compás|1/2|1/4|1/8|1/16»
    static constexpr double beats[] = { 0, 8, 4, 2, 1, 0.5, 0.25 };
    double next (int sync, double hz, double pos, double bpm, double sr) noexcept
    {
        if (sync > 0) ph = pos * bpm / 60.0 / beats[std::clamp (sync, 1, 6)];
        else          ph += hz / sr;
        ph -= std::floor (ph);
        return ph;
    }
};

// Filtro de estado variable (TPT): estable al mover el corte muestra a muestra
struct Svf
{
    float s1 = 0, s2 = 0, lp = 0, bp = 0, hp = 0;
    void reset() { s1 = s2 = lp = bp = hp = 0; }
    void process (float x, float g, float k) noexcept      // g = tan(π·f/sr), k = 1/Q
    {
        hp = (x - (k + g) * s1 - s2) / (1.0f + g * (g + k));
        bp = g * hp + s1; s1 = g * hp + bp;
        lp = g * bp + s2; s2 = g * bp + lp;
    }
};

// Tres bandas Linkwitz-Riley de 4.º orden con la fase del segundo cruce compensada en el grave: la suma es plana
struct Cross3
{
    std::array<Biquad, 2> l1, h1, l2, h2, al, ah;
    void reset() { for (auto* a : { &l1, &h1, &l2, &h2, &al, &ah }) for (auto& b : *a) b.reset(); }
    void set (double f1, double f2, double sr)
    {
        f2 = std::max (f2, f1 * 1.2);
        for (auto& b : l1) b.set (Biquad::Type::lowpass, f1, 0.70710678, 0, sr);
        for (auto& b : h1) b.set (Biquad::Type::highpass, f1, 0.70710678, 0, sr);
        for (auto& b : l2) b.set (Biquad::Type::lowpass, f2, 0.70710678, 0, sr);
        for (auto& b : h2) b.set (Biquad::Type::highpass, f2, 0.70710678, 0, sr);
        for (auto& b : al) b.set (Biquad::Type::lowpass, f2, 0.70710678, 0, sr);
        for (auto& b : ah) b.set (Biquad::Type::highpass, f2, 0.70710678, 0, sr);
    }
    static float two (std::array<Biquad, 2>& f, float x, int c) noexcept { return f[1].process (f[0].process (x, c), c); }
    std::array<float, 3> process (float x, int c) noexcept
    {
        const float lo = two (l1, x, c), rest = two (h1, x, c);
        return { two (al, lo, c) + two (ah, lo, c), two (l2, rest, c), two (h2, rest, c) };
    }
};

// Correlación, equilibrio y nivel de los lados con un promedio exponencial
struct StereoStats
{
    double ll = 0, rr = 0, lr = 0;
    std::atomic<float> corr { 0.0f }, bal { 0.0f }, side { -100.0f };
    void reset() { ll = rr = lr = 0; corr.store (0.0f); bal.store (0.0f); side.store (-100.0f); }
    void push (const float* l, const float* r, int n, float ms, double sr)
    {
        const double c = 1.0 - std::exp (-n / (ms * 0.001 * sr));
        double a = 0, b = 0, x = 0;
        for (int i = 0; i < n; ++i) { a += (double) l[i] * l[i]; b += (double) r[i] * r[i]; x += (double) l[i] * r[i]; }
        ll += c * (a / n - ll); rr += c * (b / n - rr); lr += c * (x / n - lr);
        const bool alive = ll + rr > 1.0e-10;
        corr.store (alive ? (float) (lr / std::sqrt (std::max (1.0e-20, ll * rr))) : 0.0f);
        bal.store (alive ? (float) std::clamp (10.0 * std::log10 (std::max (1.0e-10, rr) / std::max (1.0e-10, ll)), -60.0, 60.0) : 0.0f);
        side.store (gainToDb ((float) std::sqrt (std::max (0.0, 0.25 * (ll + rr - 2 * lr)))));
    }
};

// Lectura al revés: dos lecturas de media ventana (sen², suman 1) que retroceden sobre lo último que entró
struct Reverser
{
    DelayLine d;
    double ph = 0.0;
    void prepare (double sr, double maxSec) { d.prepare ((int) (2.0 * maxSec * sr) + 16); reset(); }
    void reset() { d.clear(); ph = 0.0; }
    float process (float x, double len) noexcept
    {
        d.push (x);
        ph += 1.0 / len; ph -= std::floor (ph);
        float y = 0.0f;
        for (int h = 0; h < 2; ++h)
        {
            double q = ph + 0.5 * h; q -= std::floor (q);
            const float w = (float) std::sin (pi * q);
            y += w * w * d.read ((float) (1.0 + 2.0 * q * len));
        }
        return y;
    }
};

// Efectos con sobremuestreo ×4: la señal seca y la procesada salen alineadas y la latencia es entera
class OsFx : public FxBase
{
public:
    OsFx (te::PluginCreationInfo i, const FxDesc& d) : FxBase (i, d)
    {
        os = std::make_unique<juce::dsp::Oversampling<float>> (2, 2, juce::dsp::Oversampling<float>::filterHalfBandPolyphaseIIR, true, false);
        latency = std::ceil (os->getLatencyInSamples()) + 1.0f;
        wetDelay = latency - os->getLatencyInSamples();
    }
    double getLatencySeconds() override { return latency / sampleRate; }
protected:
    void prepareOs() { os->initProcessing ((size_t) chunk); for (auto& d : dryLine) d.prepare (64); for (auto& d : wetLine) d.prepare (16); resetOs(); }
    void resetOs() { os->reset(); for (auto& d : dryLine) d.clear(); for (auto& d : wetLine) d.clear(); }
    // l, r entran secas y salen procesadas por f(x); dry sale con la señal original alineada
    template <typename F> void run (float* l, float* r, int n, F&& f)
    {
        for (int i = 0; i < n; ++i) { dryLine[0].push (l[i]); dryLine[1].push (r[i]); }
        for (int i = 0; i < n; ++i)
        {
            dry[0][(size_t) i] = dryLine[0].read (latency + (float) (n - i));
            dry[1][(size_t) i] = dryLine[1].read (latency + (float) (n - i));
        }
        float* ch[2] = { l, r };
        juce::dsp::AudioBlock<float> block (ch, 2, (size_t) n);
        auto up = os->processSamplesUp (block);
        for (size_t k = 0; k < up.getNumChannels(); ++k)
        {
            auto* x = up.getChannelPointer (k);
            for (size_t i = 0; i < up.getNumSamples(); ++i) x[i] = f (x[i]);
        }
        os->processSamplesDown (block);
        for (int i = 0; i < n; ++i)
        {
            wetLine[0].push (l[i]); wetLine[1].push (r[i]);
            l[i] = wetLine[0].readLagrange (1.0f + wetDelay);
            r[i] = wetLine[1].readLagrange (1.0f + wetDelay);
        }
    }
    std::array<std::array<float, chunk>, 2> dry {};
    float latency = 0.0f;
private:
    std::unique_ptr<juce::dsp::Oversampling<float>> os;
    float wetDelay = 1.0f;
    std::array<DelayLine, 2> dryLine, wetLine;
};

//==============================================================================
// Utilidades
class PhaseAlign : public FxBase
{
    AFO_FX (PhaseAlign, "afoFxPhaseAlign", phasealignDesc)
    std::vector<float> extraMeters() override { return { st.corr.load() }; }
protected:
    void prepareFx (double sr) override { for (auto& d : line) d.prepare ((int) (0.031 * sr)); resetFx(); }
    void resetFx() override { for (auto& d : line) d.clear(); z = {}; st.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        const float ms = (float) sampleRate * 0.001f, base = p (0) * ms, lr = p (1) * ms;
        const float d[2] = { std::round (base + juce::jmax (0.0f, -lr)), std::round (base + juce::jmax (0.0f, lr)) };   // muestras enteras: no toca los agudos
        const int pol = choice (2);
        const bool rot = choice (3) == 1;
        const float t = std::tan ((float) pi * p (4) / (float) sampleRate), a = (t - 1.0f) / (t + 1.0f);
        float* io[2] = { l, r };
        for (int c = 0; c < 2; ++c)
            for (int i = 0; i < n; ++i)
            {
                line[(size_t) c].push (io[c][i]);
                float y = line[(size_t) c].read (1.0f + d[c]);
                const float ap = a * y + z[(size_t) c];           // pasatodo de 1.er orden: 90° en «freq»
                z[(size_t) c] = y - a * ap;
                if (rot) y = ap;
                io[c][i] = (pol == 3 || pol == c + 1) ? -y : y;
            }
        st.push (l, r, n, 400.0f, sampleRate);
    }
private:
    std::array<DelayLine, 2> line;
    std::array<float, 2> z {};
    StereoStats st;
};

class StereoTool : public FxBase
{
    AFO_FX (StereoTool, "afoFxStereoTool", stereotoolDesc)
    std::vector<float> extraMeters() override { return { st.corr.load() }; }
protected:
    void resetFx() override { hp.reset(); st.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        const float w = p (0) / 100.0f, gm = dbToGain (p (4)), gs = dbToGain (p (5)), ang = p (2) * (float) pi / 180.0f;
        const float cs = std::cos (ang), sn = std::sin (ang);
        const bool mono = p (1) > 21.0f, swap = choice (3) == 1;
        if (mono) hp.set (Biquad::Type::highpass, p (1), 0.7071, 0, sampleRate);
        for (int i = 0; i < n; ++i)
        {
            const float m = 0.5f * (l[i] + r[i]) * gm;
            float s = 0.5f * (l[i] - r[i]) * gs * w;
            const float f = hp.process (s, 0);
            if (mono) s = f;
            const float a = m + s, b = m - s;
            const float x = cs * a - sn * b, y = sn * a + cs * b;      // giro positivo: hacia la derecha
            l[i] = swap ? y : x; r[i] = swap ? x : y;
        }
        st.push (l, r, n, 400.0f, sampleRate);
    }
private:
    Biquad hp;
    StereoStats st;
};

class TunerFx : public FxBase
{
    AFO_FX (TunerFx, "afoFxTuner", tunerDesc)
    std::vector<float> extraMeters() override
    {
        const float m = midi.load();
        if (m <= 0.0f) return { 0, 0, 0 };
        const float shifted = m - 12.0f * std::log2 (target (0) / 440.0f), note = std::round (shifted);
        return { note, 100.0f * (shifted - note), 440.0f * std::pow (2.0f, (m - 69.0f) / 12.0f) };
    }
protected:
    void prepareFx (double sr) override { tr.prepare (sr); resetFx(); }
    void resetFx() override { tr.reset(); midi.store (0.0f); f = ph = 0.0; k = 0; acc = last = {}; have = false; }
    // YIN dice la nota; la frecuencia fina sale del giro de fase entre bloques de la señal bajada a 0 Hz
    void processFx (float* l, float* r, int n) override
    {
        for (int i = 0; i < n; ++i)
        {
            const float m = 0.5f * (l[i] + r[i]);
            if (tr.push (m, 60.0f, 1200.0f))
            {
                const double hz = tr.midi > 0.0f ? 440.0 * std::exp2 ((tr.midi - 69.0) / 12.0) : 0.0;
                if (hz <= 0.0) { f = 0.0; midi.store (0.0f); }
                else if (f <= 0.0 || std::abs (12.0 * std::log2 (hz / f)) > 0.4) { f = hz; ph = 0.0; k = 0; acc = {}; have = false; midi.store (tr.midi); }
            }
            if (f <= 0.0) continue;
            const double w = 0.5 - 0.5 * std::cos (2 * pi * k / block);
            acc += std::polar (w * m, -2 * pi * ph);
            ph += f / sampleRate; ph -= std::floor (ph);
            if (++k >= block)
            {
                if (have)
                {
                    const double hz = f + std::arg (acc * std::conj (last)) / (2 * pi) * sampleRate / block;
                    midi.store ((float) (69.0 + 12.0 * std::log2 (juce::jmax (20.0, hz) / 440.0)));
                }
                last = acc; acc = {}; k = 0; have = true;
            }
        }
        if (choice (1) == 1) { std::fill (l, l + n, 0.0f); std::fill (r, r + n, 0.0f); }
    }
private:
    static constexpr int block = 4096;
    PitchTracker tr;
    double f = 0.0, ph = 0.0;
    int k = 0;
    std::complex<double> acc {}, last {};
    bool have = false;
    std::atomic<float> midi { 0.0f };
};

//==============================================================================
// Ecualización
// AF-09: FIR de fase cero (módulo de los biquads muestreado y enventanado) por convolución rápida:
// bloques de 4096, núcleo de 4097, FFT de 8192. El núcleo se rehace solo cuando cambia un parámetro
class LinearEq : public FxBase
{
    AFO_FX (LinearEq, "afoFxLinearEq", lineareqDesc)
    double getLatencySeconds() override { return (B + K / 2) / sampleRate; }
    double getTailLength() const override { return 0.2; }
    static constexpr int order = 13, N = 1 << order, B = N / 2, K = B, bins = N / 2 + 1;
protected:
    void prepareFx (double sr) override
    {
        fft = std::make_unique<juce::dsp::FFT> (order);
        work.assign (2 * N, 0.0f); kern.assign (2 * N, 0.0f);
        work[0] = 1.0f; fft->performRealOnlyForwardTransform (work.data()); fft->performRealOnlyInverseTransform (work.data());
        scale = 1.0f / work[0];
        for (auto& c : ch) { c.in.assign (B, 0.0f); c.out.assign (B, 0.0f); c.tail.assign (N, 0.0f); }
        cs.resize (bins);
        for (int k = 0; k < bins; ++k) cs[(size_t) k] = std::polar (1.0, -2 * pi * k / N);
        (void) sr; last.fill (1.0e9f);
        resetFx();
        design();
    }
    void resetFx() override { for (auto& c : ch) { std::fill (c.in.begin(), c.in.end(), 0.0f); std::fill (c.out.begin(), c.out.end(), 0.0f); std::fill (c.tail.begin(), c.tail.end(), 0.0f); } pos = 0; }
    void processFx (float* l, float* r, int n) override
    {
        float* io[2] = { l, r };
        for (int i = 0; i < n; ++i)
        {
            for (int c = 0; c < 2; ++c)
            {
                auto& s = ch[(size_t) c];
                const float x = io[c][i];
                io[c][i] = s.out[(size_t) pos];
                s.in[(size_t) pos] = x;
            }
            if (++pos >= B) { pos = 0; design(); for (auto& c : ch) block (c); }
        }
    }
private:
    struct Chan { std::vector<float> in, out, tail; };
    void block (Chan& c)
    {
        std::copy (c.in.begin(), c.in.end(), work.begin());
        std::fill (work.begin() + B, work.end(), 0.0f);
        fft->performRealOnlyForwardTransform (work.data());
        for (int k = 0; k < N; ++k)
        {
            const float a = work[(size_t) (2 * k)], b = work[(size_t) (2 * k + 1)], x = kern[(size_t) (2 * k)], y = kern[(size_t) (2 * k + 1)];
            work[(size_t) (2 * k)] = a * x - b * y; work[(size_t) (2 * k + 1)] = a * y + b * x;
        }
        fft->performRealOnlyInverseTransform (work.data());
        for (int i = 0; i < N; ++i) c.tail[(size_t) i] += work[(size_t) i] * scale;
        std::copy (c.tail.begin(), c.tail.begin() + B, c.out.begin());
        std::copy (c.tail.begin() + B, c.tail.end(), c.tail.begin());
        std::fill (c.tail.begin() + B, c.tail.end(), 0.0f);
    }
    void design()
    {
        std::array<float, 9> v {};
        bool same = true;
        for (int i = 0; i < 9; ++i) { v[(size_t) i] = initialised ? p (i) : target (i); same = same && std::abs (v[(size_t) i] - last[(size_t) i]) < 1.0e-3f * juce::jmax (1.0f, std::abs (v[(size_t) i])); }
        if (same) return;
        last = v;
        std::array<Biquad, 4> f;
        f[0].set (Biquad::Type::highpass, v[0], 0.7071, 0, sampleRate);
        f[1].set (Biquad::Type::lowShelf, v[1], 0.7071, v[2], sampleRate);
        f[2].set (Biquad::Type::bell, v[3], v[5], v[4], sampleRate);
        f[3].set (Biquad::Type::highShelf, v[6], 0.7071, v[7], sampleRate);
        const double out = std::pow (10.0, v[8] / 20.0);
        std::fill (work.begin(), work.end(), 0.0f);
        for (int k = 0; k < bins; ++k)
        {
            double m = out;
            for (int b = v[0] > 21.0f ? 0 : 1; b < 4; ++b)
            {
                const auto z = cs[(size_t) k], z2 = z * z;
                m *= std::abs ((f[(size_t) b].b0 + f[(size_t) b].b1 * z + f[(size_t) b].b2 * z2) / (1.0 + f[(size_t) b].a1 * z + f[(size_t) b].a2 * z2));
            }
            work[(size_t) (2 * k)] = (float) m;
            if (k > 0 && k < N / 2) work[(size_t) (2 * (N - k))] = (float) m;
        }
        fft->performRealOnlyInverseTransform (work.data());           // impulso de fase cero, centrado en 0
        std::fill (kern.begin(), kern.end(), 0.0f);
        for (int i = -K / 2; i <= K / 2; ++i)
        {
            const float w = 0.5f + 0.5f * (float) std::cos (2 * pi * i / (K + 2));
            kern[(size_t) (i + K / 2)] = work[(size_t) ((i + N) % N)] * scale * w;
        }
        fft->performRealOnlyForwardTransform (kern.data());
    }
    std::unique_ptr<juce::dsp::FFT> fft;
    std::vector<float> work, kern;
    std::vector<std::complex<double>> cs;
    std::array<Chan, 2> ch;
    std::array<float, 9> last {};
    float scale = 1.0f;
    int pos = 0;
};

class GraphicEq : public FxBase
{
    AFO_FX (GraphicEq, "afoFxGraphicEq", graphiceqDesc)
protected:
    void resetFx() override { for (auto& b : band) b.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        static constexpr double hz[] = { 31.25, 62.5, 125, 250, 500, 1000, 2000, 4000, 8000, 16000 };
        const float out = dbToGain (p (10));
        for (int b = 0; b < 10; ++b) band[(size_t) b].set (Biquad::Type::bell, hz[b], 1.41, p (b), sampleRate);
        for (int i = 0; i < n; ++i)
        {
            for (auto& b : band) { l[i] = b.process (l[i], 0); r[i] = b.process (r[i], 1); }
            l[i] *= out; r[i] *= out;
        }
    }
private:
    std::array<Biquad, 10> band;
};

class TiltEq : public FxBase
{
    AFO_FX (TiltEq, "afoFxTiltEq", tilteqDesc)
protected:
    void resetFx() override { lo.reset(); hi.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        const float t = p (0), out = dbToGain (p (2));
        lo.set (Biquad::Type::lowShelf, p (1), 0.5, -t, sampleRate);
        hi.set (Biquad::Type::highShelf, p (1), 0.5, t, sampleRate);
        for (int i = 0; i < n; ++i)
        {
            l[i] = out * hi.process (lo.process (l[i], 0), 0);
            r[i] = out * hi.process (lo.process (r[i], 1), 1);
        }
    }
private:
    Biquad lo, hi;
};

// AF-12: STFT; cada frecuencia se compara con la media de su entorno (±1/3 de octava) y se baja el exceso
class ResonanceFx : public FxBase
{
    AFO_FX (ResonanceFx, "afoFxResonance", resonanceDesc)
    double getLatencySeconds() override { return N / sampleRate; }
    double getTailLength() const override { return 0.1; }
    std::vector<float> extraMeters() override { return { red.load() }; }
    static constexpr int order = 11, N = 1 << order, hop = N / 4, bins = N / 2 + 1;
protected:
    void prepareFx (double) override
    {
        fft = std::make_unique<juce::dsp::FFT> (order);
        win.resize (N);
        for (int i = 0; i < N; ++i) win[(size_t) i] = 0.5f - 0.5f * std::cos (2.0f * (float) pi * (float) i / (float) N);
        for (auto& f : frame) f.assign (2 * N, 0.0f);
        auto& t = frame[0];
        t[0] = 1.0f; fft->performRealOnlyForwardTransform (t.data()); fft->performRealOnlyInverseTransform (t.data());
        scale = 1.0f / (t[0] * 1.5f);
        for (auto& c : ch) { c.in.assign (N, 0.0f); c.out.assign (N, 0.0f); }
        resetFx();
    }
    void resetFx() override
    {
        for (auto& c : ch) { std::fill (c.in.begin(), c.in.end(), 0.0f); std::fill (c.out.begin(), c.out.end(), 0.0f); }
        g.fill (0.0f); w = count = 0; red.store (0.0f);
    }
    void processFx (float* l, float* r, int n) override
    {
        const float mix = p (7) / 100.0f;
        float* io[2] = { l, r };
        for (int i = 0; i < n; ++i)
        {
            for (int c = 0; c < 2; ++c)
            {
                auto& s = ch[(size_t) c];
                const float x = io[c][i], wet = s.out[(size_t) w], dry = s.in[(size_t) w];
                s.out[(size_t) w] = 0.0f; s.in[(size_t) w] = x;
                io[c][i] = dry + mix * (wet - dry);
            }
            if (++w >= N) w = 0;
            if (++count >= hop) { count = 0; step(); }
        }
    }
private:
    struct Chan { std::vector<float> in, out; };
    void step()
    {
        for (int c = 0; c < 2; ++c)
        {
            auto& f = frame[(size_t) c];
            for (int i = 0; i < N; ++i) f[(size_t) i] = ch[(size_t) c].in[(size_t) ((w + i) % N)] * win[(size_t) i];
            std::fill (f.begin() + N, f.end(), 0.0f);
            fft->performRealOnlyForwardTransform (f.data());
        }
        std::array<double, bins + 1> sum {};
        std::array<float, bins> pw {};
        for (int k = 0; k < bins; ++k)
        {
            float e = 1.0e-9f;
            for (auto& f : frame) e += f[(size_t) (2 * k)] * f[(size_t) (2 * k)] + f[(size_t) (2 * k + 1)] * f[(size_t) (2 * k + 1)];
            pw[(size_t) k] = e; sum[(size_t) k + 1] = sum[(size_t) k] + std::log10 ((double) e);
        }
        const float depth = p (0) / 100.0f, sens = p (1), mx = p (2);
        const int k0 = juce::jmax (2, (int) (p (3) * N / sampleRate)), k1 = juce::jmin (bins - 2, (int) (p (4) * N / sampleRate));
        const float relC = 1.0f - (float) std::exp (-hop / (p (5) * 0.001 * sampleRate));
        float worst = 0.0f;
        for (int k = 0; k < bins; ++k)
        {
            float want = 0.0f;
            if (k >= k0 && k <= k1)
            {
                const int a = juce::jmax (1, (int) (k / 1.26) - 3), b = juce::jmin (bins - 1, (int) (k * 1.26) + 3);
                const float env = (float) (10.0 * (sum[(size_t) b + 1] - sum[(size_t) a]) / (b + 1 - a));
                const float over = 10.0f * std::log10 (pw[(size_t) k]) - env - 6.0f - sens;   // 6 dB: lo que sobresale un lóbulo normal
                want = -juce::jlimit (0.0f, mx, over * depth);
            }
            float& cur = g[(size_t) k];
            cur += (want < cur ? 0.6f : relC) * (want - cur);
            worst = juce::jmin (worst, cur);
        }
        red.store (worst);
        const bool listen = choice (6) == 1;
        for (int c = 0; c < 2; ++c)
        {
            auto& f = frame[(size_t) c];
            for (int k = 0; k < bins; ++k)
            {
                const float m = dbToGain (g[(size_t) k]), q = listen ? 1.0f - m : m;
                f[(size_t) (2 * k)] *= q; f[(size_t) (2 * k + 1)] *= q;
            }
            for (int k = 1; k < N / 2; ++k) { f[(size_t) (2 * (N - k))] = f[(size_t) (2 * k)]; f[(size_t) (2 * (N - k) + 1)] = -f[(size_t) (2 * k + 1)]; }
            fft->performRealOnlyInverseTransform (f.data());
            for (int i = 0; i < N; ++i) ch[(size_t) c].out[(size_t) ((w + i) % N)] += f[(size_t) i] * win[(size_t) i] * scale;
        }
    }
    std::unique_ptr<juce::dsp::FFT> fft;
    std::vector<float> win;
    std::array<std::vector<float>, 2> frame;
    std::array<Chan, 2> ch;
    std::array<float, bins> g {};
    std::atomic<float> red { 0.0f };
    float scale = 1.0f;
    int w = 0, count = 0;
};

//==============================================================================
// Dinámica
class AnalogComp : public FxBase
{
    AFO_FX (AnalogComp, "afoFxAnalogComp", analogcompDesc)
    std::vector<float> extraMeters() override { return { gr.exchange (0.0f) }; }
protected:
    void prepareFx (double sr) override { dc.set (Biquad::Type::highpass, 8, 0.7071, 0, sr); resetFx(); }
    void resetFx() override { fast = slow = env = 0.0f; dc.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        const int t = juce::jlimit (0, 2, choice (0));
        const float thr = -8.0f - 0.36f * p (1), mk = dbToGain (p (2)), col = 0.5f * p (3) / 100.0f, mix = p (4) / 100.0f;
        static constexpr float ratio[] = { 4.0f, 10.0f, 6.0f }, knee[] = { 12.0f, 3.0f, 30.0f }, att[] = { 10.0f, 0.4f, 25.0f }, r1[] = { 60.0f, 90.0f, 250.0f }, r2[] = { 1500.0f, 90.0f, 900.0f };
        const float ca = onePole (att[t], sampleRate), c1 = onePole (r1[t], sampleRate), c2 = onePole (r2[t], sampleRate), fall = onePole (t == 1 ? 8.0f : 25.0f, sampleRate);
        float lo = 0.0f;
        for (int i = 0; i < n; ++i)
        {
            const float x = juce::jmax (std::abs (l[i]), std::abs (r[i]));
            env = x > env ? x : env + fall * (x - env);                       // pico con caída corta
            const float want = compressorGainDb (gainToDb (env), thr, ratio[t], knee[t]);
            fast += (want < fast ? ca : c1) * (want - fast);
            slow += (want < slow ? ca * 0.3f : c2) * (want - slow);
            const float g = juce::jmin (fast, slow * 0.8f);                  // memoria: tras mucho rato comprimiendo, suelta despacio
            lo = juce::jmin (lo, g);
            const float k = dbToGain (g) * mk;
            for (auto* ch : { l, r })
            {
                float y = ch[i] * k;
                if (col > 0.0f) y = y + col * (dc.process (y * y, ch == l ? 0 : 1));
                ch[i] += mix * (y - ch[i]);
            }
        }
        gr.store (juce::jmin (gr.load(), lo));
    }
private:
    float fast = 0, slow = 0, env = 0;
    Biquad dc;
    std::atomic<float> gr { 0.0f };
};

class Multiband : public FxBase
{
    AFO_FX (Multiband, "afoFxMultiband", multibandDesc)
    std::vector<float> extraMeters() override { return { gr[0].exchange (0.0f), gr[1].exchange (0.0f), gr[2].exchange (0.0f) }; }
protected:
    void prepareFx (double sr) override { for (auto& c : comp) c.prepare (sr); x.reset(); }
    void resetFx() override { x.reset(); for (auto& c : comp) c.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        x.set (p (0), p (1), sampleRate);
        std::array<float, 3> g { dbToGain (p (4)), dbToGain (p (7)), dbToGain (p (10)) }, lo {};
        for (int i = 0; i < n; ++i)
        {
            const auto a = x.process (l[i], 0), b = x.process (r[i], 1);
            float sl = 0, sr = 0;
            for (size_t k = 0; k < 3; ++k)
            {
                const float q = comp[k].next (a[k], b[k], p (2 + 3 * (int) k), p (3 + 3 * (int) k), 6.0f, p (11), p (12), false) * g[k];
                lo[k] = juce::jmin (lo[k], comp[k].grDb);
                sl += a[k] * q; sr += b[k] * q;
            }
            l[i] = sl; r[i] = sr;
        }
        for (size_t k = 0; k < 3; ++k) gr[k].store (juce::jmin (gr[k].load(), lo[k]));
    }
private:
    Cross3 x;
    std::array<Compressor, 3> comp;
    std::array<std::atomic<float>, 3> gr {};
};

class Upward : public FxBase
{
    AFO_FX (Upward, "afoFxUpward", upwardDesc)
    std::vector<float> extraMeters() override { return { cur.load() }; }
protected:
    void resetFx() override { rms = 0.0f; g = 0.0f; }
    void processFx (float* l, float* r, int n) override
    {
        const float thr = p (0), slope = 1.0f - 1.0f / p (1), range = p (2), floor = p (3), mix = p (6) / 100.0f;
        const float ca = onePole (p (4), sampleRate), cr = onePole (p (5), sampleRate), cd = onePole (15.0f, sampleRate);
        for (int i = 0; i < n; ++i)
        {
            rms += cd * (0.5f * (l[i] * l[i] + r[i] * r[i]) - rms);
            const float lv = gainToDb (std::sqrt (rms) * 1.41421356f);
            float want = juce::jlimit (0.0f, range, (thr - lv) * slope);
            if (lv < floor) want = juce::jmax (0.0f, want - 2.0f * (floor - lv));       // bajo el suelo deja de subir
            g += (want < g ? ca : cr) * (want - g);                                     // ataque: baja la ganancia deprisa
            const float q = 1.0f + mix * (dbToGain (g) - 1.0f);
            l[i] *= q; r[i] *= q;
        }
        cur.store (g);
    }
private:
    float rms = 0, g = 0;
    std::atomic<float> cur { 0.0f };
};

class Expander : public FxBase
{
    AFO_FX (Expander, "afoFxExpander", expanderDesc)
    bool keyed() const override { return true; }
    std::vector<float> extraMeters() override { return { gr.exchange (0.0f) }; }
protected:
    void resetFx() override { rms = 0.0f; g = 0.0f; }
    void processFx (float* l, float* r, int n) override
    {
        const float thr = p (0), k = p (1) - 1.0f, range = p (2);
        const float ca = onePole (p (3), sampleRate), cr = onePole (p (4), sampleRate), cd = onePole (5.0f, sampleRate);
        float lo = 0.0f;
        for (int i = 0; i < n; ++i)
        {
            const float a = key != nullptr ? key[i] : l[i], b = key != nullptr ? key[i] : r[i];
            rms += cd * (0.5f * (a * a + b * b) - rms);
            const float want = juce::jmax (range, juce::jmin (0.0f, (gainToDb (std::sqrt (rms) * 1.41421356f) - thr) * k));
            g += (want > g ? ca : cr) * (want - g);
            lo = juce::jmin (lo, g);
            const float q = dbToGain (g);
            l[i] *= q; r[i] *= q;
        }
        gr.store (juce::jmin (gr.load(), lo));
    }
private:
    float rms = 0, g = 0;
    std::atomic<float> gr { 0.0f };
};

class DePlosive : public FxBase
{
    AFO_FX (DePlosive, "afoFxDePlosive", deplosiveDesc)
    std::vector<float> extraMeters() override { return { gr.exchange (0.0f) }; }
protected:
    void resetFx() override { lp.reset(); cut.reset(); lowF = lowS = rest = g = 0.0f; }
    void processFx (float* l, float* r, int n) override
    {
        lp.set (Biquad::Type::lowpass, p (0), 0.5, 0, sampleRate);
        const float need = 18.0f - 0.16f * p (1), range = p (2);            // dB que el grave debe saltar sobre lo normal
        const float cf = onePole (6.0f, sampleRate), cs = onePole (250.0f, sampleRate), ca = onePole (2.0f, sampleRate), cr = onePole (p (3), sampleRate);
        float lo = 0.0f;
        for (int i = 0; i < n; ++i)
        {
            const float a = lp.process (l[i], 0), b = lp.process (r[i], 1), m = 0.5f * (a + b), h = 0.5f * (l[i] + r[i]) - m;
            lowF += cf * (m * m - lowF);
            rest += cf * (h * h - rest);
            const float jump = 10.0f * std::log10 ((lowF + 1.0e-8f) / (lowS + 1.0e-6f)), dom = 10.0f * std::log10 ((lowF + 1.0e-8f) / (rest + 1.0e-8f));
            const bool pop = lowF > 4.0e-5f && jump > need && dom > 3.0f;
            lowS += cs * (m * m - lowS) * (pop ? 0.15f : 1.0f);             // la explosión apenas mueve su referencia
            const float want = pop ? range : 0.0f;
            g += (want < g ? ca : cr) * (want - g);
            lo = juce::jmin (lo, g);
            if (i % 8 == 0) cut.set (Biquad::Type::lowShelf, 1.4 * p (0), 0.8, g, sampleRate);   // estante que se mueve con la reducción
            l[i] = cut.process (l[i], 0); r[i] = cut.process (r[i], 1);
        }
        gr.store (juce::jmin (gr.load(), lo));
    }
private:
    Biquad lp, cut;
    float lowF = 0, lowS = 0, rest = 0, g = 0;
    std::atomic<float> gr { 0.0f };
};

class Ducker : public FxBase
{
    AFO_FX (Ducker, "afoFxDucker", duckerDesc)
    bool keyed() const override { return true; }
    std::vector<float> extraMeters() override { return { gr.exchange (0.0f) }; }
protected:
    void resetFx() override { env = g = 0.0f; hold = 0; }
    void processFx (float* l, float* r, int n) override
    {
        const float thr = p (0), depth = p (1), ca = onePole (p (2), sampleRate), cr = onePole (p (4), sampleRate), fall = onePole (20.0f, sampleRate);
        float lo = 0.0f;
        for (int i = 0; i < n; ++i)
        {
            const float x = key != nullptr ? std::abs (key[i]) : 0.0f;       // sin cadena lateral no hace nada
            env = x > env ? x : env + fall * (x - env);
            if (gainToDb (env) > thr) hold = (int) (p (3) * 0.001 * sampleRate) + 1;
            else if (hold > 0) --hold;
            const float want = hold > 0 ? depth : 0.0f;
            g += (want < g ? ca : cr) * (want - g);
            lo = juce::jmin (lo, g);
            const float q = dbToGain (g);
            l[i] *= q; r[i] *= q;
        }
        gr.store (juce::jmin (gr.load(), lo));
    }
private:
    float env = 0, g = 0;
    int hold = 0;
    std::atomic<float> gr { 0.0f };
};

class Rider : public FxBase
{
    AFO_FX (Rider, "afoFxRider", riderDesc)
    std::vector<float> extraMeters() override { return { cur.load() }; }
protected:
    void resetFx() override { rms = 0.0f; g = 0.0f; }
    void processFx (float* l, float* r, int n) override
    {
        const float cd = onePole (120.0f, sampleRate), cs = onePole (p (2), sampleRate), range = p (1);
        for (int i = 0; i < n; ++i)
        {
            rms += cd * (0.5f * (l[i] * l[i] + r[i] * r[i]) - rms);
            const float lv = gainToDb (std::sqrt (rms));
            if (lv > p (3)) g += cs * (juce::jlimit (-range, range, p (0) - lv) - g);
            const float q = dbToGain (g);
            l[i] *= q; r[i] *= q;
        }
        cur.store (g);
    }
private:
    float rms = 0, g = 0;
    std::atomic<float> cur { 0.0f };
};

class EnvShaper : public FxBase
{
    AFO_FX (EnvShaper, "afoFxEnvShaper", envshaperDesc)
    std::vector<float> extraMeters() override { return { gainToDb (g) }; }
protected:
    void resetFx() override { g = 1.0f; }
    void processFx (float* l, float* r, int n) override
    {
        static constexpr double beats[] = { 4, 2, 1, 0.5, 0.25 };
        const double per = beats[juce::jlimit (0, 4, choice (0))] * 60.0 / juce::jmax (20.0f, bpm.load());
        const int sh = choice (1);
        const float depth = p (2) / 100.0f, c = onePole (p (4), sampleRate);
        for (int i = 0; i < n; ++i)
        {
            double q = (songPos + i / sampleRate) / per + p (3) / 100.0 + 1.0e-9;
            const float x = (float) (q - std::floor (q));
            const float v = sh == 0 ? 1.0f - (1.0f - juce::jmin (1.0f, x * 1.6f)) * (1.0f - juce::jmin (1.0f, x * 1.6f))
                          : sh == 1 ? 1.0f - x : sh == 2 ? x : sh == 3 ? 1.0f - std::abs (2.0f * x - 1.0f) : (x < 0.5f ? 1.0f : 0.0f);
            g += c * (1.0f - depth * (1.0f - v) - g);
            l[i] *= g; r[i] *= g;
        }
    }
private:
    float g = 1.0f;
};

//==============================================================================
// Saturación y color
class TapeFx : public OsFx
{
public:
    TapeFx (te::PluginCreationInfo i) : OsFx (i, tapeDesc()) {}
    AFO_FX_TYPE ("afoFxTape", tapeDesc)
    double getLatencySeconds() override { return (latency + base()) / sampleRate; }
protected:
    float base() const { return (float) std::round (0.003 * sampleRate); }
    void prepareFx (double sr) override { prepareOs(); for (auto& d : line) d.prepare ((int) (0.02 * sr)); for (auto& d : dl) d.prepare ((int) (0.02 * sr)); resetFx(); }
    void resetFx() override { resetOs(); for (auto& d : line) d.clear(); for (auto& d : dl) d.clear(); hf.reset(); bump.reset(); dc.reset(); w1 = w2 = 0.0; }
    void processFx (float* l, float* r, int n) override
    {
        static constexpr double top[] = { 9000, 15000, 21000 }, head[] = { 90, 60, 40 };
        const int s = juce::jlimit (0, 2, choice (1));
        const float g = dbToGain (p (0)), b = 0.4f * p (3) / 100.0f, off = std::tanh (b), norm = 1.0f / (g * (1.0f - off * off));
        run (l, r, n, [=] (float x) { return (std::tanh (g * x + b) - off) * norm; });
        hf.set (Biquad::Type::lowpass, top[s], 0.6, 0, sampleRate);
        bump.set (Biquad::Type::bell, head[s], 0.9, 1.5, sampleRate);
        dc.set (Biquad::Type::highpass, 12, 0.7071, 0, sampleRate);
        const float wow = p (2) / 100.0f, mix = p (4) / 100.0f, out = dbToGain (p (5)), bs = base();
        for (int i = 0; i < n; ++i)
        {
            w1 += 0.7 / sampleRate; w1 -= std::floor (w1); w2 += 6.3 / sampleRate; w2 -= std::floor (w2);
            const float m = wow * (float) sampleRate * 0.001f * (1.6f * (float) std::sin (2 * pi * w1) + 0.12f * (float) std::sin (2 * pi * w2));
            float* io[2] = { l, r };
            for (int c = 0; c < 2; ++c)
            {
                line[(size_t) c].push (bump.process (hf.process (dc.process (io[c][i], c), c), c));
                dl[(size_t) c].push (dry[(size_t) c][(size_t) i]);
                const float wet = line[(size_t) c].readLagrange (1.0f + bs + m), d = dl[(size_t) c].read (1.0f + bs);
                io[c][i] = out * (d + mix * (wet - d));
            }
        }
    }
private:
    std::array<DelayLine, 2> line, dl;
    Biquad hf, bump, dc;
    double w1 = 0, w2 = 0;
};

class ClipperFx : public OsFx
{
public:
    ClipperFx (te::PluginCreationInfo i) : OsFx (i, clipperDesc()) {}
    AFO_FX_TYPE ("afoFxClipper", clipperDesc)
    std::vector<float> extraMeters() override { return { gr.exchange (0.0f) }; }
protected:
    void prepareFx (double) override { prepareOs(); }
    void resetFx() override { resetOs(); }
    void processFx (float* l, float* r, int n) override
    {
        const float g = dbToGain (p (0)), c = dbToGain (p (1)), knee = 0.6f * p (2) / 100.0f, t = c * (1.0f - knee), mix = p (3) / 100.0f;
        float pk = 0.0f;
        run (l, r, n, [&] (float x)
        {
            x *= g;
            const float a = std::abs (x);
            pk = juce::jmax (pk, a);
            if (a <= t) return x;
            if (knee < 1.0e-4f) return std::copysign (juce::jmin (a, c), x);
            return std::copysign (t + (c - t) * std::tanh ((a - t) / (c - t)), x);
        });
        for (int i = 0; i < n; ++i)
        {
            l[i] = juce::jlimit (-c, c, l[i]); r[i] = juce::jlimit (-c, c, r[i]);
            l[i] = dry[0][(size_t) i] + mix * (l[i] - dry[0][(size_t) i]);
            r[i] = dry[1][(size_t) i] + mix * (r[i] - dry[1][(size_t) i]);
        }
        if (pk > c) gr.store (juce::jmin (gr.load(), gainToDb (c / pk)));
    }
private:
    std::atomic<float> gr { 0.0f };
};

class WaveshaperFx : public OsFx
{
public:
    WaveshaperFx (te::PluginCreationInfo i) : OsFx (i, waveshaperDesc()) {}
    AFO_FX_TYPE ("afoFxWaveshaper", waveshaperDesc)
protected:
    void prepareFx (double sr) override { prepareOs(); dc.set (Biquad::Type::highpass, 10, 0.7071, 0, sr); }
    void resetFx() override { resetOs(); dc.reset(); lp.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        const int c = choice (0);
        const float g = dbToGain (p (1)), mix = p (3) / 100.0f, out = dbToGain (p (4));
        run (l, r, n, [=] (float x)
        {
            x *= g;
            switch (c)
            {
                case 0:  { float y = 0.25f * x + 0.25f; return 4.0f * std::abs (y - std::floor (y) - 0.5f) - 1.0f; }   // plegado triangular (pendiente 1 en el origen)
                case 1:  return std::sin ((float) pi * 0.5f * x);
                case 2:  return x > 0 ? std::tanh (x) : std::tanh (0.4f * x) * 1.2f;
                case 3:  return std::tanh (std::abs (x) * 1.2f);
                default: { const float y = std::tanh (4.0f * x); return juce::jlimit (-0.9f, 0.9f, 1.4f * y + 0.15f * y * y); }
            }
        });
        lp.set (Biquad::Type::lowpass, p (2), 0.7071, 0, sampleRate);
        const bool open = p (2) > 19900.0f;
        for (int i = 0; i < n; ++i)
        {
            float a = dc.process (l[i], 0), b = dc.process (r[i], 1);
            const float fa = lp.process (a, 0), fb = lp.process (b, 1);
            if (! open) { a = fa; b = fb; }
            l[i] = out * (dry[0][(size_t) i] + mix * (a - dry[0][(size_t) i]));
            r[i] = out * (dry[1][(size_t) i] + mix * (b - dry[1][(size_t) i]));
        }
    }
private:
    Biquad dc, lp;
};

class Bitcrusher : public FxBase
{
    AFO_FX (Bitcrusher, "afoFxBitcrusher", bitcrusherDesc)
protected:
    void resetFx() override { ph = 1.0; held = {}; rng.setSeed (30); }
    void processFx (float* l, float* r, int n) override
    {
        const float q = std::pow (2.0f, p (0) - 1.0f), mix = p (3) / 100.0f, out = dbToGain (p (4));
        const double step = juce::jmin (1.0, p (1) / sampleRate);
        for (int i = 0; i < n; ++i)
        {
            ph += step;
            if (ph >= 1.0)
            {
                ph -= std::floor (ph);
                if (p (2) > 0.0f) ph += 0.9 * (p (2) / 100.0) * (rng.nextFloat() - 0.5);
                held = { std::round (l[i] * q) / q, std::round (r[i] * q) / q };
            }
            l[i] = out * (l[i] + mix * (held[0] - l[i]));
            r[i] = out * (r[i] + mix * (held[1] - r[i]));
        }
    }
private:
    double ph = 1.0;
    std::array<float, 2> held {};
    juce::Random rng { 30 };
};

class ExciterFx : public OsFx
{
public:
    ExciterFx (te::PluginCreationInfo i) : OsFx (i, exciterDesc()) {}
    AFO_FX_TYPE ("afoFxExciter", exciterDesc)
protected:
    void prepareFx (double) override { prepareOs(); }
    void resetFx() override { resetOs(); pre.reset(); post.reset(); for (auto& k : keep) k.clear(); }
    void processFx (float* l, float* r, int n) override
    {
        std::array<float, chunk> il {}, ir {};
        std::copy (l, l + n, il.begin()); std::copy (r, r + n, ir.begin());
        pre.set (Biquad::Type::highpass, p (0), 0.7071, 0, sampleRate);
        post.set (Biquad::Type::highpass, p (0), 0.7071, 0, sampleRate);
        const float g = dbToGain (p (2)), am = p (1) / 100.0f;
        const bool even = choice (3) == 1;
        std::array<float, chunk> a {}, b {};
        for (int i = 0; i < n; ++i) { a[(size_t) i] = pre.process (l[i], 0); b[(size_t) i] = pre.process (r[i], 1); }
        run (a.data(), b.data(), n, [=] (float x) { x *= g; const float q = x * x / (1.0f + x * x); return even ? q : x * q; });
        for (int i = 0; i < n; ++i)
        {
            keep[0].push (il[(size_t) i]); keep[1].push (ir[(size_t) i]);
            l[i] = keep[0].read (1.0f + latency) + am * post.process (a[(size_t) i], 0);
            r[i] = keep[1].read (1.0f + latency) + am * post.process (b[(size_t) i], 1);
        }
    }
private:
    Biquad pre, post;
    struct Keep : DelayLine { Keep() { prepare (64); } };
    std::array<Keep, 2> keep;
};

class SubGen : public FxBase
{
    AFO_FX (SubGen, "afoFxSubGen", subgenDesc)
    std::vector<float> extraMeters() override { return { gainToDb (pk.exchange (0.0f)) }; }
protected:
    void resetFx() override { in.reset(); o1.reset(); o2.reset(); env = last = 0.0f; flip = 1.0f; }
    void processFx (float* l, float* r, int n) override
    {
        in.set (Biquad::Type::lowpass, p (0), 0.7071, 0, sampleRate);
        o1.set (Biquad::Type::lowpass, p (2), 0.7071, 0, sampleRate);
        o2.set (Biquad::Type::lowpass, p (2), 0.7071, 0, sampleRate);
        const float gs = dbToGain (p (1)), gd = p (3) <= -59.9f ? 0.0f : dbToGain (p (3)), c = onePole (20.0f, sampleRate);
        float m = 0.0f;
        for (int i = 0; i < n; ++i)
        {
            const float x = in.process (in.process (0.5f * (l[i] + r[i]), 0), 1);
            if (last <= 0.0f && x > 0.0f) flip = -flip;                      // divide la frecuencia entre dos
            last = x;
            env += c * (std::abs (x) * 1.5708f - env);                       // media rectificada → amplitud del seno
            const float s = gs * o2.process (o1.process (flip * env, 0), 0);
            m = juce::jmax (m, std::abs (s));
            l[i] = gd * l[i] + s; r[i] = gd * r[i] + s;
        }
        pk.store (juce::jmax (pk.load(), m));
    }
private:
    Biquad in, o1, o2;
    float env = 0, last = 0, flip = 1;
    std::atomic<float> pk { 0.0f };
};

class AmpFx : public OsFx
{
public:
    AmpFx (te::PluginCreationInfo i) : OsFx (i, ampDesc()) {}
    AFO_FX_TYPE ("afoFxAmp", ampDesc)
protected:
    void prepareFx (double) override { prepareOs(); }
    void resetFx() override { resetOs(); for (auto& b : f) b.reset(); for (auto& k : keep) k.clear(); }
    void processFx (float* l, float* r, int n) override
    {
        const float g = dbToGain (p (0)), mix = p (5) / 100.0f, out = dbToGain (p (6)) * 0.5f;
        f[0].set (Biquad::Type::highpass, 70, 0.7071, 0, sampleRate);
        std::array<float, chunk> il {}, ir {};
        std::copy (l, l + n, il.begin()); std::copy (r, r + n, ir.begin());
        for (int i = 0; i < n; ++i) { l[i] = f[0].process (l[i], 0); r[i] = f[0].process (r[i], 1); }
        run (l, r, n, [=] (float x)
        {
            const float a = std::tanh (g * x + 0.15f) - 0.1489f;              // previo, asimétrico
            return std::tanh (1.6f * a);                                      // etapa de potencia
        });
        f[1].set (Biquad::Type::lowShelf, 120, 0.7071, p (1), sampleRate);
        f[2].set (Biquad::Type::bell, 700, 0.7, p (2), sampleRate);
        f[3].set (Biquad::Type::highShelf, 2800, 0.7071, p (3), sampleRate);
        struct Cab { double hp, bumpHz, bump, presHz, pres, lp; };
        static constexpr Cab cabs[] = { {}, { 95, 160, 2.5, 2600, 4, 4800 }, { 80, 130, 3, 2900, 4.5, 5200 }, { 70, 110, 4, 3200, 4, 5600 }, { 40, 80, 4, 1200, 2, 3500 } };
        const int cab = juce::jlimit (0, 4, choice (4));
        if (cab > 0)
        {
            const auto& k = cabs[cab];
            f[4].set (Biquad::Type::highpass, k.hp, 0.9, 0, sampleRate); f[5].set (Biquad::Type::bell, k.bumpHz, 1.2, k.bump, sampleRate);
            f[6].set (Biquad::Type::bell, k.presHz, 1.1, k.pres, sampleRate); f[7].set (Biquad::Type::lowpass, k.lp, 0.8, 0, sampleRate); f[8].set (Biquad::Type::lowpass, k.lp * 1.15, 0.6, 0, sampleRate);
        }
        const int last = cab > 0 ? 8 : 3;
        for (int i = 0; i < n; ++i)
        {
            float a = l[i], b = r[i];
            for (int k = 1; k <= last; ++k) { a = f[(size_t) k].process (a, 0); b = f[(size_t) k].process (b, 1); }
            keep[0].push (il[(size_t) i]); keep[1].push (ir[(size_t) i]);
            const float da = keep[0].read (1.0f + latency), db = keep[1].read (1.0f + latency);
            l[i] = out * 2.0f * da * (1.0f - mix) + out * a * mix;
            r[i] = out * 2.0f * db * (1.0f - mix) + out * b * mix;
        }
    }
private:
    std::array<Biquad, 9> f;
    struct Keep : DelayLine { Keep() { prepare (64); } };
    std::array<Keep, 2> keep;
};

class LofiFx : public FxBase
{
    AFO_FX (LofiFx, "afoFxLofi", lofiDesc)
    double getLatencySeconds() override { return base() / sampleRate; }
protected:
    float base() const { return (float) std::round (0.004 * sampleRate); }
    void prepareFx (double sr) override { for (auto& d : line) d.prepare ((int) (0.02 * sr)); resetFx(); }
    void resetFx() override { for (auto& d : line) d.clear(); hp.reset(); lp.reset(); nz.reset(); w1 = w2 = 0; crack = {}; rng.setSeed (34); }
    void processFx (float* l, float* r, int n) override
    {
        hp.set (Biquad::Type::highpass, p (0), 0.7071, 0, sampleRate);
        lp.set (Biquad::Type::lowpass, p (1), 0.7071, 0, sampleRate);
        nz.set (Biquad::Type::bandpass, 3500, 0.4, 0, sampleRate);
        const float wow = p (2) / 100.0f, hiss = p (3) <= -89.5f ? 0.0f : dbToGain (p (3)) * 2.0f, cr = p (4) / 100.0f, q = std::pow (2.0f, p (5) - 1.0f), mix = p (6) / 100.0f, bs = base();
        float* io[2] = { l, r };
        for (int i = 0; i < n; ++i)
        {
            w1 += 0.55 / sampleRate; w1 -= std::floor (w1); w2 += 5.1 / sampleRate; w2 -= std::floor (w2);
            const float m = wow * (float) sampleRate * 0.001f * (2.4f * (float) std::sin (2 * pi * w1) + 0.15f * (float) std::sin (2 * pi * w2));
            if (cr > 0.0f && rng.nextFloat() < cr * 18.0f / (float) sampleRate) crack[(size_t) rng.nextInt (2)] = (0.02f + 0.1f * rng.nextFloat()) * (rng.nextBool() ? 1.0f : -1.0f);
            for (int c = 0; c < 2; ++c)
            {
                line[(size_t) c].push (io[c][i]);
                const float dry = line[(size_t) c].read (1.0f + bs);
                float y = line[(size_t) c].readLagrange (1.0f + bs + m);
                if (hiss > 0.0f) y += hiss * nz.process (2.0f * rng.nextFloat() - 1.0f, c);
                y += crack[(size_t) c]; crack[(size_t) c] *= 0.82f;
                y = lp.process (hp.process (y, c), c);
                y = std::round (y * q) / q;
                io[c][i] = dry + mix * (y - dry);
            }
        }
    }
private:
    std::array<DelayLine, 2> line;
    Biquad hp, lp, nz;
    double w1 = 0, w2 = 0;
    std::array<float, 2> crack {};
    juce::Random rng { 34 };
};

//==============================================================================
// Espacios y ecos
class GatedVerb : public FxBase
{
    AFO_FX (GatedVerb, "afoFxGatedVerb", gatedverbDesc)
    double getTailLength() const override { return 4.0; }
protected:
    void prepareFx (double sr) override { fdn.prepare (sr); rev[0].prepare (sr, 1.6); rev[1].prepare (sr, 1.6); resetFx(); }
    void resetFx() override { fdn.reset(); rev[0].reset(); rev[1].reset(); hold = 0; gate = 0.0f; }
    void processFx (float* l, float* r, int n) override
    {
        const bool reverse = choice (0) == 1;
        const double len = p (1) * 0.001 * sampleRate;
        fdn.set (p (2) / 100.0f, 1.4f, p (3), 0.9f);
        const float thr = dbToGain (p (4)), mix = p (5) / 100.0f, up = onePole (1.0f, sampleRate), down = onePole (12.0f, sampleRate);
        for (int i = 0; i < n; ++i)
        {
            float a, b;
            fdn.process (0.5f * (l[i] + r[i]), a, b);
            if (reverse) { a = rev[0].process (a, len); b = rev[1].process (b, len); }
            else
            {
                if (juce::jmax (std::abs (l[i]), std::abs (r[i])) > thr) hold = (int) len; else if (hold > 0) --hold;
                const float t = hold > 0 ? 1.0f : 0.0f;
                gate += (t > gate ? up : down) * (t - gate);
                a *= gate; b *= gate;
            }
            l[i] += mix * (a - l[i]); r[i] += mix * (b - r[i]);
        }
    }
private:
    Fdn fdn;
    std::array<Reverser, 2> rev;
    int hold = 0;
    float gate = 0;
};

class TapeEcho : public FxBase
{
    AFO_FX (TapeEcho, "afoFxTapeEcho", tapeechoDesc)
    double getTailLength() const override { return 12.0; }
    std::vector<float> extraMeters() override { return { (float) (d * 1000.0 / sampleRate) }; }
protected:
    void prepareFx (double sr) override { for (auto& x : line) x.prepare ((int) (6.2 * sr)); d = DelayFx::echoSeconds (juce::roundToInt (target (1)), target (0), bpm.load()) * sr; resetFx(); }
    void resetFx() override { for (auto& x : line) x.clear(); lp.reset(); hp.reset(); w1 = w2 = 0; }
    void processFx (float* l, float* r, int n) override
    {
        const double want = juce::jlimit (4.0, 6.0 * sampleRate, DelayFx::echoSeconds (choice (1), p (0), bpm.load()) * sampleRate);
        const float fb = p (2) / 100.0f, dr = 1.0f + 4.0f * p (3) / 100.0f, wow = p (4) / 100.0f, mix = p (6) / 100.0f;
        lp.set (Biquad::Type::lowpass, p (5), 0.6, 0, sampleRate);
        hp.set (Biquad::Type::highpass, 80, 0.7071, 0, sampleRate);
        const double glide = 1.0 - std::exp (-1.0 / (0.12 * sampleRate));
        float* io[2] = { l, r };
        for (int i = 0; i < n; ++i)
        {
            d += glide * (want - d);
            w1 += 0.6 / sampleRate; w1 -= std::floor (w1); w2 += 5.3 / sampleRate; w2 -= std::floor (w2);
            const double m = juce::jmax (4.0, d * (1.0 + wow * (0.004 * std::sin (2 * pi * w1) + 0.0004 * std::sin (2 * pi * w2))));
            for (int c = 0; c < 2; ++c)
            {
                const float e = hp.process (lp.process (line[(size_t) c].readLagrange ((float) m), c), c);
                line[(size_t) c].push (std::tanh (dr * (io[c][i] + fb * e)) / dr);
                io[c][i] = io[c][i] * (1.0f - mix) + e * mix;
            }
        }
    }
private:
    std::array<DelayLine, 2> line;
    Biquad lp, hp;
    double d = 1000, w1 = 0, w2 = 0;
};

class PitchDelay : public FxBase
{
    AFO_FX (PitchDelay, "afoFxPitchDelay", pitchdelayDesc)
    double getTailLength() const override { return 12.0; }
protected:
    void prepareFx (double sr) override { for (auto& x : line) x.prepare ((int) (6.2 * sr)); for (auto& s : sh) s.prepare (sr); d = DelayFx::echoSeconds (juce::roundToInt (target (1)), target (0), bpm.load()) * sr; resetFx(); }
    void resetFx() override { for (auto& x : line) x.clear(); for (auto& s : sh) s.reset(); lp.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        const double half = 0.5 * sh[0].win;                                  // el desplazador añade media ventana: se descuenta
        const double want = juce::jlimit (4.0, 6.0 * sampleRate, DelayFx::echoSeconds (choice (1), p (0), bpm.load()) * sampleRate - half);
        const float ratio = std::pow (2.0f, p (2) / 12.0f), fb = p (3) / 100.0f, mix = p (5) / 100.0f;
        lp.set (Biquad::Type::lowpass, p (4), 0.7071, 0, sampleRate);
        const double glide = 1.0 - std::exp (-1.0 / (0.05 * sampleRate));
        float* io[2] = { l, r };
        for (int i = 0; i < n; ++i)
        {
            d += glide * (want - d);
            for (int c = 0; c < 2; ++c)
            {
                const float e = lp.process (sh[(size_t) c].process (line[(size_t) c].read ((float) d), ratio), c);
                line[(size_t) c].push (std::tanh (io[c][i] + fb * e));
                io[c][i] = io[c][i] * (1.0f - mix) + e * mix;
            }
        }
    }
private:
    std::array<DelayLine, 2> line;
    std::array<GrainShifter, 2> sh;
    Biquad lp;
    double d = 1000;
};

class DiffDelay : public FxBase
{
    AFO_FX (DiffDelay, "afoFxDiffDelay", diffdelayDesc)
    double getTailLength() const override { return 12.0; }
protected:
    void prepareFx (double sr) override { for (auto& x : line) x.prepare ((int) (6.2 * sr)); for (auto& c : ap) for (auto& a : c) a.prepare ((int) (0.12 * sr)); d = DelayFx::echoSeconds (juce::roundToInt (target (1)), target (0), bpm.load()) * sr; resetFx(); }
    void resetFx() override { for (auto& x : line) x.clear(); for (auto& c : ap) for (auto& a : c) a.clear(); lp.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        static constexpr float ms[2][4] = { { 13.7f, 23.1f, 41.9f, 67.3f }, { 15.1f, 27.7f, 37.3f, 71.9f } };
        const double want = juce::jlimit (4.0, 6.0 * sampleRate, DelayFx::echoSeconds (choice (1), p (0), bpm.load()) * sampleRate);
        const float g = 0.7f * p (2) / 100.0f, fb = p (3) / 100.0f, mix = p (5) / 100.0f;
        lp.set (Biquad::Type::lowpass, p (4), 0.7071, 0, sampleRate);
        const double glide = 1.0 - std::exp (-1.0 / (0.05 * sampleRate));
        float* io[2] = { l, r };
        for (int i = 0; i < n; ++i)
        {
            d += glide * (want - d);
            for (int c = 0; c < 2; ++c)
            {
                float e = line[(size_t) c].read ((float) d);
                if (g > 0.001f)
                    for (int k = 0; k < 4; ++k)
                    {
                        auto& a = ap[(size_t) c][(size_t) k];
                        const float y = a.read (ms[c][k] * 0.001f * (float) sampleRate), v = e + g * y;
                        a.push (v); e = y - g * v;
                    }
                e = lp.process (e, c);
                line[(size_t) c].push (std::tanh (io[c][i] + fb * e));
                io[c][i] = io[c][i] * (1.0f - mix) + e * mix;
            }
        }
    }
private:
    std::array<DelayLine, 2> line;
    std::array<std::array<DelayLine, 4>, 2> ap;
    Biquad lp;
    double d = 1000;
};

class RevDelay : public FxBase
{
    AFO_FX (RevDelay, "afoFxRevDelay", revdelayDesc)
    double getTailLength() const override { return 12.0; }
protected:
    void prepareFx (double sr) override { for (auto& x : rev) x.prepare (sr, 3.1); resetFx(); }
    void resetFx() override { for (auto& x : rev) x.reset(); fbk = {}; }
    void processFx (float* l, float* r, int n) override
    {
        const double len = juce::jlimit (0.05, 3.0, DelayFx::echoSeconds (choice (1), p (0), bpm.load())) * sampleRate;
        const float fb = p (2) / 100.0f, mix = p (3) / 100.0f;
        float* io[2] = { l, r };
        for (int i = 0; i < n; ++i)
            for (int c = 0; c < 2; ++c)
            {
                fbk[(size_t) c] = rev[(size_t) c].process (std::tanh (io[c][i] + fb * fbk[(size_t) c]), len);
                io[c][i] = io[c][i] * (1.0f - mix) + fbk[(size_t) c] * mix;
            }
    }
private:
    std::array<Reverser, 2> rev;
    std::array<float, 2> fbk {};
};

//==============================================================================
// Modulación
class ChorusFx : public FxBase
{
    AFO_FX (ChorusFx, "afoFxChorus", chorusDesc)
protected:
    void prepareFx (double sr) override { line.prepare ((int) (0.06 * sr)); resetFx(); }
    void resetFx() override { line.clear(); lfo = 0; }
    void processFx (float* l, float* r, int n) override
    {
        const int v = choice (0) == 1 ? 6 : 2;
        const float ms = (float) sampleRate * 0.001f, dep = p (2) / 100.0f * 6.0f * ms, width = p (3) / 100.0f, mix = p (4) / 100.0f, norm = v == 6 ? 0.45f : 1.0f;
        for (int i = 0; i < n; ++i)
        {
            lfo += p (1) / sampleRate; lfo -= std::floor (lfo);
            line.push (0.5f * (l[i] + r[i]));
            float a = 0, b = 0;
            for (int k = 0; k < v; ++k)
            {
                const double q = lfo * (1.0 + 0.13 * (k / 2)) + (double) k / v;
                const float y = norm * line.readLagrange ((9.0f + 2.1f * (float) (k / 2)) * ms + dep * (float) std::sin (2 * pi * q));
                const float pan = 0.5f + 0.5f * width * (k % 2 == 0 ? -1.0f : 1.0f);
                a += y * (1.0f - pan); b += y * pan;
            }
            l[i] += mix * (a - l[i]); r[i] += mix * (b - r[i]);
        }
    }
private:
    DelayLine line;
    double lfo = 0;
};

class FlangerFx : public FxBase
{
    AFO_FX (FlangerFx, "afoFxFlanger", flangerDesc)
protected:
    void prepareFx (double sr) override { for (auto& d : line) d.prepare ((int) (0.04 * sr)); resetFx(); }
    void resetFx() override { for (auto& d : line) d.clear(); lfo.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        const float ms = (float) sampleRate * 0.001f, dep = 0.95f * p (3) / 100.0f, fb = p (4) / 100.0f, mix = p (5) / 100.0f;
        float* io[2] = { l, r };
        for (int i = 0; i < n; ++i)
        {
            const double q = lfo.next (choice (1), p (0), songPos + i / sampleRate, bpm.load(), sampleRate);
            for (int c = 0; c < 2; ++c)
            {
                const float m = 1.0f + dep * (float) std::sin (2 * pi * (q + 0.25 * c));
                const float y = line[(size_t) c].readLagrange (juce::jmax (2.0f, p (2) * ms * m));
                line[(size_t) c].push (std::tanh (io[c][i] + fb * y));
                io[c][i] = (1.0f - mix) * io[c][i] + mix * y;
            }
        }
    }
private:
    std::array<DelayLine, 2> line;
    Lfo lfo;
};

class PhaserFx : public FxBase
{
    AFO_FX (PhaserFx, "afoFxPhaser", phaserDesc)
protected:
    void resetFx() override { for (auto& c : z) c.fill (0.0f); last = {}; lfo.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        static constexpr int st[] = { 4, 6, 8, 12 };
        const int N = st[juce::jlimit (0, 3, choice (0))];
        const float dep = p (4) / 100.0f * 2.0f, fb = p (5) / 100.0f * 0.95f, mix = p (6) / 100.0f;
        float* io[2] = { l, r };
        for (int i = 0; i < n; ++i)
        {
            const double q = lfo.next (choice (2), p (1), songPos + i / sampleRate, bpm.load(), sampleRate);
            for (int c = 0; c < 2; ++c)
            {
                const float f = juce::jlimit (30.0f, 0.45f * (float) sampleRate, p (3) * (float) std::exp2 (dep * std::sin (2 * pi * (q + 0.1 * c))));
                const float t = std::tan ((float) pi * f / (float) sampleRate), a = (t - 1.0f) / (t + 1.0f);
                float x = io[c][i] + fb * std::tanh (last[(size_t) c]);
                for (int k = 0; k < N; ++k)
                {
                    const float y = a * x + z[(size_t) c][(size_t) k];
                    z[(size_t) c][(size_t) k] = x - a * y; x = y;
                }
                last[(size_t) c] = x;
                io[c][i] += mix * (x - io[c][i]);
            }
        }
    }
private:
    std::array<std::array<float, 12>, 2> z {};
    std::array<float, 2> last {};
    Lfo lfo;
};

class TremoloFx : public FxBase
{
    AFO_FX (TremoloFx, "afoFxTremolo", tremoloDesc)
protected:
    void resetFx() override { lfo.reset(); g = { 1, 1 }; }
    void processFx (float* l, float* r, int n) override
    {
        const bool pan = choice (0) == 1;
        const int sh = choice (4);
        const float dep = p (3) / 100.0f, c = onePole (1.5f, sampleRate);
        for (int i = 0; i < n; ++i)
        {
            const double q = lfo.next (choice (2), p (1), songPos + i / sampleRate, bpm.load(), sampleRate);
            const float v = sh == 0 ? (float) std::cos (2 * pi * q) : sh == 1 ? (float) (4.0 * std::abs (q - 0.5) - 1.0) : (q < 0.5 ? 1.0f : -1.0f);
            const float a = 1.0f - dep * 0.5f * (1.0f - v), b = pan ? 1.0f - dep * 0.5f * (1.0f + v) : a;
            g[0] += c * (a - g[0]); g[1] += c * (b - g[1]);
            l[i] *= g[0]; r[i] *= g[1];
        }
    }
private:
    Lfo lfo;
    std::array<float, 2> g { 1, 1 };
};

class RotaryFx : public FxBase
{
    AFO_FX (RotaryFx, "afoFxRotary", rotaryDesc)
    std::vector<float> extraMeters() override { return { (float) (choice (0) == 1 ? target (2) : hz) }; }
protected:
    void prepareFx (double sr) override { hi.prepare ((int) (0.03 * sr)); lo.prepare ((int) (0.03 * sr)); for (auto& d : vib) d.prepare ((int) (0.03 * sr)); hz = choice (1) == 1 ? 6.6 : 0.8; resetFx(); }
    void resetFx() override { hi.clear(); lo.clear(); for (auto& d : vib) d.clear(); lp.reset(); hp.reset(); a1 = a2 = v = 0; }
    void processFx (float* l, float* r, int n) override
    {
        const float ms = (float) sampleRate * 0.001f, dep = p (3) / 100.0f, mix = p (4) / 100.0f;
        if (choice (0) == 1)                                                 // vibrato: solo tono
        {
            float* io[2] = { l, r };
            for (int i = 0; i < n; ++i)
            {
                v += p (2) / sampleRate; v -= std::floor (v);
                const float d = 5.0f * ms + 2.0f * ms * dep * (float) std::sin (2 * pi * v);
                for (int c = 0; c < 2; ++c)
                {
                    vib[(size_t) c].push (io[c][i]);
                    io[c][i] += mix * (vib[(size_t) c].readLagrange (d) - io[c][i]);
                }
            }
            return;
        }
        for (auto* f : { &lp }) f->set (Biquad::Type::lowpass, 800, 0.7071, 0, sampleRate);
        hp.set (Biquad::Type::highpass, 800, 0.7071, 0, sampleRate);
        const double want = choice (1) == 1 ? 6.6 : 0.8, inert = 1.0 - std::exp (-1.0 / (0.9 * sampleRate));
        for (int i = 0; i < n; ++i)
        {
            hz += inert * (want - hz);                                       // el rotor acelera y frena
            a1 += hz / sampleRate; a1 -= std::floor (a1); a2 += 0.86 * hz / sampleRate; a2 -= std::floor (a2);
            const float m = 0.5f * (l[i] + r[i]);
            hi.push (hp.process (hp.process (m, 0), 1)); lo.push (lp.process (lp.process (m, 0), 1));
            float out[2];
            for (int c = 0; c < 2; ++c)
            {
                const double s = c == 0 ? 0.0 : 0.5;                         // dos micrófonos enfrentados
                const float h = (float) std::cos (2 * pi * (a1 + s)), b = (float) std::cos (2 * pi * (a2 + s));
                out[c] = hi.readLagrange (3.0f * ms + 0.7f * ms * dep * h) * (1.0f + 0.5f * dep * h) + lo.readLagrange (3.0f * ms + 0.3f * ms * dep * b) * (1.0f + 0.25f * dep * b);
            }
            l[i] += mix * (out[0] - l[i]); r[i] += mix * (out[1] - r[i]);
        }
    }
private:
    DelayLine hi, lo;
    std::array<DelayLine, 2> vib;
    Biquad lp, hp;
    double hz = 0.8, a1 = 0, a2 = 0, v = 0;
};

class FreqShift : public FxBase
{
    AFO_FX (FreqShift, "afoFxFreqShift", freqshiftDesc)
protected:
    void resetFx() override { for (auto& c : h) c = {}; ph = 0; last = {}; }
    void processFx (float* l, float* r, int n) override
    {
        const bool ring = choice (0) == 1;
        const float fb = p (2) / 100.0f, mix = p (3) / 100.0f;
        float* io[2] = { l, r };
        for (int i = 0; i < n; ++i)
        {
            ph += p (1) / sampleRate; ph -= std::floor (ph);
            const float c0 = (float) std::cos (2 * pi * ph), s0 = (float) std::sin (2 * pi * ph);
            for (int c = 0; c < 2; ++c)
            {
                const float x = io[c][i] + fb * std::tanh (last[(size_t) c]);
                float y;
                if (ring) y = x * s0;
                else { float re, im; h[(size_t) c].process (x, re, im); y = re * c0 + im * s0; }
                last[(size_t) c] = y;
                io[c][i] += mix * (y - io[c][i]);
            }
        }
    }
private:
    // Par de pasatodos en cuadratura (Niemitalo): 90° de 20 Hz a casi Nyquist
    struct Hilbert
    {
        double xa[4][2] {}, ya[4][2] {}, xb[4][2] {}, yb[4][2] {}, hold = 0;
        void process (float in, float& re, float& im) noexcept
        {
            static constexpr double A[] = { 0.6923878, 0.9360654322959, 0.9882295226860, 0.9987488452737 }, Bc[] = { 0.4021921162426, 0.8561710882420, 0.9722909545651, 0.9952884791278 };
            auto chain = [] (double x, const double* k, double (*xs)[2], double (*ys)[2])
            {
                for (int i = 0; i < 4; ++i)
                {
                    const double y = k[i] * k[i] * (x + ys[i][1]) - xs[i][1];
                    xs[i][1] = xs[i][0]; xs[i][0] = x; ys[i][1] = ys[i][0]; ys[i][0] = y; x = y;
                }
                return x;
            };
            const double a = chain (in, A, xa, ya), b = chain (in, Bc, xb, yb);
            re = (float) hold; im = (float) b; hold = a;
        }
    };
    std::array<Hilbert, 2> h;
    double ph = 0;
    std::array<float, 2> last {};
};

class VocoderFx : public FxBase
{
    AFO_FX (VocoderFx, "afoFxVocoder", vocoderDesc)
    static constexpr int NB = 16;
protected:
    void prepareFx (double sr) override { tr.prepare (sr); resetFx(); }
    void resetFx() override { for (auto& b : an) b.reset(); for (auto& b : sy) b.reset(); env.fill (0.0f); hp.reset(); tr.reset(); ph = 0; note = -1; rng.setSeed (53); }
    void processFx (float* l, float* r, int n) override
    {
        const int car = choice (0);
        const float want = choice (1) == 1 && tr.midi > 0 ? tr.midi : p (2);
        if (note < 0) note = want;
        const float fm = std::pow (2.0f, p (3) / 12.0f), sib = p (4) / 100.0f, mix = p (5) / 100.0f;
        for (int b = 0; b < NB; ++b)
        {
            const double f = 110.0 * std::pow (7500.0 / 110.0, b / (double) (NB - 1));
            an[(size_t) b].set (Biquad::Type::bandpass, f, 4.5, 0, sampleRate);
            sy[(size_t) b].set (Biquad::Type::bandpass, juce::jmin (0.45 * sampleRate, f * fm), 4.5, 0, sampleRate);
        }
        hp.set (Biquad::Type::highpass, 6000, 0.7071, 0, sampleRate);
        const float up = onePole (3.0f, sampleRate), down = onePole (25.0f, sampleRate), gl = onePole (15.0f, sampleRate);
        for (int i = 0; i < n; ++i)
        {
            const float m = 0.5f * (l[i] + r[i]);
            tr.push (m, 60.0f, 1000.0f);
            note += gl * (want - note);
            const double dt = 440.0 * std::exp2 ((note - 69.0) / 12.0) / sampleRate;
            ph += dt; ph -= std::floor (ph);
            float c;
            if (car == 2) c = 0.7f * (2.0f * rng.nextFloat() - 1.0f);
            else
            {
                auto blep = [dt] (double t) { if (t < dt) { t /= dt; return t + t - t * t - 1.0; } if (t > 1.0 - dt) { t = (t - 1.0) / dt; return t * t + t + t + 1.0; } return 0.0; };
                double s = 2.0 * ph - 1.0 - blep (ph);
                if (car == 1) { double q = ph + 0.75; q -= std::floor (q); s -= 2.0 * q - 1.0 - blep (q); s *= 0.7; }
                c = (float) s;
            }
            float y = 0.0f;
            for (size_t b = 0; b < NB; ++b)
            {
                const float e = std::abs (an[b].process (m, 0));
                env[b] += (e > env[b] ? up : down) * (e - env[b]);
                y += sy[b].process (c, 0) * env[b];
            }
            y = 9.0f * y + sib * hp.process (m, 0);
            l[i] += mix * (y - l[i]); r[i] += mix * (y - r[i]);
        }
    }
private:
    std::array<Biquad, NB> an, sy;
    std::array<float, NB> env {};
    Biquad hp;
    PitchTracker tr;
    double ph = 0;
    float note = -1;
    juce::Random rng { 53 };
};

class ResonatorFx : public FxBase
{
    AFO_FX (ResonatorFx, "afoFxResonator", resonatorDesc)
    double getTailLength() const override { return 10.0; }
protected:
    void prepareFx (double sr) override { for (auto& d : line) d.prepare ((int) (sr / 25.0)); resetFx(); }
    void resetFx() override { for (auto& d : line) d.clear(); lp = {}; }
    void processFx (float* l, float* r, int n) override
    {
        static constexpr float iv[5][4] = { { 0, 0.06f, 12, 12.06f }, { 0, 7, 12, 19 }, { 0, 4, 7, 12 }, { 0, 3, 7, 12 }, { 0, 4, 7, 10 } };
        const int ch = juce::jlimit (0, 4, choice (1));
        const float c = 1.0f - (float) std::exp (-2 * pi * p (3) / sampleRate), mix = p (4) / 100.0f;
        std::array<float, 4> d, g;
        for (size_t k = 0; k < 4; ++k)
        {
            const float f = 440.0f * std::pow (2.0f, (p (0) + iv[ch][k] - 69.0f) / 12.0f);
            d[k] = juce::jmax (3.0f, (float) sampleRate / f - (1.0f - c) / c);      // se descuenta el retardo del filtro del lazo
            g[k] = std::pow (10.0f, -3.0f / (f * p (2)));
        }
        for (int i = 0; i < n; ++i)
        {
            const float x = 0.5f * (l[i] + r[i]);
            float a = 0, b = 0;
            for (size_t k = 0; k < 4; ++k)
            {
                lp[k] += c * (line[k].readLagrange (d[k]) - lp[k]);
                const float y = lp[k] * g[k];
                line[k].push (x * (1.0f - g[k]) * 4.0f + y);
                a += y * (k % 2 ? 0.4f : 0.8f); b += y * (k % 2 ? 0.8f : 0.4f);
            }
            l[i] += mix * (a - l[i]); r[i] += mix * (b - r[i]);
        }
    }
private:
    std::array<DelayLine, 4> line;
    std::array<float, 4> lp {};
};

//==============================================================================
// Ritmo, filtros, tiempo
class BeatRepeat : public FxBase
{
    AFO_FX (BeatRepeat, "afoFxBeatRepeat", glitchDesc)
    std::vector<float> extraMeters() override { return { on.load() ? 1.0f : 0.0f }; }
protected:
    void prepareFx (double sr) override { for (auto& d : line) d.prepare ((int) (13.0 * sr)); resetFx(); }
    void resetFx() override { for (auto& d : line) d.clear(); }
    void processFx (float* l, float* r, int n) override
    {
        static constexpr double every[] = { 2, 4, 8, 16 }, dur[] = { 1, 2, 4 }, grid[] = { 1, 0.5, 0.25, 0.125, 1.0 / 3.0 };
        const double spb = 60.0 / juce::jmax (20.0f, bpm.load()), E = every[juce::jlimit (0, 3, choice (0))], D = juce::jmin (E, dur[juce::jlimit (0, 2, choice (1))]);
        const double G = grid[juce::jlimit (0, 4, choice (2))] * spb * sampleRate;
        const float mix = p (5) / 100.0f;
        float* io[2] = { l, r };
        bool active = false;
        for (int i = 0; i < n; ++i)
        {
            const double beat = (songPos + i / sampleRate) / spb + 1.0e-9, turn = std::floor (beat / E);
            const double t = (beat - turn * E - (E - D)) * spb * sampleRate;        // muestras desde que empezó la repetición
            uint32_t h = (uint32_t) (int64_t) turn * 2654435761u; h ^= h >> 15;
            const bool hit = (float) (h % 100u) < p (3);
            const int k = t >= 0 ? (int) (t / G) : 0;
            const double in = t - k * G;
            const float fade = (float) juce::jlimit (0.0, 1.0, juce::jmin (in, G - in) / (0.0015 * sampleRate));
            for (int c = 0; c < 2; ++c)
            {
                line[(size_t) c].push (io[c][i]);
                if (hit && t >= 0 && k > 0)
                {
                    const float y = line[(size_t) c].read (1.0f + (float) std::round (k * G)) * fade * dbToGain (p (4) * (float) k);
                    io[c][i] += mix * (y - io[c][i]);
                    active = true;
                }
            }
        }
        on.store (active);
    }
private:
    std::array<DelayLine, 2> line;
    std::atomic<bool> on { false };
};

class FilterMotion : public FxBase
{
    AFO_FX (FilterMotion, "afoFxFilterMotion", filtermotionDesc)
    std::vector<float> extraMeters() override { return { cut.load() }; }
protected:
    void resetFx() override { for (auto& f : s) f.reset(); env = 0; lfo.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        const int type = choice (0);
        const float k = 1.0f / (0.707f + 11.0f * p (2) * p (2) / 10000.0f), mix = p (7) / 100.0f;
        const float up = onePole (3.0f, sampleRate), down = onePole (150.0f, sampleRate);
        float f = p (1);
        for (int i = 0; i < n; ++i)
        {
            const double q = lfo.next (choice (4), p (3), songPos + i / sampleRate, bpm.load(), sampleRate);
            const float x = juce::jmax (std::abs (l[i]), std::abs (r[i]));
            env += (x > env ? up : down) * (x - env);
            const float oct = 4.0f * p (5) / 100.0f * (float) std::sin (2 * pi * q) + 6.0f * p (6) / 100.0f * juce::jmin (1.0f, 2.0f * env);
            f = juce::jlimit (20.0f, 0.45f * (float) sampleRate, p (1) * std::exp2 (oct));
            const float g = std::tan ((float) pi * f / (float) sampleRate);
            float* io[2] = { l, r };
            for (int c = 0; c < 2; ++c)
            {
                auto& v = s[(size_t) c];
                v.process (io[c][i], g, k);
                const float y = type == 0 ? v.lp : type == 1 ? v.bp * k : v.hp;
                io[c][i] += mix * (y - io[c][i]);
            }
        }
        cut.store (f);
    }
private:
    std::array<Svf, 2> s;
    Lfo lfo;
    float env = 0;
    std::atomic<float> cut { 0.0f };
};

class TapeStop : public FxBase
{
    AFO_FX (TapeStop, "afoFxTapeStop", tapestopDesc)
    std::vector<float> extraMeters() override { return { 100.0f * spd.load() }; }
protected:
    void prepareFx (double sr) override { for (auto& d : line) d.prepare ((int) (5.0 * sr)); resetFx(); }
    void resetFx() override { for (auto& d : line) d.clear(); speed = 1.0; lag = 2.0; wet = 0.0f; }
    void processFx (float* l, float* r, int n) override
    {
        const bool stop = choice (0) == 1;
        const double dn = 1.0 / (p (1) * 0.001 * sampleRate);
        const float up = 1.0f / (p (2) * 0.001f * (float) sampleRate), in = 1.0f / (0.002f * (float) sampleRate);
        float* io[2] = { l, r };
        for (int i = 0; i < n; ++i)
        {
            if (stop)
            {
                if (wet <= 0.0f) { speed = 1.0; lag = 2.0; }
                wet = juce::jmin (1.0f, wet + in);
                speed = juce::jmax (0.0, speed - dn);
                lag += 1.0 - speed;
            }
            else if (wet > 0.0f) { wet = juce::jmax (0.0f, wet - up); lag += 1.0 - speed; if (wet <= 0.0f) speed = 1.0; }
            const float fade = (float) juce::jmin (1.0, speed * 12.0);               // parada del todo: silencio
            for (int c = 0; c < 2; ++c)
            {
                line[(size_t) c].push (io[c][i]);
                if (wet > 0.0f) io[c][i] += wet * (line[(size_t) c].readLagrange ((float) lag) * fade - io[c][i]);
            }
        }
        spd.store ((float) speed);
    }
private:
    std::array<DelayLine, 2> line;
    double speed = 1, lag = 2;
    float wet = 0;
    std::atomic<float> spd { 1.0f };
};

//==============================================================================
// Voz
class VocalRepair : public FxBase
{
    AFO_FX (VocalRepair, "afoFxVocalRepair", vocalrepairDesc)
    static constexpr int L = 96, R = 10;
    double getLatencySeconds() override { return L / sampleRate; }
    std::vector<float> extraMeters() override { return { (float) clicks.exchange (0), red.load() }; }
protected:
    void prepareFx (double) override { resetFx(); }
    void resetFx() override { for (auto& c : ch) c = {}; hp.reset(); e = eh = 0; g = 0; pos = 0; }
    void processFx (float* l, float* r, int n) override
    {
        const float sens = p (0) / 100.0f, k = 60.0f - 50.0f * sens;
        hp.set (Biquad::Type::highpass, 3000, 0.7071, 0, sampleRate);
        const float cs = onePole (4.0f, sampleRate), cb = onePole (20.0f, sampleRate), ca = onePole (30.0f, sampleRate), cr = onePole (60.0f, sampleRate);
        float* io[2] = { l, r };
        for (int i = 0; i < n; ++i)
        {
            for (int c = 0; c < 2; ++c)
            {
                auto& s = ch[(size_t) c];
                const float x = io[c][i];
                s.buf[(size_t) (pos & 255)] = x;
                const float d2 = std::abs (x - 2.0f * s.x1 + s.x2);               // salto brusco frente a lo normal de los últimos ms
                s.x2 = s.x1; s.x1 = x;
                if (sens > 0.0f && d2 > 0.02f && d2 > k * s.ref && s.pend == 0) { s.pend = 2 * R; clicks.fetch_add (1); }
                s.ref += cs * (juce::jmin (d2, 4.0f * s.ref + 0.0005f) - s.ref);
                if (s.pend > 0 && --s.pend == 0)                                  // ya llegó lo de después: se une por encima del chasquido
                {
                    const int a = pos - 3 * R, b = pos - 1;
                    const float va = s.buf[(size_t) (a & 255)], vb = s.buf[(size_t) (b & 255)];
                    for (int q = a + 1; q < b; ++q) { const float t = (float) (q - a) / (float) (b - a); s.buf[(size_t) (q & 255)] = va + t * t * (3 - 2 * t) * (vb - va); }
                }
                io[c][i] = s.buf[(size_t) ((pos - L) & 255)];
            }
            ++pos;
            const float m = 0.5f * (l[i] + r[i]), h = hp.process (m, 0);
            e += cb * (m * m - e); eh += cb * (h * h - eh);
            const float lv = 10.0f * std::log10 (e + 1.0e-10f);
            const bool breath = lv < p (2) && lv > -75.0f && eh > 0.18f * e;       // flojo y con mucho aire
            const float want = breath ? p (1) : 0.0f;
            g += (want < g ? ca : cr) * (want - g);
            const float q = dbToGain (g);
            l[i] *= q; r[i] *= q;
        }
        red.store (g);
    }
private:
    struct Chan { std::array<float, 256> buf {}; float x1 = 0, x2 = 0, ref = 0.001f; int pend = 0; };
    std::array<Chan, 2> ch;
    Biquad hp;
    float e = 0, eh = 0, g = 0;
    int pos = 0;
    std::atomic<int> clicks { 0 };
    std::atomic<float> red { 0.0f };
};

class VocalStudio : public FxBase
{
    AFO_FX (VocalStudio, "afoFxVocalStudio", vocalstudioDesc)
    double getTailLength() const override { return 3.0; }
    std::vector<float> extraMeters() override { return { gr.exchange (0.0f), es.exchange (0.0f) }; }
protected:
    void prepareFx (double sr) override { comp.prepare (sr); fdn.prepare (sr); fdn.set (0.35f, 1.3f, 7000, 0.8f); resetFx(); }
    void resetFx() override { for (auto& b : f) b.reset(); comp.reset(); fdn.reset(); se = de = 0; }
    void processFx (float* l, float* r, int n) override
    {
        f[0].set (Biquad::Type::highpass, p (0), 0.7071, 0, sampleRate); f[1].set (Biquad::Type::highpass, 5500, 0.7071, 0, sampleRate);
        f[2].set (Biquad::Type::bell, 200, 0.8, p (3), sampleRate); f[3].set (Biquad::Type::bell, 3500, 0.8, p (4), sampleRate); f[4].set (Biquad::Type::highShelf, 11000, 0.7071, p (5), sampleRate);
        f[5].set (Biquad::Type::highpass, 300, 0.7071, 0, sampleRate);
        const float deess = p (1) / 100.0f, ca = p (2) / 100.0f, thr = -10.0f - 22.0f * ca, ratio = 1.0f + 4.0f * ca, mk = dbToGain (8.0f * ca), dr = 1.0f + 3.0f * p (6) / 100.0f, sp = 0.5f * p (7) / 100.0f, out = dbToGain (p (8));
        const float up = onePole (1.0f, sampleRate), down = onePole (60.0f, sampleRate);
        float lo = 0, le = 0;
        for (int i = 0; i < n; ++i)
        {
            float a = f[0].process (l[i], 0), b = f[0].process (r[i], 1);
            const float ha = f[1].process (a, 0), hb = f[1].process (b, 1), h = juce::jmax (std::abs (ha), std::abs (hb));
            se += (h > se ? up : down) * (h - se);
            de = -juce::jlimit (0.0f, 14.0f * deess, (gainToDb (se) + 34.0f) * deess);
            if (i % 8 == 0) f[6].set (Biquad::Type::highShelf, 5000, 0.8, de, sampleRate);
            a = f[6].process (a, 0); b = f[6].process (b, 1);
            const float g = comp.next (a, b, thr, ratio, 8.0f, 6.0f, 140.0f, false) * (ca > 0 ? mk : 1.0f);
            lo = juce::jmin (lo, comp.grDb); le = juce::jmin (le, de);
            for (size_t k = 2; k < 5; ++k) { a = f[k].process (a, 0); b = f[k].process (b, 1); }
            a *= g; b *= g;
            if (p (6) > 0.05f) { a = std::tanh (dr * a) / dr; b = std::tanh (dr * b) / dr; }
            float wl, wr;
            fdn.process (f[5].process (0.5f * (a + b), 0), wl, wr);
            l[i] = out * (a + sp * wl); r[i] = out * (b + sp * wr);
        }
        gr.store (juce::jmin (gr.load(), lo)); es.store (juce::jmin (es.load(), le));
    }
private:
    std::array<Biquad, 7> f;
    Compressor comp;
    Fdn fdn;
    float se = 0, de = 0;
    std::atomic<float> gr { 0.0f }, es { 0.0f };
};

//==============================================================================
// Mastering y análisis
class MasterDyn : public FxBase
{
    AFO_FX (MasterDyn, "afoFxMasterDyn", masterdynDesc)
    std::vector<float> extraMeters() override { return { gm.exchange (0.0f), gs.exchange (0.0f) }; }
protected:
    void prepareFx (double sr) override { for (auto& c : comp) c.prepare (sr); sc.reset(); }
    void resetFx() override { for (auto& c : comp) c.reset(); sc.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        sc.set (Biquad::Type::highpass, p (6), 0.7071, 0, sampleRate);
        const float km = dbToGain (p (2)), ks = dbToGain (p (5)), mix = p (9) / 100.0f;
        float a = 0, b = 0;
        for (int i = 0; i < n; ++i)
        {
            const float m = 0.5f * (l[i] + r[i]), s = 0.5f * (l[i] - r[i]);
            const float dm = sc.process (m, 0), ds = sc.process (s, 1);
            const float M = m * comp[0].next (dm, dm, p (0), p (1), 6.0f, p (7), p (8), false) * km, S = s * comp[1].next (ds, ds, p (3), p (4), 6.0f, p (7), p (8), false) * ks;
            a = juce::jmin (a, comp[0].grDb); b = juce::jmin (b, comp[1].grDb);
            l[i] += mix * (M + S - l[i]); r[i] += mix * (M - S - r[i]);
        }
        gm.store (juce::jmin (gm.load(), a)); gs.store (juce::jmin (gs.load(), b));
    }
private:
    std::array<Compressor, 2> comp;
    Biquad sc;
    std::atomic<float> gm { 0.0f }, gs { 0.0f };
};

class ImagerFx : public FxBase
{
    AFO_FX (ImagerFx, "afoFxImager", imagerDesc)
    std::vector<float> extraMeters() override { return { st.corr.load() }; }
protected:
    void resetFx() override { x.reset(); st.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        x.set (p (0), p (1), sampleRate);
        const float w[3] = { p (2) / 100.0f, p (3) / 100.0f, p (4) / 100.0f };
        for (int i = 0; i < n; ++i)
        {
            const auto a = x.process (l[i], 0), b = x.process (r[i], 1);
            float sl = 0, sr = 0;
            for (size_t k = 0; k < 3; ++k)
            {
                const float m = 0.5f * (a[k] + b[k]), s = 0.5f * (a[k] - b[k]) * w[k];
                sl += m + s; sr += m - s;
            }
            l[i] = sl; r[i] = sr;
        }
        st.push (l, r, n, 400.0f, sampleRate);
    }
private:
    Cross3 x;
    StereoStats st;
};

class ScopeFx : public FxBase
{
    AFO_FX (ScopeFx, "afoFxScope", oscilloscopeDesc)
    std::vector<float> extraMeters() override          // 96 puntos desde un cruce por cero ascendente
    {
        const int span = juce::jlimit (96, 3800, (int) (target (0) * 0.001 * sampleRate)), N = 2 * span;
        std::vector<float> s ((size_t) N), out (96);
        scope.latest (s.data(), N);
        int at = 0;
        for (int i = span; i > 0; --i) if (s[(size_t) i - 1] <= 0.0f && s[(size_t) i] > 0.0f) { at = i; break; }
        const float z = dbToGain (target (1));
        for (int k = 0; k < 96; ++k) out[(size_t) k] = juce::jlimit (-1.0f, 1.0f, z * s[(size_t) (at + k * (span - 1) / 95)]);
        return out;
    }
protected:
    void processFx (float*, float*, int) override {}
};

class PhaseMeter : public FxBase
{
    AFO_FX (PhaseMeter, "afoFxPhaseMeter", phasemeterDesc)
    std::vector<float> extraMeters() override { return { st.corr.load(), st.bal.load(), st.side.load() }; }
protected:
    void resetFx() override { st.reset(); }
    void processFx (float* l, float* r, int n) override { st.push (l, r, n, p (0), sampleRate); }
private:
    StereoStats st;
};

class DitherFx : public FxBase
{
    AFO_FX (DitherFx, "afoFxDither", ditherDesc)
protected:
    void resetFx() override { err = {}; quiet = 0; rng.setSeed (80); }
    void processFx (float* l, float* r, int n) override
    {
        static constexpr int bits[] = { 16, 20, 24 };
        const double q = std::exp2 ((double) bits[juce::jlimit (0, 2, choice (0))] - 1.0);
        const int kind = choice (1);
        const bool blank = choice (2) == 1;
        for (int i = 0; i < n; ++i)
        {
            quiet = l[i] == 0.0f && r[i] == 0.0f ? quiet + 1 : 0;
            if (blank && quiet > 64) { l[i] = r[i] = 0.0f; err = {}; continue; }
            float* io[2] = { l, r };
            for (int c = 0; c < 2; ++c)
            {
                double x = io[c][i];
                if (kind == 2) x -= err[(size_t) c];                              // error anterior restado: el ruido sube a los agudos
                const double v = x + (kind > 0 ? (rng.nextDouble() - rng.nextDouble()) / q : 0.0);
                const double y = juce::jlimit (-1.0, 1.0 - 1.0 / q, std::round (v * q) / q);
                err[(size_t) c] = y - x;
                io[c][i] = (float) y;
            }
        }
    }
private:
    std::array<double, 2> err {};
    int quiet = 0;
    juce::Random rng { 80 };
};

#undef AFO_FX

// Lista de estos módulos: X (descripción, clase)
#define AFO_FX_MORE(X)     X(phasealignDesc, PhaseAlign) \
    X(stereotoolDesc, StereoTool) \
    X(tunerDesc, TunerFx) \
    X(lineareqDesc, LinearEq) \
    X(graphiceqDesc, GraphicEq) \
    X(tilteqDesc, TiltEq) \
    X(resonanceDesc, ResonanceFx) \
    X(analogcompDesc, AnalogComp) \
    X(multibandDesc, Multiband) \
    X(upwardDesc, Upward) \
    X(expanderDesc, Expander) \
    X(deplosiveDesc, DePlosive) \
    X(duckerDesc, Ducker) \
    X(riderDesc, Rider) \
    X(envshaperDesc, EnvShaper) \
    X(tapeDesc, TapeFx) \
    X(clipperDesc, ClipperFx) \
    X(waveshaperDesc, WaveshaperFx) \
    X(bitcrusherDesc, Bitcrusher) \
    X(exciterDesc, ExciterFx) \
    X(subgenDesc, SubGen) \
    X(ampDesc, AmpFx) \
    X(lofiDesc, LofiFx) \
    X(gatedverbDesc, GatedVerb) \
    X(tapeechoDesc, TapeEcho) \
    X(pitchdelayDesc, PitchDelay) \
    X(diffdelayDesc, DiffDelay) \
    X(revdelayDesc, RevDelay) \
    X(chorusDesc, ChorusFx) \
    X(flangerDesc, FlangerFx) \
    X(phaserDesc, PhaserFx) \
    X(tremoloDesc, TremoloFx) \
    X(rotaryDesc, RotaryFx) \
    X(freqshiftDesc, FreqShift) \
    X(vocoderDesc, VocoderFx) \
    X(resonatorDesc, ResonatorFx) \
    X(glitchDesc, BeatRepeat) \
    X(filtermotionDesc, FilterMotion) \
    X(tapestopDesc, TapeStop) \
    X(vocalrepairDesc, VocalRepair) \
    X(vocalstudioDesc, VocalStudio) \
    X(masterdynDesc, MasterDyn) \
    X(imagerDesc, ImagerFx) \
    X(oscilloscopeDesc, ScopeFx) \
    X(phasemeterDesc, PhaseMeter) \
    X(ditherDesc, DitherFx)

} // namespace afo::fx
