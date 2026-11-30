// AllForOne — biblioteca nativa de efectos (Hito 1 de docs/BIBLIOTECA_NATIVA.md).
//
// Cada efecto es un plugin de Tracktion con parámetros automatizables (ParameterWithStateValue: se
// guardan en el Edit y admiten automatización). FxBase reparte el bloque en tramos de 32 muestras,
// suaviza los parámetros (sin chasquidos), mide entrada/salida y copia la salida al analizador.
// Solo lo incluye AfoEngine.cpp.
#pragma once

#include "FxDsp.h"

#include <memory>
#include <vector>

namespace afo::fx
{
namespace te = tracktion;

//==============================================================================
struct ParamDesc
{
    const char* id;
    const char* name;
    float min, max, def;
    const char* unit;
    float centre = 0.0f;              // valor en el centro de la perilla (0 = lineal)
    const char* choices = nullptr;    // opciones separadas por «|» (parámetro discreto 0..n−1)
    const char* help = "";            // qué cambia (tooltip)
};

struct FxDesc
{
    const char* key;                  // identificador estable para la interfaz y los presets
    const char* af;                   // ID de la especificación (AF-01..AF-96)
    const char* name;
    const char* family;
    const char* summary;
    std::vector<ParamDesc> params;
    const char* meters;               // nombres de las medidas propias, separados por «|»
};

//==============================================================================
// FX Lab (AF-62): lo que comparten sus tres piezas («FX Lab», «Rama B», «Fin») en la cadena de la pista
// y los efectos cuyos parámetros mueven sus macros. Lo crea y lo conserva el motor; el audio solo lee
struct FxLabBus
{
    static constexpr int ringSize = 1 << 15, ringMask = ringSize - 1;     // hasta ~0,68 s de latencia a 48 kHz
    FxLabBus() { for (auto* v : { &dry, &a }) for (auto& c : *v) c.assign ((size_t) ringSize, 0.0f); }

    std::atomic<bool> linked { false };          // las tres piezas en orden en la misma pista
    std::atomic<int> latA { 0 }, latB { 0 };     // latencia (muestras) de los efectos activos de cada rama
    std::array<std::atomic<float>, 4> macro {};  // 0..1, los escribe «FX Lab» en cada bloque
    std::atomic<float> gainA { 1 }, gainB { 1 }, panA { 0 }, panB { 0 }, dryGain { 0 }, outGain { 1 };
    std::atomic<float> peakA { 0 }, peakB { 0 };

    // Solo el hilo de audio, en orden («FX Lab» → rama A → «Rama B» → rama B → «Fin» en el mismo bloque)
    std::array<std::vector<float>, 2> dry, a;
    int64_t w = 0, blockStart = 0;
    int blockN = 0;
    bool pending = false;                        // «FX Lab» escribió este bloque y «Fin» aún no lo cerró
};

// Archivo de audio de un efecto (respuesta al impulso, referencia…): lo lee el motor en el hilo de mensajes
struct FxAudio { std::vector<float> l, r; double sampleRate = 48000.0; };

//==============================================================================
class FxBase : public te::Plugin
{
public:
    FxBase (te::PluginCreationInfo info, const FxDesc& d) : te::Plugin (info), desc (d)
    {
        for (auto& p : desc.params)
        {
            juce::NormalisableRange<float> range (p.min, p.max, p.choices != nullptr ? 1.0f : 0.0f);
            if (p.centre > p.min && p.centre < p.max)
                range.setSkewForCentre (p.centre);
            params.emplace_back (*this, p.id, juce::Identifier (p.id), juce::String::fromUTF8 (p.name), p.def, range);
            ranges.push_back (range);
        }
        mods = std::make_unique<ModSlot[]> (params.size());
        smooth.resize (params.size());
        for (size_t i = 0; i < params.size(); ++i)
            smooth[i] = params[i].getCurrentValue();
    }

    ~FxBase() override
    {
        notifyListenersOfDeletion();
        for (auto& p : params) p.reset();
    }

    juce::String getName() const override              { return juce::String::fromUTF8 (desc.name); }
    juce::String getShortName (int) override           { return getName(); }
    juce::String getSelectableDescription() override   { return getName(); }
    int getNumOutputChannelsGivenInputs (int n) override { return keyed() ? 2 : juce::jmax (2, n); }
    bool takesAudioInput() override                    { return true; }

    // G4: cadena lateral. Un efecto con keyed() pide a Tracktion una entrada más («Sidechain»): cuando
    // escucha otra pista (el bombo en el compresor del bajo), su detector usa esa señal y no la propia
    virtual bool keyed() const { return false; }
    void getChannelNames (juce::StringArray* ins, juce::StringArray* outs) override
    {
        te::Plugin::getChannelNames (ins, outs);
        if (ins != nullptr && keyed())
            ins->add ("Sidechain");
    }
    // Efectos con archivo: cuánto leen (segundos; 0 = no usan archivo) y dónde lo reciben (hilo de mensajes;
    // nullptr lo quita). `learned` es lo que midieron de la señal y se guarda con el proyecto
    virtual double fileSeconds() const { return 0.0; }
    virtual void fileLoaded (std::shared_ptr<const FxAudio>) {}
    virtual std::vector<float> learned() const { return {}; }
    virtual void setLearned (const std::vector<float>&) {}
    std::string filePath;

    // Pico de la señal que escucha desde la última lectura (dBFS; −100 si no escucha otra pista)
    float readKeyPeak() { return gainToDb (keyPeak.exchange (0.0f)); }

    void restorePluginStateFromValueTree (const juce::ValueTree& v) override
    {
        for (auto& p : params) p.setFromValueTree (v);
    }

    void initialise (const te::PluginInitialisationInfo& info) override
    {
        sampleRate = info.sampleRate;
        for (size_t i = 0; i < params.size(); ++i)
            smooth[i] = params[i].getCurrentValue();
        smoothCoef = 1.0f - (float) std::exp (-(double) chunk / (0.03 * sampleRate));
        prepareFx (sampleRate);
        initialised = true;
    }
    void deinitialise() override {}

    // Un efecto recién insertado aún no se ha preparado (Tracktion lo hace al rehacer el grafo) y su
    // latencia sería la de fábrica. El motor lo prepara antes para medirla: el FX Lab compensa cada rama
    // con ese dato. Solo si nunca se ha preparado: entonces no está sonando
    void prepareIfNew (double sr)
    {
        if (initialised || sr <= 0.0) return;
        sampleRate = sr;
        prepareFx (sr);
    }
    void reset() override { resetFx(); }

    void applyToBuffer (const te::PluginRenderContext& fc) override
    {
        if (fc.destBuffer == nullptr || fc.bufferNumSamples == 0)
            return;
        const juce::ScopedNoDenormals noDenormals;     // colas de filtros y reverbs: sin números subnormales
        auto& buf = *fc.destBuffer;
        const int n = fc.bufferNumSamples, start = fc.bufferStartSample;
        const int chans = buf.getNumChannels();
        if (chans == 0)
            return;
        float* l = buf.getWritePointer (0, start);
        float* r = chans > 1 ? buf.getWritePointer (1, start) : nullptr;
        // Con otra pista como fuente, Tracktion suma sus dos canales en el tercero (solo entonces hay más de 2)
        const float* keyAll = keyed() && chans > 2 && getSidechainSourceID().isValid() ? buf.getReadPointer (2, start) : nullptr;
        if (keyAll != nullptr)
            keyPeak.store (juce::jmax (keyPeak.load(), peakOf (keyAll, nullptr, n)));

        inPeak.store (juce::jmax (inPeak.load(), peakOf (l, r, n)));
        inScope.push (l, r, n);                     // lo que entra: el «antes» de la cadena
        // Posición en la canción (segundos) al empezar el bloque: la del transporte al reproducir o
        // exportar; parado, un reloj libre para que los efectos al tempo sigan sonando al monitorizar
        rendering = fc.isRendering;
        const bool rolling = fc.isPlaying || fc.isRendering;
        const double pos0 = rolling ? fc.editTime.getStart().inSeconds() : freePos;
        freePos = pos0 + n / sampleRate;
        for (int off = 0; off < n; off += chunk)
        {
            const int m = juce::jmin (chunk, n - off);
            songPos = pos0 + off / sampleRate;
            for (size_t i = 0; i < params.size(); ++i)
            {
                float target = params[i].getCurrentValue();
                if (auto* bus = mods[i].bus.load (std::memory_order_acquire))      // una macro del FX Lab lo mueve
                {
                    const float m = bus->macro[(size_t) mods[i].macro.load()].load (std::memory_order_relaxed);
                    const auto& rg = ranges[i];
                    target = rg.convertFrom0to1 (juce::jlimit (0.0f, 1.0f, rg.convertTo0to1 (target) + mods[i].amount.load() * m));
                    if (desc.params[i].choices != nullptr) target = std::round (target);
                }
                smooth[i] = desc.params[i].choices != nullptr ? target : smooth[i] + smoothCoef * (target - smooth[i]);
            }
            key = keyAll != nullptr ? keyAll + off : nullptr;
            if (r != nullptr)
                processFx (l + off, r + off, m);
            else
            {
                std::array<float, chunk> right {};
                std::copy (l + off, l + off + m, right.begin());
                processFx (l + off, right.data(), m);
                for (int i = 0; i < m; ++i) l[off + i] = 0.5f * (l[off + i] + right[(size_t) i]);
            }
        }
        outPeak.store (juce::jmax (outPeak.load(), peakOf (l, r, n)));
        if (! ownsScope)
            scope.push (l, r, n);
    }

    // Medidas para la interfaz (hilo de mensajes): pico de entrada y salida en dBFS + las propias
    std::vector<float> readMeters()
    {
        std::vector<float> m { gainToDb (inPeak.exchange (0.0f)), gainToDb (outPeak.exchange (0.0f)) };
        for (auto v : extraMeters()) m.push_back (v);
        return m;
    }

    // Espectro de la salida en `bands` bandas logarítmicas de 20 Hz a 20 kHz (dBFS de una senoidal)
    // input = true: espectro de lo que entra al efecto (para comparar antes / después)
    std::vector<float> spectrum (int bands, float slopeDbPerOct = 0.0f, float averaging = 0.0f, bool input = false)
    {
        constexpr int order = 12, size = 1 << order;
        if (fft == nullptr) { fft = std::make_unique<juce::dsp::FFT> (order); fftData.assign (2 * size, 0.0f); }
        (input ? inScope : scope).latest (fftData.data(), size);
        auto& avg = input ? avgIn : avgOut;
        std::fill (fftData.begin() + size, fftData.end(), 0.0f);
        for (int i = 0; i < size; ++i)
            fftData[(size_t) i] *= 0.5f - 0.5f * (float) std::cos (2 * pi * i / (size - 1));
        fft->performFrequencyOnlyForwardTransform (fftData.data());
        bands = juce::jlimit (8, 256, bands);
        const bool fresh = (int) avg.size() != bands;       // primera lectura: sin promediar con el vacío
        if (fresh) avg.assign ((size_t) bands, -120.0f);
        std::vector<float> out ((size_t) bands);
        const double binHz = sampleRate / size;
        for (int b = 0; b < bands; ++b)
        {
            const double f0 = 20.0 * std::pow (1000.0, (double) b / bands), f1 = 20.0 * std::pow (1000.0, (double) (b + 1) / bands);
            int k0 = (int) std::floor (f0 / binHz), k1 = (int) std::ceil (f1 / binHz);
            k0 = juce::jlimit (1, size / 2 - 1, k0); k1 = juce::jlimit (k0 + 1, size / 2, k1);
            float mag = 0.0f;
            for (int k = k0; k < k1; ++k) mag = juce::jmax (mag, fftData[(size_t) k]);
            float db = gainToDb (mag * 4.0f / size) + slopeDbPerOct * (float) std::log2 (std::sqrt (f0 * f1) / 1000.0);
            db = juce::jmax (-120.0f, db);
            avg[(size_t) b] = fresh ? db : averaging * avg[(size_t) b] + (1.0f - averaging) * db;
            out[(size_t) b] = avg[(size_t) b];
        }
        return out;
    }

    // Nivel RMS (dBFS) de las últimas `n` muestras de la entrada o de la salida; no consume los picos
    float scopeRmsDb (bool input, int n = 4800) const
    {
        n = juce::jlimit (64, ScopeFifo::size, n);
        std::vector<float> s ((size_t) n);
        (input ? inScope : scope).latest (s.data(), n);
        double acc = 0.0;
        for (auto v : s) acc += (double) v * v;
        return gainToDb ((float) std::sqrt (acc / n) * 1.41421356f);   // una senoidal: su pico
    }

    float value (const juce::String& id) const
    {
        for (size_t i = 0; i < params.size(); ++i)
            if (id == desc.params[i].id) return params[i].getCurrentValue();
        return 0.0f;
    }
    // Parámetro de Tracktion (automatizable) por su id, o nullptr
    te::AutomatableParameter* parameter (const juce::String& id)
    {
        for (size_t i = 0; i < params.size(); ++i)
            if (id == desc.params[i].id) return params[i].parameter.get();
        return nullptr;
    }
    // Valor fijo guardado en el estado del plugin (el que manda cuando no hay automatización)
    float storedValue (const juce::String& id)
    {
        for (size_t i = 0; i < params.size(); ++i)
            if (id == desc.params[i].id) return params[i].getCachedValue().get();
        return 0.0f;
    }
    bool setValue (const juce::String& id, float v)
    {
        for (size_t i = 0; i < params.size(); ++i)
            if (id == desc.params[i].id)
            {
                params[i].setParameter (juce::jlimit (desc.params[i].min, desc.params[i].max, v), juce::sendNotification);
                return true;
            }
        return false;
    }

    // Macro del FX Lab sobre un parámetro: amount (−1..1) es cuánto del recorrido suma la macro al 100 %.
    // bus == nullptr la quita. Hilo de mensajes (el motor, al enlazar los FX Lab de la pista)
    bool setModulation (const juce::String& id, FxLabBus* bus, int macro, float amount)
    {
        for (size_t i = 0; i < params.size(); ++i)
            if (id == desc.params[i].id)
            {
                mods[i].macro.store (juce::jlimit (0, 3, macro));
                mods[i].amount.store (juce::jlimit (-1.0f, 1.0f, amount));
                mods[i].bus.store (bus, std::memory_order_release);
                return true;
            }
        return false;
    }
    void clearModulations()
    {
        for (size_t i = 0; i < params.size(); ++i) mods[i].bus.store (nullptr, std::memory_order_release);
    }

    const FxDesc& desc;
    std::atomic<float> bpm { 120.0f };          // tempo del proyecto (lo actualiza el motor)

protected:
    virtual void prepareFx (double) {}
    virtual void resetFx() {}
    virtual void processFx (float* l, float* r, int n) = 0;
    virtual std::vector<float> extraMeters() { return {}; }

    float p (int i) const      { return smooth[(size_t) i]; }                       // suavizado
    int choice (int i) const   { return juce::roundToInt (smooth[(size_t) i]); }
    float target (int i) const { return params[(size_t) i].getCurrentValue(); }    // sin suavizar (hilo de mensajes)

    static float peakOf (const float* l, const float* r, int n)
    {
        float m = 0.0f;
        for (int i = 0; i < n; ++i) m = juce::jmax (m, std::abs (l[i]), r != nullptr ? std::abs (r[i]) : 0.0f);
        return m;
    }

    static constexpr int chunk = 32;
    const float* key = nullptr;                 // G4: la señal de la cadena lateral en este tramo (nullptr = la propia)
    std::atomic<float> keyPeak { 0.0f };
    double sampleRate = 48000.0;
    bool initialised = false;
    bool rendering = false;                     // se está exportando (no es la escucha)
    double songPos = 0.0;                       // segundos de la canción al empezar el tramo de processFx
    ScopeFifo scope, inScope;
    bool ownsScope = false;

private:
    struct ModSlot { std::atomic<FxLabBus*> bus { nullptr }; std::atomic<int> macro { 0 }; std::atomic<float> amount { 0.0f }; };
    std::vector<te::ParameterWithStateValue> params;
    std::vector<juce::NormalisableRange<float>> ranges;
    std::unique_ptr<ModSlot[]> mods;
    std::vector<float> smooth;
    float smoothCoef = 0.1f;
    double freePos = 0.0;
    std::atomic<float> inPeak { 0.0f }, outPeak { 0.0f };
    std::unique_ptr<juce::dsp::FFT> fft;
    std::vector<float> fftData, avgIn, avgOut;
};

#define AFO_FX_TYPE(xml, descFn) \
    static constexpr const char* xmlTypeName = xml; \
    static const char* getPluginName() { return descFn().name; } \
    juce::String getPluginType() override { return xmlTypeName; }

//==============================================================================
// Descripciones (nombres y unidades en español, como el resto de la interfaz)
inline const FxDesc& gainDesc()
{
    static const FxDesc d { "gain", "AF-01", "AFO Gain", "Utilidades y señal",
        "Etapa transparente de nivel: ganancia, panorama, polaridad y mono.",
        { { "input", "Entrada", -36, 36, 0, "dB", 0, nullptr, "Sube o baja lo que entra (gain staging)" },
          { "pan", "Pan", -100, 100, 0, "%", 0, nullptr, "Equilibrio izquierda/derecha (atenúa el lado contrario)" },
          { "polarity", "Polaridad", 0, 1, 0, "", 0, "Normal|Invertida", "Invierte 180° para comprobar cancelaciones" },
          { "mono", "Mono", 0, 1, 0, "", 0, "Estéreo|Mono", "Suma L+R para comprobar la compatibilidad mono" },
          { "output", "Salida", -36, 36, 0, "dB", 0, nullptr, "Nivel final" } },
        "" };
    return d;
}

inline const FxDesc& eqDesc()
{
    static const FxDesc d { "eq", "AF-07", "AFO Parametric EQ", "Ecualización y resonancias",
        "Ecualizador de 6 bandas: paso alto, grave, dos medios, agudo y paso bajo.",
        { { "hpf", "Paso alto", 20, 1000, 20, "Hz", 120, nullptr, "Corta graves por debajo (20 Hz = apagado)" },
          { "hpfSlope", "Pendiente", 0, 1, 0, "", 0, "12 dB/oct|24 dB/oct", "Pendiente del paso alto" },
          { "lowFreq", "Grave Hz", 30, 500, 100, "Hz", 120, nullptr, "Frecuencia del estante de graves" },
          { "lowGain", "Grave", -18, 18, 0, "dB", 0, nullptr, "Suma o resta graves" },
          { "mid1Freq", "Medio 1 Hz", 40, 16000, 400, "Hz", 1000, nullptr, "Centro de la primera campana" },
          { "mid1Gain", "Medio 1", -18, 18, 0, "dB", 0, nullptr, "Ganancia de la primera campana" },
          { "mid1Q", "Q 1", 0.1f, 10, 1, "", 1, nullptr, "Anchura (alto = estrecho)" },
          { "mid2Freq", "Medio 2 Hz", 40, 16000, 2500, "Hz", 1000, nullptr, "Centro de la segunda campana" },
          { "mid2Gain", "Medio 2", -18, 18, 0, "dB", 0, nullptr, "Ganancia de la segunda campana" },
          { "mid2Q", "Q 2", 0.1f, 10, 1, "", 1, nullptr, "Anchura (alto = estrecho)" },
          { "highFreq", "Agudo Hz", 1500, 18000, 8000, "Hz", 6000, nullptr, "Frecuencia del estante de agudos" },
          { "highGain", "Agudo", -18, 18, 0, "dB", 0, nullptr, "Suma o resta agudos" },
          { "lpf", "Paso bajo", 1000, 20000, 20000, "Hz", 6000, nullptr, "Corta agudos por encima (20 kHz = apagado)" },
          { "output", "Salida", -24, 24, 0, "dB", 0, nullptr, "Compensa el nivel" } },
        "curva" };
    return d;
}

inline const FxDesc& compDesc()
{
    static const FxDesc d { "compressor", "AF-13", "AFO Compressor", "Dinámica y transitorios",
        "Compresión precisa con rodilla, detector Peak/RMS y mezcla paralela.",
        { { "threshold", "Umbral", -60, 0, -18, "dB", 0, nullptr, "Nivel a partir del que actúa" },
          { "ratio", "Ratio", 1, 20, 4, ":1", 4, nullptr, "Cuánto reduce por encima del umbral" },
          { "attack", "Ataque", 0.1f, 100, 15, "ms", 10, nullptr, "Cuánto transitorio deja pasar" },
          { "release", "Liberación", 10, 1000, 120, "ms", 150, nullptr, "Cuánto tarda en soltar" },
          { "knee", "Rodilla", 0, 24, 6, "dB", 0, nullptr, "Transición suave o brusca cerca del umbral" },
          { "detector", "Detector", 0, 1, 0, "", 0, "Peak|RMS", "Pico (rápido) o RMS (promedio)" },
          { "makeup", "Compensación", 0, 24, 0, "dB", 0, nullptr, "Recupera el nivel perdido" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Compresión paralela (0 = seco)" } },
        "reducción dB" };
    return d;
}

inline const FxDesc& limiterDesc()
{
    static const FxDesc d { "limiter", "AF-71", "AFO Limiter", "Dinámica y transitorios",
        "Limitador de picos con anticipación de 1,5 ms: sube el nivel sin que nada pase del techo.",
        { { "input", "Entrada", 0, 24, 0, "dB", 6, nullptr, "Cuánto se empuja contra el techo (más volumen, más reducción)" },
          { "ceiling", "Techo", -6, 0, -1, "dBFS", 0, nullptr, "Nivel máximo de salida (−1 dBFS deja margen para MP3/AAC)" },
          { "release", "Liberación", 10, 1000, 120, "ms", 100, nullptr, "Cuánto tarda en soltar (corto = más volumen, largo = más limpio)" },
          { "peak", "Detección", 0, 1, 0, "", 0, "Normal|Pico real", "Pico real mide también entre muestras (dBTP): nada pasa del techo al convertir" } },
        "reducción dB" };
    return d;
}

inline const FxDesc& glueDesc()
{
    static const FxDesc d { "glue", "AF-15", "AFO Glue Compressor", "Dinámica y transitorios",
        "Compresor de bus: une la mezcla o un grupo con ratios y tiempos fijos y filtro en la cadena lateral.",
        { { "threshold", "Umbral", -40, 0, -15, "dB", 0, nullptr, "Nivel a partir del que actúa" },
          { "ratio", "Ratio", 0, 2, 0, "", 0, "2:1|4:1|10:1", "2:1 une sin notarse; 10:1 aplasta" },
          { "attack", "Ataque", 0, 5, 3, "", 0, "0,1 ms|0,3 ms|1 ms|3 ms|10 ms|30 ms", "Lento deja pasar el golpe de la batería" },
          { "release", "Liberación", 0, 4, 2, "", 0, "0,1 s|0,2 s|0,4 s|0,8 s|1,2 s", "Que respire al tempo de la canción" },
          { "sidechain", "Filtro lateral", 20, 500, 20, "Hz", 120, nullptr, "El bombo y el bajo no hacen bombear la mezcla (20 Hz = apagado)" },
          { "makeup", "Compensación", 0, 20, 0, "dB", 0, nullptr, "Recupera el nivel perdido" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Compresión paralela (0 = seco)" } },
        "reducción dB" };
    return d;
}

inline const FxDesc& transientDesc()
{
    static const FxDesc d { "transient", "AF-22", "AFO Transient Designer", "Dinámica y transitorios",
        "Da o quita golpe y cola a un sonido sin depender de su nivel (no tiene umbral).",
        { { "attack", "Ataque", -100, 100, 0, "%", 0, nullptr, "Más = golpe más marcado; menos = más suave" },
          { "sustain", "Sostenido", -100, 100, 0, "%", 0, nullptr, "Más = cola y sala más largas; menos = más seco" },
          { "output", "Salida", -18, 18, 0, "dB", 0, nullptr, "Nivel final" } },
        "ataque dB|sostenido dB" };
    return d;
}

inline const FxDesc& gateDesc()
{
    static const FxDesc d { "gate", "AF-18", "AFO Gate", "Dinámica y transitorios",
        "Puerta de ruido con histéresis y mantenimiento.",
        { { "threshold", "Umbral", -80, 0, -40, "dB", 0, nullptr, "Nivel de apertura" },
          { "range", "Rango", -80, 0, -60, "dB", 0, nullptr, "Atenuación al cerrar" },
          { "attack", "Ataque", 0.05f, 50, 0.5f, "ms", 5, nullptr, "Velocidad de apertura" },
          { "hold", "Mantener", 0, 500, 50, "ms", 80, nullptr, "Tiempo abierta tras caer bajo el umbral" },
          { "release", "Cierre", 5, 2000, 150, "ms", 200, nullptr, "Velocidad de cierre" },
          { "hysteresis", "Histéresis", 0, 12, 4, "dB", 0, nullptr, "Separa apertura y cierre (evita temblores)" } },
        "reducción dB|abierta" };
    return d;
}

inline const FxDesc& satDesc()
{
    static const FxDesc d { "saturator", "AF-26", "AFO Saturator", "Saturación y color",
        "Armónicos con sobremuestreo ×4; mismo volumen en señal baja para comparar con justicia.",
        { { "drive", "Drive", 0, 36, 12, "dB", 0, nullptr, "Cuánto empuja la etapa no lineal" },
          { "character", "Carácter", 0, 2, 0, "", 0, "Tubo|Cinta|Recorte", "Curva de transferencia" },
          { "tone", "Tono", -100, 100, 0, "%", 0, nullptr, "Inclina hacia graves (−) o agudos (+)" },
          { "bias", "Bias", 0, 100, 0, "%", 0, nullptr, "Asimetría: añade armónicos pares" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Saturación paralela" },
          { "output", "Salida", -24, 12, 0, "dB", 0, nullptr, "Nivel final" } },
        "" };
    return d;
}

inline const FxDesc& delayDesc()
{
    static const FxDesc d { "delay", "AF-41", "AFO Digital Delay", "Delays y ecos",
        "Ecos precisos con sincronía al tempo, ping-pong, filtros y ducking.",
        { { "time", "Tiempo", 1, 2000, 375, "ms", 300, nullptr, "Retardo libre (si Sincronía = Libre)" },
          { "sync", "Sincronía", 0, 6, 3, "", 0, "Libre|1/2|1/4|1/8 con puntillo|1/8|1/16|1/4 tresillo", "Sigue el tempo del proyecto" },
          { "feedback", "Repeticiones", 0, 95, 35, "%", 0, nullptr, "Cuánto vuelve a entrar cada eco" },
          { "pingpong", "Ping-pong", 0, 1, 0, "", 0, "No|Sí", "Alterna los ecos entre L y R" },
          { "hp", "Paso alto", 20, 2000, 120, "Hz", 300, nullptr, "Quita graves a los ecos" },
          { "lp", "Paso bajo", 1000, 20000, 9000, "Hz", 5000, nullptr, "Oscurece los ecos" },
          { "ducking", "Ducking", 0, 100, 0, "%", 0, nullptr, "Baja los ecos mientras suena la señal seca" },
          { "mix", "Mezcla", 0, 100, 30, "%", 0, nullptr, "Cantidad de eco" } },
        "tiempo ms" };
    return d;
}

inline const FxDesc& multitapDesc()
{
    static const FxDesc d { "multitap", "AF-43", "AFO MultiTap", "Delays y ecos",
        "Hasta 8 ecos a distancias iguales (libre o al tempo), con caída o crecida, abiertos en estéreo y realimentados.",
        { { "time", "Tiempo", 10, 1500, 250, "ms", 300, nullptr, "Distancia entre ecos (si Sincronía = Libre)" },
          { "sync", "Sincronía", 0, 5, 3, "", 0, "Libre|1/4|1/8 con puntillo|1/8|1/16|1/8 tresillo", "Distancia entre ecos al tempo del proyecto" },
          { "taps", "Ecos", 0, 7, 3, "", 0, "1|2|3|4|5|6|7|8", "Cuántos ecos suenan" },
          { "shape", "Forma", 0, 2, 0, "", 0, "Caída|Crecida|Plana", "Caída: cada eco más bajo; Crecida: el último es el más fuerte" },
          { "decay", "Caída", 10, 100, 70, "%", 0, nullptr, "Nivel de cada eco frente al anterior" },
          { "spread", "Apertura", 0, 100, 60, "%", 0, nullptr, "Ecos alternos a la izquierda y la derecha" },
          { "feedback", "Repeticiones", 0, 90, 0, "%", 0, nullptr, "El último eco vuelve a entrar y repite la serie" },
          { "hp", "Paso alto", 20, 2000, 150, "Hz", 300, nullptr, "Quita graves a los ecos" },
          { "lp", "Paso bajo", 1000, 20000, 8000, "Hz", 5000, nullptr, "Oscurece los ecos" },
          { "mix", "Mezcla", 0, 100, 35, "%", 0, nullptr, "Cantidad de ecos" } },
        "distancia ms" };
    return d;
}

inline const FxDesc& tranceDesc()
{
    static const FxDesc d { "trancegate", "AF-55", "AFO Trance Gate", "Ritmo y glitch",
        "Corta el sonido con un patrón de 16 pasos al tempo de la canción, con ataque, liberación y modo alterno L/R.",
        { { "pattern", "Patrón", 0, 7, 3, "", 0, "Todos|Corcheas|Negras|Trance|Galope|Contratiempo|3+3+2|Síncopa", "Qué pasos de los 16 dejan pasar el sonido" },
          { "rate", "Paso", 0, 2, 1, "", 0, "1/8|1/16|1/32", "Duración de cada paso al tempo" },
          { "length", "Largo", 10, 100, 60, "%", 0, nullptr, "Parte de cada paso que queda abierta" },
          { "depth", "Profundidad", 0, 100, 100, "%", 0, nullptr, "Cuánto baja al cerrar (100 = silencio)" },
          { "attack", "Ataque", 0.5f, 50, 2, "ms", 5, nullptr, "Suaviza la apertura (evita chasquidos)" },
          { "release", "Liberación", 1, 200, 20, "ms", 30, nullptr, "Suaviza el cierre" },
          { "stereo", "Estéreo", 0, 1, 0, "", 0, "Igual|Alterno L/R", "Alterno: los pasos pares suenan a la izquierda y los impares a la derecha" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Señal cortada frente a la original" } },
        "paso" };
    return d;
}

inline const FxDesc& shimmerDesc()
{
    static const FxDesc d { "shimmer", "AF-37", "AFO Shimmer", "Reverberación y espacios",
        "Reverb que se eleva: la cola vuelve a entrar transportada (octava, quinta…) y sube como un coro de cristal.",
        { { "shift", "Intervalo", 0, 4, 0, "", 0, "+12 octava|+7 quinta|+19 octava y quinta|+24 dos octavas|−12 octava abajo", "A qué altura vuelve la cola" },
          { "amount", "Brillo", 0, 90, 50, "%", 0, nullptr, "Cuánta cola transportada vuelve a entrar (0 = reverb normal)" },
          { "decay", "Caída", 0.5f, 20, 4, "s", 4, nullptr, "RT60 de la reverb" },
          { "size", "Tamaño", 0, 100, 70, "%", 0, nullptr, "Tamaño aparente del espacio" },
          { "damping", "Amortiguar", 1000, 20000, 9000, "Hz", 5000, nullptr, "Absorción de agudos en la cola" },
          { "lowcut", "Corte grave", 20, 1000, 200, "Hz", 200, nullptr, "Quita graves a la reverb" },
          { "predelay", "Pre-delay", 0, 250, 30, "ms", 50, nullptr, "Separa el sonido seco del comienzo de la cola" },
          { "mix", "Mezcla", 0, 100, 35, "%", 0, nullptr, "Seco/húmedo" } },
        "" };
    return d;
}

inline const FxDesc& textureDesc()
{
    static const FxDesc d { "textureverb", "AF-38", "AFO Texture Verb", "Reverberación y espacios",
        "Reverb con movimiento: la cola ondula (Seda), se rompe en granos (Grano) o pasa por una cinta gastada (Cinta).",
        { { "texture", "Textura", 0, 2, 0, "", 0, "Seda|Grano|Cinta", "Carácter de la cola" },
          { "decay", "Caída", 0.3f, 20, 3, "s", 3, nullptr, "RT60 de la reverb" },
          { "size", "Tamaño", 0, 100, 60, "%", 0, nullptr, "Tamaño aparente del espacio" },
          { "depth", "Movimiento", 0, 100, 40, "%", 0, nullptr, "Cuánto ondulan las líneas de la reverb (coro dentro de la cola)" },
          { "rate", "Velocidad", 0.05f, 5, 0.6f, "Hz", 1, nullptr, "Velocidad de la ondulación (y del vaivén de la cinta)" },
          { "density", "Densidad", 1, 40, 12, "/s", 10, nullptr, "Granos por segundo (Grano)" },
          { "damping", "Amortiguar", 1000, 20000, 8000, "Hz", 5000, nullptr, "Absorción de agudos en la cola" },
          { "lowcut", "Corte grave", 20, 1000, 150, "Hz", 200, nullptr, "Quita graves a la reverb" },
          { "width", "Anchura", 0, 100, 100, "%", 0, nullptr, "Apertura estéreo de la cola" },
          { "mix", "Mezcla", 0, 100, 30, "%", 0, nullptr, "Seco/húmedo" } },
        "" };
    return d;
}

inline const FxDesc& infinityDesc()
{
    static const FxDesc d { "infinity", "AF-40", "AFO Infinity", "Reverberación y espacios",
        "Reverb de cola larguísima que se congela: «Congelar» atrapa lo que suena y lo sostiene sin fin, sin dejar entrar más.",
        { { "freeze", "Congelar", 0, 1, 0, "", 0, "No|Sí", "Sostiene la cola para siempre (automatízalo para congelar un acorde)" },
          { "decay", "Caída", 1, 60, 20, "s", 15, nullptr, "RT60 cuando no está congelada" },
          { "size", "Tamaño", 0, 100, 80, "%", 0, nullptr, "Tamaño aparente del espacio" },
          { "damping", "Amortiguar", 1000, 20000, 6000, "Hz", 5000, nullptr, "Absorción de agudos (congelada no hay pérdidas)" },
          { "lowcut", "Corte grave", 20, 1000, 100, "Hz", 200, nullptr, "Quita graves a la reverb" },
          { "width", "Anchura", 0, 100, 100, "%", 0, nullptr, "Apertura estéreo de la cola" },
          { "mix", "Mezcla", 0, 100, 40, "%", 0, nullptr, "Seco/húmedo" } },
        "congelada" };
    return d;
}

inline const FxDesc& granularDesc()
{
    static const FxDesc d { "granular", "AF-57", "AFO Granular FX", "Granular y espectral",
        "Rompe el sonido en granos que se repiten, se transportan, se dan la vuelta y se abren en estéreo; «Congelar» se queda con lo último que sonó.",
        { { "size", "Tamaño", 10, 500, 80, "ms", 80, nullptr, "Duración de cada grano" },
          { "density", "Densidad", 1, 100, 20, "/s", 20, nullptr, "Granos por segundo" },
          { "pitch", "Tono", -24, 24, 0, "st", 0, nullptr, "Transporte de los granos en semitonos" },
          { "pitchRand", "Tono al azar", 0, 12, 0, "st", 0, nullptr, "Cada grano se desvía hasta tantos semitonos" },
          { "distance", "Distancia", 0, 2000, 100, "ms", 300, nullptr, "De cuánto antes sale cada grano" },
          { "spray", "Dispersión", 0, 1000, 50, "ms", 200, nullptr, "Variación al azar de esa distancia" },
          { "reverse", "Reversa", 0, 100, 0, "%", 0, nullptr, "Parte de los granos que suenan al revés" },
          { "spread", "Apertura", 0, 100, 70, "%", 0, nullptr, "Reparto de los granos entre izquierda y derecha" },
          { "freeze", "Congelar", 0, 1, 0, "", 0, "No|Sí", "Deja de escuchar la entrada y sigue granulando lo último que sonó" },
          { "mix", "Mezcla", 0, 100, 50, "%", 0, nullptr, "Seco/granos" } },
        "granos" };
    return d;
}

inline const FxDesc& spectralDesc()
{
    static const FxDesc d { "spectral", "AF-58", "AFO Spectral FX", "Granular y espectral",
        "Procesa el sonido por frecuencias (STFT de 2048 puntos): lo desenfoca, lo vuelve robot o susurro, quita lo que está bajo un umbral, lo congela o lo desplaza.",
        { { "mode", "Modo", 0, 4, 0, "", 0, "Desenfoque|Robot|Susurro|Puerta|Congelar", "Qué se hace con cada franja de frecuencias" },
          { "amount", "Cantidad", 0, 100, 50, "%", 0, nullptr, "Desenfoque: cuánto se arrastra en el tiempo; Robot y Susurro: cuánto del efecto" },
          { "threshold", "Umbral", -90, 0, -50, "dB", 0, nullptr, "Puerta: las frecuencias por debajo se quitan" },
          { "shift", "Desplazar", -2000, 2000, 0, "Hz", 0, nullptr, "Mueve todo el espectro (suena metálico, inarmónico)" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Seco/procesado (el seco va retrasado lo mismo: sin desfase)" } },
        "" };
    return d;
}

inline const FxDesc& spaceDesc()
{
    static const FxDesc d { "space", "AF-35", "AFO Space", "Reverberación y espacios",
        "Reverb algorítmica (red de 8 retardos) con RT60 exacto, reflexiones tempranas y anchura.",
        { { "mode", "Modo", 0, 3, 0, "", 0, "Sala|Hall|Placa|Cámara", "Topología: reflexiones, difusión y brillo" },
          { "size", "Tamaño", 0, 100, 50, "%", 0, nullptr, "Tamaño aparente del espacio" },
          { "predelay", "Pre-delay", 0, 250, 20, "ms", 50, nullptr, "Separa la voz seca del comienzo de la cola" },
          { "decay", "Caída", 0.2f, 20, 2.2f, "s", 2.5f, nullptr, "RT60: tiempo en caer 60 dB" },
          { "diffusion", "Difusión", 0, 100, 70, "%", 0, nullptr, "Densidad de reflexiones" },
          { "damping", "Amortiguar", 1000, 20000, 7000, "Hz", 5000, nullptr, "Absorción de agudos en la cola" },
          { "lowcut", "Corte grave", 20, 1000, 120, "Hz", 200, nullptr, "Quita graves a la reverb" },
          { "early", "Tempranas", 0, 100, 40, "%", 0, nullptr, "Nivel de las primeras reflexiones" },
          { "width", "Anchura", 0, 100, 100, "%", 0, nullptr, "Apertura estéreo de la cola" },
          { "mix", "Mezcla", 0, 100, 25, "%", 0, nullptr, "Seco/húmedo" } },
        "" };
    return d;
}

inline const FxDesc& analyzerDesc()
{
    static const FxDesc d { "analyzer", "AF-76", "AFO Spectrum Analyzer", "Medición y análisis",
        "Espectro FFT de 4096 puntos (ventana Hann); no modifica el audio.",
        { { "averaging", "Promedio", 0, 95, 70, "%", 0, nullptr, "Suaviza la lectura" },
          { "slope", "Pendiente", 0, 2, 1, "", 0, "0 dB/oct|3 dB/oct|4,5 dB/oct", "Compensación visual (3 dB/oct ≈ ruido rosa plano)" },
          { "channel", "Canal", 0, 4, 0, "", 0, "L+R|L|R|Mid|Side", "Señal analizada" } },
        "" };
    return d;
}

inline const FxDesc& stripDesc()
{
    static const FxDesc d { "strip", "AF-02", "AFO Channel Strip", "Racks y cadenas",
        "Canal completo: paso alto → puerta → EQ de 3 bandas → compresor → color → salida.",
        { { "hpf", "Paso alto", 20, 400, 20, "Hz", 100, nullptr, "Quita subgraves (20 Hz = apagado)" },
          { "gate", "Puerta", -80, 0, -80, "dB", 0, nullptr, "Umbral de la puerta (−80 = apagada)" },
          { "lowGain", "Grave", -15, 15, 0, "dB", 0, nullptr, "Estante a 100 Hz" },
          { "midFreq", "Medio Hz", 200, 5000, 1000, "Hz", 1000, nullptr, "Centro de la campana de medios" },
          { "midGain", "Medio", -15, 15, 0, "dB", 0, nullptr, "Ganancia de medios" },
          { "highGain", "Agudo", -15, 15, 0, "dB", 0, nullptr, "Estante a 8 kHz" },
          { "compThr", "Comp. umbral", -50, 0, 0, "dB", 0, nullptr, "Umbral del compresor (0 = sin compresión)" },
          { "ratio", "Ratio", 1, 10, 3, ":1", 3, nullptr, "Intensidad del compresor" },
          { "attack", "Ataque", 0.5f, 100, 10, "ms", 10, nullptr, "Ataque del compresor" },
          { "release", "Liberación", 20, 1000, 150, "ms", 150, nullptr, "Liberación del compresor" },
          { "drive", "Color", 0, 100, 0, "%", 0, nullptr, "Saturación suave" },
          { "output", "Salida", -24, 24, 0, "dB", 0, nullptr, "Compensa el nivel" } },
        "reducción dB|puerta abierta" };
    return d;
}

inline const FxDesc& deesserDesc()
{
    static const FxDesc d { "deesser", "AF-20", "AFO De-Esser", "Dinámica y transitorios",
        "Controla las eses: detecta la banda de sibilancia y la baja solo cuando se pasa del umbral.",
        { { "freq", "Frecuencia", 2000, 12000, 6000, "Hz", 6000, nullptr, "Centro de la sibilancia a vigilar" },
          { "q", "Q", 0.5f, 8, 1.5f, "", 2, nullptr, "Anchura de la banda (alto = estrecha)" },
          { "threshold", "Umbral", -60, 0, -30, "dB", 0, nullptr, "Nivel de la banda a partir del que actúa" },
          { "range", "Rango", -24, 0, -6, "dB", 0, nullptr, "Reducción máxima" },
          { "mode", "Modo", 0, 1, 0, "", 0, "Banda|Ancha", "Baja solo la banda o toda la señal" },
          { "listen", "Escuchar", 0, 1, 0, "", 0, "Normal|Solo sibilancia", "Oír lo que detecta para ajustar la frecuencia" } },
        "reducción dB" };
    return d;
}

inline const FxDesc& tuneDesc()
{
    static const FxDesc d { "tune", "AF-63", "AFO Pitch Correct", "Voz profesional",
        "Afinación en tiempo real: detecta la nota que se canta (YIN) y la lleva a la escala elegida con la velocidad que marques.",
        { { "key", "Tónica", 0, 11, 0, "", 0, "Do|Do#|Re|Re#|Mi|Fa|Fa#|Sol|Sol#|La|La#|Si", "Nota base de la escala de la canción" },
          { "scale", "Escala", 0, 5, 1, "", 0, "Cromática|Mayor|Menor|Menor armónica|Pentatónica mayor|Pentatónica menor", "Notas permitidas (Cromática = las 12)" },
          { "speed", "Velocidad", 0, 400, 25, "ms", 60, nullptr, "Cuánto tarda en llegar a la nota: 0 = efecto robot, 50–150 = natural" },
          { "humanize", "Naturalidad", 0, 100, 30, "%", 0, nullptr, "En notas largas corrige más despacio y deja respirar el vibrato" },
          { "amount", "Intensidad", 0, 100, 100, "%", 0, nullptr, "Qué parte de la desafinación corrige (100 % = toda)" },
          { "range", "Voz", 0, 2, 1, "", 0, "Aguda (soprano / alto)|Media (tenor)|Grave (barítono / bajo)", "Rango en el que busca la nota (evita errores de octava)" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Voz corregida frente a la original" } },
        "nota|destino|corrección cents" };
    return d;
}

inline const FxDesc& harmonizerDesc()
{
    static const char* iv = "Apagada|3ª arriba|3ª abajo|4ª arriba|4ª abajo|5ª arriba|5ª abajo|6ª arriba|6ª abajo|Octava arriba|Octava abajo";
    static const FxDesc d { "harmonizer", "AF-65", "Harmonizer", "Voz profesional",
        "Hasta dos voces de armonía sacadas de la voz: en la escala de la canción (siguen la nota que se canta y salen afinadas aunque la voz no lo esté) o a un intervalo fijo.",
        { { "key", "Tónica", 0, 11, 0, "", 0, "Do|Do#|Re|Re#|Mi|Fa|Fa#|Sol|Sol#|La|La#|Si", "Nota base de la escala de la canción" },
          { "scale", "Escala", 0, 5, 1, "", 0, "Cromática|Mayor|Menor|Menor armónica|Pentatónica mayor|Pentatónica menor", "Notas de la escala (con Cromática los intervalos son fijos)" },
          { "mode", "Modo", 0, 1, 0, "", 0, "En la escala|Fijo (paralelo)", "En la escala: la 3ª es mayor o menor según la nota, sin salirse de la escala. Fijo: siempre los mismos semitonos" },
          { "voice1", "Voz 1", 0, 10, 1, "", 0, iv, "Intervalo de la primera voz de armonía" },
          { "level1", "Nivel 1", -36, 6, -4, "dB", 0, nullptr, "Volumen de la voz 1" },
          { "pan1", "Pan 1", -100, 100, -35, "%", 0, nullptr, "Posición de la voz 1" },
          { "voice2", "Voz 2", 0, 10, 0, "", 0, iv, "Intervalo de la segunda voz (Apagada = solo una)" },
          { "level2", "Nivel 2", -36, 6, -4, "dB", 0, nullptr, "Volumen de la voz 2" },
          { "pan2", "Pan 2", -100, 100, 35, "%", 0, nullptr, "Posición de la voz 2" },
          { "glide", "Deslizamiento", 0, 200, 25, "ms", 40, nullptr, "Cuánto tarda la armonía en llegar a la nota nueva" },
          { "range", "Voz", 0, 2, 1, "", 0, "Aguda (soprano / alto)|Media (tenor)|Grave (barítono / bajo)", "Rango en el que busca la nota (evita errores de octava)" },
          { "dry", "Voz original", 0, 100, 100, "%", 0, nullptr, "Cuánto de la voz original se oye junto a la armonía" } },
        "nota|voz 1|voz 2" };
    return d;
}

inline const FxDesc& doublerDesc()
{
    static const FxDesc d { "doubler", "AF-66", "Doubler", "Voz profesional",
        "Dobla la voz como si se hubiera grabado otra toma: copias algo retrasadas, que se adelantan y atrasan solas, un poco desafinadas y abiertas a los lados.",
        { { "voices", "Copias", 1, 4, 2, "", 0, nullptr, "Cuántas tomas imitadas se suman" },
          { "separation", "Separación", 8, 60, 22, "ms", 0, nullptr, "Retraso medio de las copias (más = más separadas)" },
          { "variation", "Variación", 0, 100, 40, "%", 0, nullptr, "Cuánto se adelantan y atrasan con el tiempo, como un cantante real" },
          { "detune", "Desafinación", 0, 30, 8, "cents", 0, nullptr, "Cada copia un poco más alta o más baja (alternando)" },
          { "spread", "Apertura", 0, 100, 80, "%", 0, nullptr, "Cuánto se abren las copias a izquierda y derecha" },
          { "mix", "Mezcla", 0, 100, 50, "%", 0, nullptr, "Nivel de las copias sumadas a la voz (0 = solo la voz)" } },
        "copias" };
    return d;
}

inline const FxDesc& dynEqDesc()
{
    static const char* ty = "Apagada|Campana|Graves|Agudos";
    static const FxDesc d { "dyneq", "AF-08", "Dynamic EQ", "Voz profesional",
        "Ecualizador que solo actúa cuando hace falta: cada banda baja (o sube) su zona cuando esa zona pasa del umbral y la deja tal cual el resto del tiempo.",
        { { "type1", "Banda 1", 0, 3, 1, "", 0, ty, "Forma de la banda (Apagada = no actúa)" },
          { "freq1", "Frec. 1", 40, 16000, 300, "Hz", 1000, nullptr, "Centro (campana) o corte (graves, agudos)" },
          { "q1", "Q 1", 0.3f, 8, 1.2f, "", 1.5f, nullptr, "Anchura de la campana (alto = estrecha)" },
          { "thr1", "Umbral 1", -60, 0, -30, "dB", 0, nullptr, "Nivel de la zona a partir del que actúa" },
          { "range1", "Rango 1", -24, 12, -6, "dB", 0, nullptr, "Cuánto baja (negativo) o sube (positivo) como mucho" },
          { "type2", "Banda 2", 0, 3, 1, "", 0, ty, "Forma de la banda (Apagada = no actúa)" },
          { "freq2", "Frec. 2", 40, 16000, 3000, "Hz", 1000, nullptr, "Centro (campana) o corte (graves, agudos)" },
          { "q2", "Q 2", 0.3f, 8, 2.0f, "", 1.5f, nullptr, "Anchura de la campana (alto = estrecha)" },
          { "thr2", "Umbral 2", -60, 0, -30, "dB", 0, nullptr, "Nivel de la zona a partir del que actúa" },
          { "range2", "Rango 2", -24, 12, -6, "dB", 0, nullptr, "Cuánto baja (negativo) o sube (positivo) como mucho" },
          { "type3", "Banda 3", 0, 3, 0, "", 0, ty, "Forma de la banda (Apagada = no actúa)" },
          { "freq3", "Frec. 3", 40, 16000, 7000, "Hz", 1000, nullptr, "Centro (campana) o corte (graves, agudos)" },
          { "q3", "Q 3", 0.3f, 8, 3.0f, "", 1.5f, nullptr, "Anchura de la campana (alto = estrecha)" },
          { "thr3", "Umbral 3", -60, 0, -35, "dB", 0, nullptr, "Nivel de la zona a partir del que actúa" },
          { "range3", "Rango 3", -24, 12, -6, "dB", 0, nullptr, "Cuánto baja (negativo) o sube (positivo) como mucho" },
          { "attack", "Ataque", 0.1f, 50, 5, "ms", 5, nullptr, "Lo rápido que empieza a actuar" },
          { "release", "Liberación", 10, 500, 120, "ms", 100, nullptr, "Lo rápido que vuelve a dejar la zona tal cual" },
          { "listen", "Escuchar", 0, 3, 0, "", 0, "Normal|Zona 1|Zona 2|Zona 3", "Oír solo lo que vigila una banda, para ajustarla" } },
        "banda 1 dB|banda 2 dB|banda 3 dB" };
    return d;
}

inline const FxDesc& denoiseDesc()
{
    static const FxDesc d { "denoise", "AF-68", "Noise Reducer", "Voz profesional",
        "Quita el ruido de fondo constante (soplido, sala, ventilador): mide solo el suelo de ruido de cada frecuencia y baja lo que no sobresale de él.",
        { { "reduction", "Reducción", 0, 40, 15, "dB", 0, nullptr, "Cuánto se baja el ruido como mucho (de más puede sonar a agua)" },
          { "sensitivity", "Sensibilidad", -6, 18, 6, "dB", 0, nullptr, "Cuánto por encima del suelo de ruido se trata aún como ruido" },
          { "smooth", "Suavizado", 0, 100, 50, "%", 0, nullptr, "Suaviza la reducción en el tiempo y entre frecuencias (menos «pitidos»)" },
          { "listen", "Escuchar", 0, 1, 0, "", 0, "Resultado|Lo que quita", "Oír solo lo que se elimina, para no quitar voz" },
          { "mix", "Mezcla", 0, 100, 100, "%", 0, nullptr, "Limpio frente a original (el original va retrasado lo mismo)" } },
        "suelo dB|reducción dB" };
    return d;
}

//==============================================================================
class GainFx : public FxBase
{
public:
    GainFx (te::PluginCreationInfo i) : FxBase (i, gainDesc()) {}
    AFO_FX_TYPE ("afoFxGain", gainDesc)
protected:
    void processFx (float* l, float* r, int n) override
    {
        const float g = dbToGain (p (0) + p (4)) * (1.0f - 2.0f * p (2));
        const float pan = p (1) / 100.0f, mono = p (3);
        const float gl = g * juce::jmin (1.0f, 1.0f - pan), gr = g * juce::jmin (1.0f, 1.0f + pan);
        for (int i = 0; i < n; ++i)
        {
            const float m = 0.5f * (l[i] + r[i]);
            l[i] = gl * (l[i] + mono * (m - l[i]));
            r[i] = gr * (r[i] + mono * (m - r[i]));
        }
    }
};

//==============================================================================
class EqFx : public FxBase
{
public:
    EqFx (te::PluginCreationInfo i) : FxBase (i, eqDesc()) {}
    AFO_FX_TYPE ("afoFxEq", eqDesc)

    // Respuesta en frecuencia real de los filtros configurados (dB en 64 puntos de 20 Hz a 20 kHz)
    std::vector<float> extraMeters() override
    {
        std::array<Biquad, 8> f;
        std::array<float, 14> v {};
        for (int i = 0; i < 14; ++i) v[(size_t) i] = target (i);
        const int used = design (f, v.data(), sampleRate);
        std::vector<float> curve (64);
        for (int k = 0; k < 64; ++k)
        {
            const double hz = 20.0 * std::pow (1000.0, k / 63.0);
            double db = v[13];
            for (int j = 0; j < used; ++j) db += f[(size_t) j].magnitudeDb (hz, sampleRate);
            curve[(size_t) k] = (float) db;
        }
        return curve;
    }

protected:
    void prepareFx (double) override { last.fill (-1.0e9f); for (auto& b : bank) b.reset(); }
    void resetFx() override          { for (auto& b : bank) b.reset(); }

    void processFx (float* l, float* r, int n) override
    {
        std::array<float, 14> v {};
        bool changed = false;
        for (int i = 0; i < 14; ++i) { v[(size_t) i] = p (i); changed = changed || v[(size_t) i] != last[(size_t) i]; }
        if (changed)
        {
            std::array<Biquad, 8> f;
            active = design (f, v.data(), sampleRate);
            for (int j = 0; j < active; ++j)        // conserva el estado: solo cambian los coeficientes
            {
                bank[(size_t) j].b0 = f[(size_t) j].b0; bank[(size_t) j].b1 = f[(size_t) j].b1; bank[(size_t) j].b2 = f[(size_t) j].b2;
                bank[(size_t) j].a1 = f[(size_t) j].a1; bank[(size_t) j].a2 = f[(size_t) j].a2;
            }
            last = v;
        }
        const float g = dbToGain (v[13]);
        for (int i = 0; i < n; ++i)
        {
            float a = l[i], b = r[i];
            for (int j = 0; j < active; ++j) { a = bank[(size_t) j].process (a, 0); b = bank[(size_t) j].process (b, 1); }
            l[i] = a * g; r[i] = b * g;
        }
    }

private:
    // Orden fijo de las ranuras: el estado de cada filtro no salta al encender o apagar el paso alto/bajo
    static int design (std::array<Biquad, 8>& f, const float* v, double sr)
    {
        using T = Biquad::Type;
        const bool hp = v[0] > 20.5f, hp24 = v[1] > 0.5f, lp = v[12] < 19900.0f;
        f[0].set (T::highpass, hp ? v[0] : 5.0, 0.7071, 0, sr);
        f[1].set (T::highpass, hp && hp24 ? v[0] : 5.0, 0.7071, 0, sr);
        f[2].set (T::lowShelf, v[2], 0.7071, v[3], sr);
        f[3].set (T::bell, v[4], v[6], v[5], sr);
        f[4].set (T::bell, v[7], v[9], v[8], sr);
        f[5].set (T::highShelf, v[10], 0.7071, v[11], sr);
        f[6].set (T::lowpass, lp ? v[12] : sr * 0.49, 0.7071, 0, sr);
        if (! lp) { f[6].b0 = 1; f[6].b1 = f[6].b2 = f[6].a1 = f[6].a2 = 0; }
        if (! hp)       { f[0].b0 = 1; f[0].b1 = f[0].b2 = f[0].a1 = f[0].a2 = 0; }
        if (! (hp && hp24)) { f[1].b0 = 1; f[1].b1 = f[1].b2 = f[1].a1 = f[1].a2 = 0; }
        return 7;
    }

    std::array<Biquad, 8> bank;
    std::array<float, 14> last {};
    int active = 0;
};

//==============================================================================
class CompressorFx : public FxBase
{
public:
    CompressorFx (te::PluginCreationInfo i) : FxBase (i, compDesc()) {}
    AFO_FX_TYPE ("afoFxCompressor", compDesc)
    bool keyed() const override { return true; }
    std::vector<float> extraMeters() override { return { grMin.exchange (0.0f) }; }
protected:
    void prepareFx (double sr) override { comp.prepare (sr); }
    void resetFx() override { comp.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        const float thr = p (0), ratio = p (1), att = p (2), rel = p (3), knee = p (4), makeup = dbToGain (p (6)), mix = p (7) / 100.0f;
        const bool rms = choice (5) == 1;
        for (int i = 0; i < n; ++i)
        {
            const float g = comp.next (key != nullptr ? key[i] : l[i], key != nullptr ? key[i] : r[i], thr, ratio, knee, att, rel, rms) * makeup;
            l[i] *= (1.0f - mix) + mix * g;
            r[i] *= (1.0f - mix) + mix * g;
        }
        grMin.store (juce::jmin (grMin.load(), comp.grDb));
    }
private:
    Compressor comp;
    std::atomic<float> grMin { 0.0f };
};

//==============================================================================
// AF-15: compresor de bus con detector de pico, rodilla fija de 6 dB y paso alto en la cadena lateral
class GlueFx : public FxBase
{
public:
    GlueFx (te::PluginCreationInfo i) : FxBase (i, glueDesc()) {}
    AFO_FX_TYPE ("afoFxGlue", glueDesc)
    std::vector<float> extraMeters() override { return { grMin.exchange (0.0f) }; }
protected:
    void prepareFx (double sr) override { comp.prepare (sr); lastHz = -1.0f; resetFx(); }
    void resetFx() override { comp.reset(); hp.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        static constexpr float ratios[] { 2.0f, 4.0f, 10.0f };
        static constexpr float attacks[] { 0.1f, 0.3f, 1.0f, 3.0f, 10.0f, 30.0f };
        static constexpr float releases[] { 100.0f, 200.0f, 400.0f, 800.0f, 1200.0f };
        const float thr = p (0), ratio = ratios[juce::jlimit (0, 2, choice (1))];
        const float att = attacks[juce::jlimit (0, 5, choice (2))], rel = releases[juce::jlimit (0, 4, choice (3))];
        const float hz = p (4), makeup = dbToGain (p (5)), mix = p (6) / 100.0f;
        const bool filt = hz > 21.0f;
        if (filt && std::abs (hz - lastHz) > 0.5f) { hp.set (Biquad::Type::highpass, hz, 0.7071, 0.0, sampleRate); lastHz = hz; }
        for (int i = 0; i < n; ++i)
        {
            const float sl = filt ? hp.process (l[i], 0) : l[i], sr = filt ? hp.process (r[i], 1) : r[i];
            const float g = comp.next (sl, sr, thr, ratio, 6.0f, att, rel, false) * makeup;
            l[i] *= (1.0f - mix) + mix * g;
            r[i] *= (1.0f - mix) + mix * g;
        }
        grMin.store (juce::jmin (grMin.load(), comp.grDb));
    }
private:
    Compressor comp;
    Biquad hp;
    float lastHz = -1.0f;
    std::atomic<float> grMin { 0.0f };
};

//==============================================================================
// AF-22: diseñador de transitorios. Dos pares de envolventes enlazadas en estéreo:
//   ataque     = rápida (0,5 ms / 30 ms) frente a lenta (20 ms / 30 ms): solo difieren en el golpe;
//   sostenido  = la misma subida rápida con caída corta (40 ms) frente a larga (500 ms): solo difieren
//                en la cola. La diferencia en dB, escalada por la perilla (±100 % = ±1×, tope ±18 dB),
//                es la ganancia. Al no comparar con un umbral, actúa igual a cualquier nivel.
//   Un golpe nuevo (ataque > 10 dB; la ondulación de una cola no pasa de 5 dB) reinicia el detector de
//   sostenido, y la ganancia baja en 0,1 ms: el realce de la cola anterior no se come el golpe siguiente.
class TransientFx : public FxBase
{
public:
    TransientFx (te::PluginCreationInfo i) : FxBase (i, transientDesc()) {}
    AFO_FX_TYPE ("afoFxTransient", transientDesc)
    std::vector<float> extraMeters() override { return { atkMax.exchange (0.0f), susMax.exchange (0.0f) }; }
protected:
    void prepareFx (double sr) override
    {
        aUpFast = onePole (0.5f, sr); aUpSlow = onePole (20.0f, sr); aDown = onePole (30.0f, sr);
        sUp = onePole (0.5f, sr); sDownFast = onePole (40.0f, sr); sDownSlow = onePole (500.0f, sr);
        gUp = onePole (1.0f, sr); gDown = onePole (0.1f, sr);
        resetFx();
    }
    void resetFx() override { ef = es = sf = ss = 0.0f; gDb = 0.0f; }
    void processFx (float* l, float* r, int n) override
    {
        const float ka = p (0) / 100.0f, ks = p (1) / 100.0f, out = dbToGain (p (2));
        float am = 0.0f, sm = 0.0f;
        for (int i = 0; i < n; ++i)
        {
            const float x = std::max (std::abs (l[i]), std::abs (r[i]));
            ef += (x > ef ? aUpFast : aDown) * (x - ef);
            es += (x > es ? aUpSlow : aDown) * (x - es);
            sf += (x > sf ? sUp : sDownFast) * (x - sf);
            ss += (x > ss ? sUp : sDownSlow) * (x - ss);
            const float atk = std::max (0.0f, gainToDb (ef + 1.0e-6f) - gainToDb (es + 1.0e-6f));
            if (atk > 10.0f) ss = sf;
            const float sus = std::max (0.0f, gainToDb (ss + 1.0e-6f) - gainToDb (sf + 1.0e-6f));
            const float want = juce::jlimit (-18.0f, 18.0f, ka * atk) + juce::jlimit (-18.0f, 18.0f, ks * sus);
            gDb += (want < gDb ? gDown : gUp) * (want - gDb);
            const float g = dbToGain (gDb) * out;
            l[i] *= g; r[i] *= g;
            am = std::max (am, ka * atk); sm = std::max (sm, ks * sus);
        }
        atkMax.store (std::max (atkMax.load(), am)); susMax.store (std::max (susMax.load(), sm));
    }
private:
    float aUpFast = 1, aUpSlow = 1, aDown = 1, sUp = 1, sDownFast = 1, sDownSlow = 1, gUp = 1, gDown = 1;
    float ef = 0, es = 0, sf = 0, ss = 0, gDb = 0;
    std::atomic<float> atkMax { 0.0f }, susMax { 0.0f };
};

//==============================================================================
class LimiterFx : public FxBase
{
public:
    LimiterFx (te::PluginCreationInfo i) : FxBase (i, limiterDesc()) {}
    AFO_FX_TYPE ("afoFxLimiter", limiterDesc)
    std::vector<float> extraMeters() override { return { grMin.exchange (0.0f) }; }
    double getLatencySeconds() override { return lim.la / sampleRate; }     // Tracktion la compensa
protected:
    void prepareFx (double sr) override { lim.prepare (sr, 1.5f); }
    void resetFx() override { lim.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        lim.process (l, r, n, dbToGain (p (0)), dbToGain (p (1)), p (2), choice (3) == 1);
        grMin.store (juce::jmin (grMin.load(), lim.grDb));
    }
private:
    Limiter lim;
    std::atomic<float> grMin { 0.0f };
};

//==============================================================================
class GateFx : public FxBase
{
public:
    GateFx (te::PluginCreationInfo i) : FxBase (i, gateDesc()) {}
    AFO_FX_TYPE ("afoFxGate", gateDesc)
    bool keyed() const override { return true; }
    std::vector<float> extraMeters() override { return { gainToDb (gMin.exchange (1.0f)), gate.open ? 1.0f : 0.0f }; }
protected:
    void prepareFx (double sr) override { gate.prepare (sr); }
    void resetFx() override { gate.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        float lo = 1.0f;
        for (int i = 0; i < n; ++i)
        {
            const float g = gate.next (key != nullptr ? key[i] : l[i], key != nullptr ? key[i] : r[i], p (0), p (1), p (2), p (3), p (4), p (5));
            l[i] *= g; r[i] *= g; lo = juce::jmin (lo, g);
        }
        gMin.store (juce::jmin (gMin.load(), lo));
    }
private:
    Gate gate;
    std::atomic<float> gMin { 1.0f };
};

//==============================================================================
// Tilt EQ compartido (Saturator y master): estantes a 250 Hz y 4 kHz en sentidos opuestos
struct Tilt
{
    Biquad lo, hi;
    float last = 1.0e9f;
    void set (float amount, double sr)          // amount −1..1 → ±6 dB
    {
        if (amount == last) return;
        last = amount;
        Biquad a, b;
        a.set (Biquad::Type::lowShelf, 250, 0.7071, -6.0 * amount, sr);
        b.set (Biquad::Type::highShelf, 4000, 0.7071, 6.0 * amount, sr);
        lo.b0 = a.b0; lo.b1 = a.b1; lo.b2 = a.b2; lo.a1 = a.a1; lo.a2 = a.a2;
        hi.b0 = b.b0; hi.b1 = b.b1; hi.b2 = b.b2; hi.a1 = b.a1; hi.a2 = b.a2;
    }
    float process (float x, int ch) noexcept { return hi.process (lo.process (x, ch), ch); }
};

class SaturatorFx : public FxBase
{
public:
    SaturatorFx (te::PluginCreationInfo i) : FxBase (i, satDesc())
    {
        // La latencia del sobremuestreo no depende de la frecuencia: se conoce antes de initialise().
        // Es fraccional y Tracktion compensa muestras enteras: la parte que falta se añade a la señal
        // procesada (retardo fraccional), así seco, procesado y resto de pistas quedan alineados.
        os = std::make_unique<juce::dsp::Oversampling<float>> (2, 2, juce::dsp::Oversampling<float>::filterHalfBandPolyphaseIIR, true, false);
        const float osLatency = os->getLatencyInSamples();
        latency = std::ceil (osLatency) + 1.0f;
        wetDelay = latency - osLatency;                // entre 1 y 2 muestras (rango útil de Lagrange)
    }
    AFO_FX_TYPE ("afoFxSaturator", satDesc)
    double getLatencySeconds() override { return latency / sampleRate; }

protected:
    void prepareFx (double sr) override
    {
        os->initProcessing ((size_t) chunk);
        for (auto& d : dry) d.prepare (64);
        for (auto& d : wet) d.prepare (16);
        dc.set (Biquad::Type::highpass, 10, 0.7071, 0, sr);
        dc.reset(); tilt.last = 1.0e9f; tilt.set (0, sr); tilt.lo.reset(); tilt.hi.reset();
    }
    void resetFx() override { if (os) os->reset(); for (auto& d : dry) d.clear(); for (auto& d : wet) d.clear(); dc.reset(); tilt.lo.reset(); tilt.hi.reset(); }

    static float shape (int c, float x) noexcept
    {
        if (c == 0) return std::tanh (x);
        if (c == 1) return x / std::sqrt (1.0f + x * x);
        return juce::jlimit (-1.0f, 1.0f, x);
    }
    static float slope (int c, float b) noexcept
    {
        if (c == 0) { const float t = std::tanh (b); return 1.0f - t * t; }
        if (c == 1) return 1.0f / std::pow (1.0f + b * b, 1.5f);
        return 1.0f;
    }

    void processFx (float* l, float* r, int n) override
    {
        const int c = choice (1);
        const float g = dbToGain (p (0)), bias = 0.5f * p (3) / 100.0f, mix = p (4) / 100.0f, out = dbToGain (p (5));
        const float off = shape (c, bias), norm = 1.0f / (g * juce::jmax (0.05f, slope (c, bias)));
        std::array<float, chunk> dl {}, dr {};
        for (int i = 0; i < n; ++i) { dry[0].push (l[i]); dry[1].push (r[i]); }
        for (int i = 0; i < n; ++i)              // seco retrasado lo mismo que el sobremuestreo
        {
            dl[(size_t) i] = dry[0].readLagrange (latency + (float) (n - i));
            dr[(size_t) i] = dry[1].readLagrange (latency + (float) (n - i));
        }
        float* ch[2] = { l, r };
        juce::dsp::AudioBlock<float> block (ch, 2, (size_t) n);
        auto up = os->processSamplesUp (block);
        for (size_t k = 0; k < up.getNumChannels(); ++k)
        {
            auto* x = up.getChannelPointer (k);
            for (size_t i = 0; i < up.getNumSamples(); ++i)
                x[i] = (shape (c, g * x[i] + bias) - off) * norm;
        }
        os->processSamplesDown (block);
        tilt.set (p (2) / 100.0f, sampleRate);
        for (int i = 0; i < n; ++i)
        {
            wet[0].push (l[i]); wet[1].push (r[i]);
            const float wl = tilt.process (dc.process (wet[0].readLagrange (1.0f + wetDelay), 0), 0);
            const float wr = tilt.process (dc.process (wet[1].readLagrange (1.0f + wetDelay), 1), 1);
            l[i] = out * (dl[(size_t) i] + mix * (wl - dl[(size_t) i]));
            r[i] = out * (dr[(size_t) i] + mix * (wr - dr[(size_t) i]));
        }
    }

private:
    std::unique_ptr<juce::dsp::Oversampling<float>> os;
    float latency = 0.0f, wetDelay = 1.0f;     // latency: entera, la que se informa a Tracktion
    std::array<DelayLine, 2> dry, wet;
    Biquad dc;
    Tilt tilt;
};

//==============================================================================
class DelayFx : public FxBase
{
public:
    DelayFx (te::PluginCreationInfo i) : FxBase (i, delayDesc()) {}
    AFO_FX_TYPE ("afoFxDelay", delayDesc)
    double getTailLength() const override { return 10.0; }
    std::vector<float> extraMeters() override { return { (float) (delaySamples / sampleRate * 1000.0) }; }

    // Tiempo de eco en segundos para unos parámetros dados (Libre o figura al tempo)
    static double echoSeconds (int sync, float timeMs, float bpm)
    {
        static constexpr double beats[] = { 0, 2.0, 1.0, 0.75, 0.5, 0.25, 2.0 / 3.0 };
        return sync <= 0 ? timeMs / 1000.0 : beats[juce::jlimit (1, 6, sync)] * 60.0 / juce::jmax (20.0f, bpm);
    }

protected:
    void prepareFx (double sr) override
    {
        for (auto& d : line) d.prepare ((int) (6.1 * sr));
        delaySamples = echoSeconds (target (1) > 0.5f ? juce::roundToInt (target (1)) : 0, target (0), bpm.load()) * sr;
        resetFx();
    }
    void resetFx() override { for (auto& d : line) d.clear(); for (auto& f : hp) f.reset(); for (auto& f : lp) f.reset(); env = 0.0f; }

    void processFx (float* l, float* r, int n) override
    {
        const double want = juce::jlimit (1.0, 6.0 * sampleRate, echoSeconds (choice (1), p (0), bpm.load()) * sampleRate);
        const float fb = p (2) / 100.0f, mix = p (7) / 100.0f, duck = p (6) / 100.0f;
        const bool ping = choice (3) == 1;
        for (int c = 0; c < 2; ++c)
        {
            hp[(size_t) c].set (Biquad::Type::highpass, p (4), 0.7071, 0, sampleRate);
            lp[(size_t) c].set (Biquad::Type::lowpass, p (5), 0.7071, 0, sampleRate);
        }
        const double glide = 1.0 - std::exp (-1.0 / (0.05 * sampleRate));    // cambios de tiempo sin saltos
        const float up = onePole (5.0f, sampleRate), down = onePole (250.0f, sampleRate);
        for (int i = 0; i < n; ++i)
        {
            delaySamples += glide * (want - delaySamples);
            const float d = (float) delaySamples;
            const float el = lp[0].process (hp[0].process (line[0].read (d), 0), 0);
            const float er = lp[1].process (hp[1].process (line[1].read (d), 0), 0);
            const float inL = l[i], inR = r[i];
            if (ping)
            {
                line[0].push (std::tanh (0.5f * (inL + inR) + fb * er));
                line[1].push (std::tanh (fb * el));
            }
            else
            {
                line[0].push (std::tanh (inL + fb * el));
                line[1].push (std::tanh (inR + fb * er));
            }
            const float x = juce::jmax (std::abs (inL), std::abs (inR));
            env += (x > env ? up : down) * (x - env);
            const float dg = 1.0f - duck * juce::jlimit (0.0f, 1.0f, env * 4.0f);
            l[i] = inL * (1.0f - mix) + el * dg * mix;
            r[i] = inR * (1.0f - mix) + er * dg * mix;
        }
    }

private:
    std::array<DelayLine, 2> line;
    std::array<Biquad, 2> hp, lp;
    double delaySamples = 1000.0;
    float env = 0.0f;
};

//==============================================================================
class SpaceFx : public FxBase
{
public:
    SpaceFx (te::PluginCreationInfo i) : FxBase (i, spaceDesc()) {}
    AFO_FX_TYPE ("afoFxSpace", spaceDesc)
    double getTailLength() const override { return 30.0; }

protected:
    static constexpr std::array<float, 6> tapMs { 7.1f, 12.9f, 19.3f, 27.1f, 37.7f, 49.3f };
    static constexpr std::array<float, 6> tapGain { 0.8f, 0.62f, 0.5f, 0.4f, 0.3f, 0.22f };

    void prepareFx (double sr) override { pre.prepare ((int) (0.45 * sr)); fdn.prepare (sr); resetFx(); }
    void resetFx() override { pre.clear(); fdn.reset(); for (auto& f : low) f.reset(); }

    void processFx (float* l, float* r, int n) override
    {
        static constexpr float earlyMul[] = { 1.0f, 0.5f, 0.0f, 0.8f }, diffAdd[] = { 0.0f, 0.0f, 0.25f, 0.1f }, dampMul[] = { 1.0f, 0.85f, 1.4f, 1.0f };
        const int mode = juce::jlimit (0, 3, choice (0));
        const float size = p (1) / 100.0f, preS = p (2) * 0.001f * (float) sampleRate;
        fdn.set (size, p (3), p (5) * dampMul[mode], juce::jmin (1.0f, p (4) / 100.0f + diffAdd[mode]));
        for (auto& f : low) f.set (Biquad::Type::highpass, p (6), 0.7071, 0, sampleRate);
        const float early = p (7) / 100.0f * earlyMul[mode], width = p (8) / 100.0f, mix = p (9) / 100.0f;
        const float tapScale = (0.5f + size) * 0.001f * (float) sampleRate;
        for (int i = 0; i < n; ++i)
        {
            pre.push (0.5f * (l[i] + r[i]));
            float el = 0.0f, er = 0.0f;
            for (size_t k = 0; k < tapMs.size(); ++k)
                ((k & 1) ? er : el) += tapGain[k] * pre.read (preS + tapMs[k] * tapScale);
            float tl, tr;
            fdn.process (pre.read (juce::jmax (1.0f, preS)), tl, tr);
            float wl = low[0].process (tl + early * el, 0), wr = low[1].process (tr + early * er, 0);
            const float m = 0.5f * (wl + wr), s = 0.5f * (wl - wr) * width;
            wl = m + s; wr = m - s;
            l[i] += mix * (wl - l[i]);
            r[i] += mix * (wr - r[i]);
        }
    }

private:
    DelayLine pre;
    Fdn fdn;
    std::array<Biquad, 2> low;
};

//==============================================================================
// Base de las reverbs del Hito 3: FDN de Space, corte de graves, anchura y mezcla seco/húmedo
class TankFx : public FxBase
{
public:
    using FxBase::FxBase;
    double getTailLength() const override { return 30.0; }
protected:
    void prepareTank (double sr) { fdn.prepare (sr); }
    void resetTank() { fdn.reset(); for (auto& f : low) f.reset(); }
    void setLowCut (float hz) { for (auto& f : low) f.set (Biquad::Type::highpass, hz, 0.7071, 0, sampleRate); }
    // tl, tr: salida de la FDN → l, r con anchura y mezcla
    void out (float& l, float& r, float tl, float tr, float width, float mix) noexcept
    {
        float wl = low[0].process (tl, 0), wr = low[1].process (tr, 0);
        const float m = 0.5f * (wl + wr), s = 0.5f * (wl - wr) * width;
        wl = m + s; wr = m - s;
        l += mix * (wl - l);
        r += mix * (wr - r);
    }
    Fdn fdn;
    std::array<Biquad, 2> low;
};

//==============================================================================
// AF-37: la salida de la FDN se transporta (GrainShifter) y vuelve a entrar; un paso alto en el lazo
// evita que se acumulen graves y tanh lo mantiene acotado con Brillo alto
class ShimmerFx : public TankFx
{
public:
    ShimmerFx (te::PluginCreationInfo i) : TankFx (i, shimmerDesc()) {}
    AFO_FX_TYPE ("afoFxShimmer", shimmerDesc)
protected:
    void prepareFx (double sr) override { prepareTank (sr); pre.prepare ((int) (0.3 * sr)); shifter.prepare (sr); resetFx(); }
    void resetFx() override { resetTank(); pre.clear(); shifter.reset(); loopHp.reset(); fb = 0.0f; }
    void processFx (float* l, float* r, int n) override
    {
        static constexpr float semis[] = { 12, 7, 19, 24, -12 };
        const float ratio = std::pow (2.0f, semis[juce::jlimit (0, 4, choice (0))] / 12.0f);
        const float amount = p (1) / 100.0f, preS = p (6) * 0.001f * (float) sampleRate, mix = p (7) / 100.0f;
        fdn.set (p (3) / 100.0f, p (2), p (4), 0.8f);
        setLowCut (p (5));
        loopHp.set (Biquad::Type::highpass, 180.0, 0.7071, 0, sampleRate);
        for (int i = 0; i < n; ++i)
        {
            pre.push (0.5f * (l[i] + r[i]));
            float tl, tr;
            fdn.process (pre.read (juce::jmax (1.0f, preS)) + amount * fb, tl, tr);
            fb = std::tanh (loopHp.process (shifter.process (0.5f * (tl + tr), ratio), 0));
            out (l[i], r[i], tl, tr, 1.0f, mix);
        }
    }
private:
    DelayLine pre;
    GrainShifter shifter;
    Biquad loopHp;
    float fb = 0.0f;
};

//==============================================================================
// AF-38: la FDN con sus 8 líneas moduladas (fases distintas); Grano trocea la cola con granos de
// ventana de Hann al azar (semilla fija: el mismo render siempre); Cinta la pasa por un retardo con
// vaivén y temblor, saturación suave y un paso bajo
class TextureVerbFx : public TankFx
{
public:
    TextureVerbFx (te::PluginCreationInfo i) : TankFx (i, textureDesc()) {}
    AFO_FX_TYPE ("afoFxTextureVerb", textureDesc)
protected:
    void prepareFx (double sr) override
    {
        prepareTank (sr);
        for (auto& t : tape) t.prepare ((int) (0.03 * sr));
        resetFx();
    }
    void resetFx() override
    {
        resetTank();
        for (auto& t : tape) t.clear();
        for (auto& f : tapeLp) f.reset();
        lfo = 0.0; flutter = 0.0; grainPos = 0; grainLen = 0; gap = 0; rng.setSeed (38);
    }
    void processFx (float* l, float* r, int n) override
    {
        const int tex = juce::jlimit (0, 2, choice (0));
        fdn.set (p (2) / 100.0f, p (1), p (6), 0.8f);
        setLowCut (p (7));
        for (auto& f : tapeLp) f.set (Biquad::Type::lowpass, 7000.0, 0.7071, 0, sampleRate);
        const float depth = p (3) / 100.0f * 0.002f * (float) sampleRate;     // hasta ±2 ms por línea
        const double step = p (4) / sampleRate, fstep = 7.0 / sampleRate;
        const float density = p (5), width = p (8) / 100.0f, mix = p (9) / 100.0f;
        for (int i = 0; i < n; ++i)
        {
            lfo += step; lfo -= std::floor (lfo);
            for (int k = 0; k < Fdn::N; ++k)
                fdn.mod[(size_t) k] = depth * (1.0f + (float) std::sin (2.0 * pi * (lfo + 0.137 * k)));
            float tl, tr;
            fdn.process (0.5f * (l[i] + r[i]), tl, tr);
            if (tex == 1)
            {
                const float e = grain (density);
                tl *= e; tr *= e;
            }
            else if (tex == 2)
            {
                flutter += fstep; flutter -= std::floor (flutter);
                const float d = (float) ((0.008 + 0.0015 * (p (3) / 100.0f) * std::sin (2.0 * pi * lfo)
                                          + 0.0002 * std::sin (2.0 * pi * flutter)) * sampleRate);
                tape[0].push (tl); tape[1].push (tr);
                tl = tapeLp[0].process (std::tanh (1.5f * tape[0].read (d)) / 1.5f, 0);
                tr = tapeLp[1].process (std::tanh (1.5f * tape[1].read (d)) / 1.5f, 0);
            }
            out (l[i], r[i], tl, tr, width, mix);
        }
    }
private:
    // Envolvente de granos: Hann de 0,6/densidad s (10–200 ms) y un hueco al azar; entre granos queda un 15 %
    float grain (float density)
    {
        if (grainPos >= grainLen + gap)
        {
            grainLen = juce::jlimit ((int) (0.01 * sampleRate), (int) (0.2 * sampleRate), (int) (0.6 * sampleRate / juce::jmax (1.0f, density)));
            gap = (int) (rng.nextFloat() * 0.8f * (float) grainLen);
            grainPos = 0;
        }
        const int pos = grainPos++;
        if (pos >= grainLen) return 0.15f;
        const float w = std::sin ((float) pi * (float) pos / (float) grainLen);
        return 0.15f + 0.85f * w * w;
    }
    std::array<DelayLine, 2> tape;
    std::array<Biquad, 2> tapeLp;
    double lfo = 0.0, flutter = 0.0;
    int grainPos = 0, grainLen = 0, gap = 0;
    juce::Random rng { 38 };
};

//==============================================================================
// AF-40: FDN de cola larga; congelada, el lazo no pierde nada y la entrada se cierra (20 ms)
class InfinityFx : public TankFx
{
public:
    InfinityFx (te::PluginCreationInfo i) : TankFx (i, infinityDesc()) {}
    AFO_FX_TYPE ("afoFxInfinity", infinityDesc)
    double getTailLength() const override { return 60.0; }
    std::vector<float> extraMeters() override { return { frozen.load() ? 1.0f : 0.0f }; }
protected:
    void prepareFx (double sr) override { prepareTank (sr); resetFx(); }
    void resetFx() override { resetTank(); inGain = 1.0f; }
    void processFx (float* l, float* r, int n) override
    {
        const bool fr = choice (0) == 1;
        fdn.set (p (2) / 100.0f, p (1), p (3), 0.8f);
        if (fr) fdn.freeze();
        setLowCut (p (4));
        const float width = p (5) / 100.0f, mix = p (6) / 100.0f, close = onePole (20.0f, sampleRate);
        for (int i = 0; i < n; ++i)
        {
            inGain += close * ((fr ? 0.0f : 1.0f) - inGain);
            float tl, tr;
            fdn.process (inGain * 0.5f * (l[i] + r[i]), tl, tr);
            out (l[i], r[i], tl, tr, width, mix);
        }
        frozen.store (fr);
    }
private:
    float inGain = 1.0f;
    std::atomic<bool> frozen { false };
};

//==============================================================================
// AF-57: búfer circular de 6 s (mono) y hasta 32 granos con ventana de Hann. Cada grano lleva su
// distancia a la escritura («back»): avanza 1 − ratio por muestra (al revés, 1 + ratio); congelado,
// la escritura se para. Azar con semilla fija: el mismo render siempre
class GranularFx : public FxBase
{
public:
    GranularFx (te::PluginCreationInfo i) : FxBase (i, granularDesc()) {}
    AFO_FX_TYPE ("afoFxGranular", granularDesc)
    double getTailLength() const override { return 3.0; }
    std::vector<float> extraMeters() override { return { (float) active.load() }; }
protected:
    void prepareFx (double sr) override { buf.assign ((size_t) (6.0 * sr), 0.0f); resetFx(); }
    void resetFx() override
    {
        std::fill (buf.begin(), buf.end(), 0.0f);
        for (auto& g : grains) g.on = false;
        w = 0; untilNext = 0; rng.setSeed (57);
    }
    void processFx (float* l, float* r, int n) override
    {
        const float density = juce::jmax (1.0f, p (1)), size = p (0) * 0.001f;
        const bool frozen = choice (8) == 1;
        const float mix = p (9) / 100.0f, norm = 1.0f / std::sqrt (juce::jmax (1.0f, density * size * 0.5f));
        const int B = (int) buf.size();
        int count = 0;
        for (int i = 0; i < n; ++i)
        {
            if (! frozen) { buf[(size_t) w] = 0.5f * (l[i] + r[i]); if (++w >= B) w = 0; }
            if (--untilNext <= 0)
            {
                spawn (size, norm, frozen);
                untilNext = juce::jmax (1, (int) (sampleRate / density * (0.5f + rng.nextFloat())));
            }
            float gl = 0.0f, gr = 0.0f;
            for (auto& g : grains)
            {
                if (! g.on) continue;
                double pos = (double) w - g.back;
                while (pos < 0) pos += B;
                const int a = (int) pos % B, b = (a + 1) % B;
                const float f = (float) (pos - std::floor (pos));
                const float x = buf[(size_t) a] + f * (buf[(size_t) b] - buf[(size_t) a]);
                const float s = std::sin ((float) pi * (float) g.age / (float) g.len);
                gl += s * s * x * g.gl; gr += s * s * x * g.gr;
                g.back += (frozen ? 0.0 : 1.0) + (g.rev ? g.ratio : -g.ratio);
                if (++g.age >= g.len) g.on = false;
            }
            l[i] += mix * (gl - l[i]);
            r[i] += mix * (gr - r[i]);
        }
        for (auto& g : grains) count += g.on ? 1 : 0;
        active.store (count);
    }
private:
    struct Grain { bool on = false, rev = false; double back = 0, ratio = 1; int age = 0, len = 1; float gl = 0, gr = 0; };
    void spawn (float size, float norm, bool frozen)
    {
        Grain* g = nullptr;
        for (auto& x : grains) if (! x.on) { g = &x; break; }
        if (g == nullptr) return;                       // 32 sonando: este se salta
        g->len = juce::jmax (16, (int) (size * sampleRate));
        g->ratio = std::pow (2.0, (p (2) + (2.0f * rng.nextFloat() - 1.0f) * p (3)) / 12.0);
        g->rev = rng.nextFloat() * 100.0f < p (6);
        const double B = (double) buf.size();
        // Hacia delante la lectura se acerca a la escritura: que no la alcance antes de acabar
        const double ahead = g->rev ? 0.0 : (frozen ? g->ratio : g->ratio - 1.0) * g->len;
        const double behind = g->rev ? (frozen ? g->ratio : 1.0 + g->ratio) * g->len : 0.0;
        double back = (p (4) + rng.nextFloat() * p (5)) * 0.001 * sampleRate;
        back = juce::jlimit (4.0 + juce::jmax (0.0, ahead), juce::jmax (4.0 + ahead, B - 8.0 - behind), back);
        g->back = back; g->age = 0;
        const float pan = (2.0f * rng.nextFloat() - 1.0f) * p (7) / 100.0f;
        g->gl = norm * (1.0f - juce::jmax (0.0f, pan));
        g->gr = norm * (1.0f + juce::jmin (0.0f, pan));
        g->on = true;
    }
    std::vector<float> buf;
    std::array<Grain, 32> grains;
    int w = 0, untilNext = 0;
    juce::Random rng { 57 };
    std::atomic<int> active { 0 };
};

//==============================================================================
// AF-58: STFT de N = 2048 con ventana de Hann en análisis y síntesis y salto N/4 (la suma de las
// ventanas² es 1,5). Latencia N muestras, informada a Tracktion; el seco va retrasado lo mismo
class SpectralFx : public FxBase
{
public:
    SpectralFx (te::PluginCreationInfo i) : FxBase (i, spectralDesc()) {}
    AFO_FX_TYPE ("afoFxSpectral", spectralDesc)
    double getLatencySeconds() override { return N / sampleRate; }
    double getTailLength() const override { return 0.1; }
    static constexpr int order = 11, N = 1 << order, hop = N / 4, bins = N / 2 + 1;
protected:
    void prepareFx (double) override
    {
        fft = std::make_unique<juce::dsp::FFT> (order);
        win.resize (N);
        for (int i = 0; i < N; ++i) win[(size_t) i] = 0.5f - 0.5f * std::cos (2.0f * (float) pi * (float) i / (float) N);
        frame.assign (2 * N, 0.0f);
        // Escala de ida y vuelta de la FFT de JUCE, medida (no supuesta)
        frame[0] = 1.0f;
        fft->performRealOnlyForwardTransform (frame.data());
        fft->performRealOnlyInverseTransform (frame.data());
        scale = 1.0f / (frame[0] * 1.5f);
        for (auto& c : ch) { c.in.assign (N, 0.0f); c.out.assign (N, 0.0f); c.dry.assign (N, 0.0f); c.mag.assign (bins, 0.0f); c.ph.assign (bins, 0.0f); }
        resetFx();
    }
    void resetFx() override
    {
        for (auto& c : ch)
        {
            std::fill (c.in.begin(), c.in.end(), 0.0f); std::fill (c.out.begin(), c.out.end(), 0.0f);
            std::fill (c.dry.begin(), c.dry.end(), 0.0f); std::fill (c.mag.begin(), c.mag.end(), 0.0f);
            std::fill (c.ph.begin(), c.ph.end(), 0.0f);
        }
        for (auto& c : ch) c.frames = 0;
        w = 0; count = 0; wasFrozen = false; rng.setSeed (58);
    }
    void processFx (float* l, float* r, int n) override
    {
        const float mix = p (4) / 100.0f;
        float* io[2] = { l, r };
        for (int i = 0; i < n; ++i)
        {
            for (int c = 0; c < 2; ++c)
            {
                auto& s = ch[(size_t) c];
                const float x = io[c][i];
                const float wet = s.out[(size_t) w], dry = s.dry[(size_t) w];
                s.out[(size_t) w] = 0.0f;
                s.in[(size_t) w] = x; s.dry[(size_t) w] = x;
                io[c][i] = dry + mix * (wet - dry);
            }
            if (++w >= N) w = 0;
            if (++count >= hop) { count = 0; for (int c = 0; c < 2; ++c) doFrame (ch[(size_t) c]); wasFrozen = choice (0) == 4; }
        }
    }
private:
    struct Chan { std::vector<float> in, out, dry, mag, ph; int frames = 0; };
    void doFrame (Chan& s)
    {
        const int mode = juce::jlimit (0, 4, choice (0));
        const float amount = p (1) / 100.0f;
        for (int i = 0; i < N; ++i) frame[(size_t) i] = s.in[(size_t) ((w + i) % N)] * win[(size_t) i];
        std::fill (frame.begin() + N, frame.end(), 0.0f);
        fft->performRealOnlyForwardTransform (frame.data());
        const float ref = 0.25f * N;                    // pico de un seno de amplitud 1 con Hann
        const float thr = dbToGain (p (2)) * ref;
        const bool freezeNow = mode == 4, capture = freezeNow && ! wasFrozen;
        std::array<float, 2>* bin = reinterpret_cast<std::array<float, 2>*> (frame.data());
        for (int k = 0; k < bins; ++k)
        {
            const float re = bin[k][0], im = bin[k][1];
            float m = std::sqrt (re * re + im * im), ph = std::atan2 (im, re);
            if (mode == 0)
            {
                const float a = 0.97f * amount;
                m = a * s.mag[(size_t) k] + (1.0f - a) * m;
                s.mag[(size_t) k] = m;
            }
            else if (mode == 1 || mode == 2)
            {
                const float ph2 = mode == 1 ? 0.0f : (float) (2.0 * pi) * rng.nextFloat();
                const float mr = (1.0f - amount) * re + amount * m * std::cos (ph2), mi = (1.0f - amount) * im + amount * m * std::sin (ph2);
                m = std::sqrt (mr * mr + mi * mi); ph = std::atan2 (mi, mr);
            }
            else if (mode == 3)
            {
                if (m < thr) m = 0.0f;
            }
            else
            {
                if (capture) { s.mag[(size_t) k] = m; s.ph[(size_t) k] = ph; }
                s.ph[(size_t) k] += (float) (2.0 * pi * k * hop / N);
                s.ph[(size_t) k] = std::remainder (s.ph[(size_t) k], (float) (2.0 * pi));
                m = s.mag[(size_t) k]; ph = s.ph[(size_t) k];
            }
            spec[(size_t) k] = { m * std::cos (ph), m * std::sin (ph) };
        }
        // Desplazar «shift» franjas: la nueva frecuencia avanza shift·hop/N vueltas más en cada salto
        // (con hop = N/4, un cuarto de vuelta por franja); sin ese giro saldría en múltiplos de sr/hop
        const int shift = juce::roundToInt (p (3) / (sampleRate / N));
        const int quarter = ((shift % 4) * (s.frames % 4) % 4 + 4) % 4;
        s.frames = (s.frames + 1) % 4;
        for (int k = 0; k < bins; ++k)
        {
            const int src = k - shift;
            const bool ok = src >= 0 && src < bins;
            const float re = ok ? spec[(size_t) src][0] : 0.0f, im = ok ? spec[(size_t) src][1] : 0.0f;
            bin[k][0] = quarter == 0 ? re : quarter == 1 ? -im : quarter == 2 ? -re : im;
            bin[k][1] = quarter == 0 ? im : quarter == 1 ? re : quarter == 2 ? -im : -re;
        }
        bin[0][1] = 0.0f; bin[bins - 1][1] = 0.0f;
        for (int k = 1; k < N / 2; ++k) { bin[N - k][0] = bin[k][0]; bin[N - k][1] = -bin[k][1]; }
        fft->performRealOnlyInverseTransform (frame.data());
        for (int i = 0; i < N; ++i) s.out[(size_t) ((w + i) % N)] += frame[(size_t) i] * win[(size_t) i] * scale;
    }
    std::unique_ptr<juce::dsp::FFT> fft;
    std::vector<float> win, frame;
    std::array<std::array<float, 2>, bins> spec {};
    std::array<Chan, 2> ch;
    float scale = 1.0f;
    int w = 0, count = 0;
    bool wasFrozen = false;
    juce::Random rng { 58 };
};

//==============================================================================
// AF-43: una línea mono con hasta 8 lecturas a distancias iguales; el último eco realimenta la línea
class MultiTapFx : public FxBase
{
public:
    MultiTapFx (te::PluginCreationInfo i) : FxBase (i, multitapDesc()) {}
    AFO_FX_TYPE ("afoFxMultiTap", multitapDesc)
    double getTailLength() const override { return 20.0; }
    std::vector<float> extraMeters() override { return { (float) (spacing / sampleRate * 1000.0) }; }

    static constexpr double maxSeconds = 12.0;      // el último eco nunca pasa de aquí
    static double spacingSeconds (int sync, float timeMs, float bpm)
    {
        static constexpr double beats[] = { 0, 1.0, 0.75, 0.5, 0.25, 1.0 / 3.0 };
        return sync <= 0 ? timeMs / 1000.0 : beats[juce::jlimit (1, 5, sync)] * 60.0 / juce::jmax (20.0f, bpm);
    }

protected:
    void prepareFx (double sr) override
    {
        line.prepare ((int) ((maxSeconds + 0.1) * sr));
        spacing = want (sr, tapCount (target (2)));
        resetFx();
    }
    void resetFx() override { line.clear(); for (auto& f : hp) f.reset(); for (auto& f : lp) f.reset(); }

    void processFx (float* l, float* r, int n) override
    {
        const int taps = tapCount (p (2)), shape = juce::jlimit (0, 2, choice (3));
        const double goal = want (sampleRate, taps);
        const float dec = p (4) / 100.0f, spread = p (5) / 100.0f, fb = p (6) / 100.0f, mix = p (9) / 100.0f;
        std::array<float, 8> g {}, gl {}, gr {};
        for (int k = 0; k < taps; ++k)
        {
            const int e = shape == 0 ? k : shape == 1 ? taps - 1 - k : 0;
            g[(size_t) k] = std::pow (dec, (float) e);
            const float pos = (k % 2 == 0 ? -1.0f : 1.0f) * spread;     // el primero a la izquierda
            gl[(size_t) k] = g[(size_t) k] * (1.0f - juce::jmax (0.0f, pos));
            gr[(size_t) k] = g[(size_t) k] * (1.0f + juce::jmin (0.0f, pos));
        }
        for (int c = 0; c < 2; ++c)
        {
            hp[(size_t) c].set (Biquad::Type::highpass, p (7), 0.7071, 0, sampleRate);
            lp[(size_t) c].set (Biquad::Type::lowpass, p (8), 0.7071, 0, sampleRate);
        }
        const double glide = 1.0 - std::exp (-1.0 / (0.05 * sampleRate));
        for (int i = 0; i < n; ++i)
        {
            spacing += glide * (goal - spacing);
            float wl = 0.0f, wr = 0.0f, last = 0.0f;
            for (int k = 0; k < taps; ++k)
            {
                const float x = line.read ((float) (spacing * (k + 1)));
                wl += gl[(size_t) k] * x; wr += gr[(size_t) k] * x;
                if (k == taps - 1) last = g[(size_t) k] * x;
            }
            line.push (std::tanh (0.5f * (l[i] + r[i]) + fb * last));
            wl = lp[0].process (hp[0].process (wl, 0), 0);
            wr = lp[1].process (hp[1].process (wr, 0), 0);
            l[i] = l[i] * (1.0f - mix) + wl * mix;
            r[i] = r[i] * (1.0f - mix) + wr * mix;
        }
    }

private:
    // «Ecos» es una lista 1..8 guardada como índice 0..7
    static int tapCount (float v) { return juce::jlimit (1, 8, juce::roundToInt (v) + 1); }
    double want (double sr, int taps) const
    {
        const double s = spacingSeconds (juce::roundToInt (target (1)), target (0), bpm.load());
        return juce::jlimit (1.0, maxSeconds * sr / juce::jmax (1, taps), s * sr);
    }
    DelayLine line;
    std::array<Biquad, 2> hp, lp;
    double spacing = 12000.0;
};

//==============================================================================
// AF-55: compuerta rítmica. El paso sale de la posición en la canción (songPos) y del tempo, así que
// el patrón cae siempre en la rejilla, también al exportar o al empezar a reproducir a mitad
class TranceGateFx : public FxBase
{
public:
    TranceGateFx (te::PluginCreationInfo i) : FxBase (i, tranceDesc()) {}
    AFO_FX_TYPE ("afoFxTranceGate", tranceDesc)
    std::vector<float> extraMeters() override { return { (float) (step.load() + 1) }; }

    // 16 pasos por patrón, el primero en el bit más alto
    static constexpr std::array<uint16_t, 8> patterns {
        0b1111111111111111, 0b1010101010101010, 0b1000100010001000, 0b1011011010110110,
        0b1011101110111011, 0b0010001000100010, 0b1001001010010010, 0b0110011001100110 };
    static bool on (int pattern, int s) { return (patterns[(size_t) juce::jlimit (0, 7, pattern)] >> (15 - (s & 15))) & 1; }

protected:
    void resetFx() override { env = { 1.0f, 1.0f }; }
    void processFx (float* l, float* r, int n) override
    {
        static constexpr double perBeat[] = { 2.0, 4.0, 8.0 };
        const int pat = choice (0), alt = choice (6);
        const double stepsPerSec = juce::jmax (20.0f, bpm.load()) / 60.0 * perBeat[juce::jlimit (0, 2, choice (1))];
        const double len = p (2) / 100.0;
        const float depth = p (3) / 100.0f, mix = p (7) / 100.0f;
        const float up = onePole (p (4), sampleRate), down = onePole (p (5), sampleRate);
        int s = 0;
        for (int i = 0; i < n; ++i)
        {
            const double pos = (songPos + i / sampleRate) * stepsPerSec + 1e-9;
            const double fl = std::floor (pos);
            s = (int) ((int64_t) fl % 16);
            const bool open = on (pat, s) && pos - fl < len;
            for (int c = 0; c < 2; ++c)
            {
                const bool o = open && (alt == 0 || (s % 2) == c);
                const float t = o ? 1.0f : 0.0f;
                env[(size_t) c] += (t > env[(size_t) c] ? up : down) * (t - env[(size_t) c]);
            }
            l[i] *= 1.0f - mix * depth * (1.0f - env[0]);
            r[i] *= 1.0f - mix * depth * (1.0f - env[1]);
        }
        step.store (s);
    }
private:
    std::array<float, 2> env { 1.0f, 1.0f };
    std::atomic<int> step { 0 };
};

//==============================================================================
class AnalyzerFx : public FxBase
{
public:
    AnalyzerFx (te::PluginCreationInfo i) : FxBase (i, analyzerDesc()) { ownsScope = true; }
    AFO_FX_TYPE ("afoFxAnalyzer", analyzerDesc)
    std::vector<float> extraMeters() override
    {
        static constexpr float slopes[] = { 0.0f, 3.0f, 4.5f };
        return spectrum (64, slopes[juce::jlimit (0, 2, juce::roundToInt (target (1)))], target (0) / 100.0f);
    }
protected:
    void processFx (float* l, float* r, int n) override
    {
        std::array<float, chunk> x {};
        const int ch = choice (2);
        for (int i = 0; i < n; ++i)
            x[(size_t) i] = ch == 1 ? l[i] : ch == 2 ? r[i] : ch == 4 ? 0.5f * (l[i] - r[i]) : 0.5f * (l[i] + r[i]);
        scope.push (x.data(), nullptr, n);
    }
};

//==============================================================================
class StripFx : public FxBase
{
public:
    StripFx (te::PluginCreationInfo i) : FxBase (i, stripDesc()) {}
    AFO_FX_TYPE ("afoFxStrip", stripDesc)
    std::vector<float> extraMeters() override { return { grMin.exchange (0.0f), gate.open ? 1.0f : 0.0f }; }
protected:
    void prepareFx (double sr) override { comp.prepare (sr); gate.prepare (sr); for (auto& b : eq) b.reset(); }
    void resetFx() override { comp.reset(); gate.reset(); for (auto& b : eq) b.reset(); }
    void processFx (float* l, float* r, int n) override
    {
        using T = Biquad::Type;
        const bool hp = p (0) > 20.5f, gateOn = p (1) > -79.5f, compOn = p (6) < -0.05f;
        eq[0].set (T::highpass, hp ? p (0) : 5.0, 0.7071, 0, sampleRate);
        eq[1].set (T::lowShelf, 100, 0.7071, p (2), sampleRate);
        eq[2].set (T::bell, p (3), 0.9, p (4), sampleRate);
        eq[3].set (T::highShelf, 8000, 0.7071, p (5), sampleRate);
        const float k = 1.0f + 4.0f * p (10) / 100.0f, out = dbToGain (p (11));
        for (int i = 0; i < n; ++i)
        {
            float a = l[i], b = r[i];
            if (hp) { a = eq[0].process (a, 0); b = eq[0].process (b, 1); }
            if (gateOn) { const float g = gate.next (a, b, p (1), -60, 0.5f, 30, 150, 4); a *= g; b *= g; }
            for (int j = 1; j < 4; ++j) { a = eq[(size_t) j].process (a, 0); b = eq[(size_t) j].process (b, 1); }
            if (compOn) { const float g = comp.next (a, b, p (6), p (7), 6, p (8), p (9), false); a *= g; b *= g; }
            if (k > 1.001f) { a = std::tanh (k * a) / k; b = std::tanh (k * b) / k; }
            l[i] = a * out; r[i] = b * out;
        }
        grMin.store (juce::jmin (grMin.load(), compOn ? comp.grDb : 0.0f));
    }
private:
    std::array<Biquad, 4> eq;
    Compressor comp;
    Gate gate;
    std::atomic<float> grMin { 0.0f };
};

//==============================================================================
// De-esser de banda dividida: un paso banda detecta la sibilancia (envolvente rápida); por encima
// del umbral se resta de la señal parte de esa misma banda (modo Banda) o se baja todo (Ancha).
class DeEsserFx : public FxBase
{
public:
    DeEsserFx (te::PluginCreationInfo i) : FxBase (i, deesserDesc()) {}
    AFO_FX_TYPE ("afoFxDeEsser", deesserDesc)
    std::vector<float> extraMeters() override { return { grMin.exchange (0.0f) }; }
protected:
    void prepareFx (double sr) override { att = rel = {}; lastF = lastQ = -1.0f; band.reset(); env = 0.0f; gr = 0.0f; (void) sr; }
    void resetFx() override { band.reset(); env = 0.0f; gr = 0.0f; }
    void processFx (float* l, float* r, int n) override
    {
        const float f = p (0), q = p (1), thr = p (2), range = p (3);
        const bool wide = choice (4) == 1, listen = choice (5) == 1;
        if (f != lastF || q != lastQ)
        {
            Biquad b; b.set (Biquad::Type::bandpass, f, q, 0, sampleRate);
            band.b0 = b.b0; band.b1 = b.b1; band.b2 = b.b2; band.a1 = b.a1; band.a2 = b.a2;
            lastF = f; lastQ = q;
        }
        const float ca = att.get (0.5f, sampleRate), cr = rel.get (60.0f, sampleRate);
        float lo = 0.0f;
        for (int i = 0; i < n; ++i)
        {
            const float bl = band.process (l[i], 0), br = band.process (r[i], 1);
            const float level = std::max (std::abs (bl), std::abs (br));
            env += (level > env ? ca : cr) * (level - env);
            const float over = gainToDb (env) - thr;
            const float target = over > 0.0f ? std::max (range, -0.75f * over) : 0.0f;   // ratio 4:1 con tope
            gr += (target < gr ? ca : cr) * (target - gr);
            const float g = dbToGain (gr);
            if (listen)          { l[i] = bl; r[i] = br; }
            else if (wide)       { l[i] *= g; r[i] *= g; }
            else                 { l[i] += (g - 1.0f) * bl; r[i] += (g - 1.0f) * br; }
            lo = std::min (lo, gr);
        }
        grMin.store (std::min (grMin.load(), lo));
    }
private:
    Biquad band;
    Coef att, rel;
    float env = 0.0f, gr = 0.0f, lastF = -1.0f, lastQ = -1.0f;
    std::atomic<float> grMin { 0.0f };
};

//==============================================================================
// Detector de tono compartido (Tune, Harmonizer): YIN sobre la señal mono pasada a ~24 kHz, cada
// ~5 ms. `push` devuelve true cuando hay lectura nueva en `midi` (<= 0 = sin tono); en el arranque de
// una nota no la hay: la ventana aún empieza en silencio y la lectura saldría torcida.
struct PitchTracker
{
    void prepare (double sr)
    {
        dec = juce::jmax (1, (int) std::round (sr / 24000.0));
        dsr = sr / dec;
        aa.set (Biquad::Type::lowpass, juce::jmin (5000.0, 0.4 * dsr), 0.7071, 0, sr);
        reset();
    }
    void reset()
    {
        aa.reset(); std::fill (ring.begin(), ring.end(), 0.0f);
        rw = 0; decCount = 0; hopCount = 0; midi = 0.0f;
    }
    bool push (float mono, float fLo, float fHi)
    {
        const float m = aa.process (mono, 0);
        if (++decCount < dec) return false;
        decCount = 0;
        ring[(size_t) rw] = m; rw = (rw + 1) & (ringSize - 1);
        if (++hopCount < hop) return false;
        hopCount = 0;
        return analyse (fLo, fHi);
    }
    float midi = 0.0f;

private:
    bool analyse (float fLo, float fHi)
    {
        const int tauMin = juce::jmax (2, (int) std::floor (dsr / fHi)), tauMax = juce::jmin (maxTau, (int) std::ceil (dsr / fLo));
        const int w = yinWin;
        std::array<float, yinWin + maxTau + 2> x {};
        const int len = w + tauMax + 1;
        double energy = 0.0;
        for (int j = 0; j < len; ++j)
        {
            x[(size_t) j] = ring[(size_t) ((rw - len + j + 4 * ringSize) & (ringSize - 1))];
            if (j < w) energy += (double) x[(size_t) j] * x[(size_t) j];
        }
        const float rmsDb = gainToDb ((float) std::sqrt (energy / w) * 1.41421356f);
        // Arranque de una nota (lo más antiguo 6 dB por debajo de lo más nuevo): se espera a que la
        // ventana entera tenga la nota; con la histéresis una nota equivocada se quedaría fija
        double eOld = 0.0, eNew = 0.0;
        for (int j = 0; j < w / 4; ++j)
        {
            eOld += (double) x[(size_t) j] * x[(size_t) j];
            eNew += (double) x[(size_t) (len - 1 - j)] * x[(size_t) (len - 1 - j)];
        }
        if (rmsDb > -45.0f && eOld < 0.25 * eNew)
            return false;
        float tauF = -1.0f;
        if (rmsDb > -45.0f)
        {
            std::array<float, maxTau + 2> d {};
            double run = 0.0;
            for (int tau = 1; tau <= tauMax; ++tau)
            {
                double s = 0.0;
                for (int j = 0; j < w; ++j) { const float e = x[(size_t) j] - x[(size_t) (j + tau)]; s += (double) e * e; }
                run += s;
                d[(size_t) tau] = run > 0.0 ? (float) (s * tau / run) : 1.0f;     // diferencia normalizada acumulada
            }
            for (int tau = tauMin; tau < tauMax; ++tau)
                if (d[(size_t) tau] < 0.15f)
                {
                    while (tau + 1 < tauMax && d[(size_t) (tau + 1)] < d[(size_t) tau]) ++tau;
                    const float a = d[(size_t) (tau - 1)], b = d[(size_t) tau], c = d[(size_t) (tau + 1)];
                    const float den = a - 2.0f * b + c;
                    tauF = (float) tau + (std::abs (den) > 1e-9f ? 0.5f * (a - c) / den : 0.0f);
                    break;
                }
        }
        midi = tauF > 0.0f ? 69.0f + 12.0f * std::log2 ((float) dsr / tauF / 440.0f) : 0.0f;
        return true;
    }

    static constexpr int ringSize = 2048, yinWin = 512, maxTau = 420, hop = 128;
    Biquad aa;
    std::array<float, ringSize> ring {};
    int dec = 2, rw = 0, decCount = 0, hopCount = 0;
    double dsr = 24000.0;
};

// Rango de búsqueda según la voz (Aguda, Media, Grave)
static constexpr float voiceLoHz[3] = { 140.0f, 85.0f, 60.0f }, voiceHiHz[3] = { 1100.0f, 700.0f, 420.0f };

//==============================================================================
// Afinador en tiempo real. Detección: YIN sobre la señal mono pasada a ~24 kHz, cada ~5 ms.
// Corrección: desplazador de tono de dos lecturas con ventanas sin² (sumadas = 1) sobre una línea de
// retardo de 30 ms; la desviación hasta la nota de la escala se alcanza con la constante de tiempo
// «Velocidad». Latencia fija de media ventana (Tracktion la compensa).
class TuneFx : public FxBase
{
public:
    TuneFx (te::PluginCreationInfo i) : FxBase (i, tuneDesc()) {}
    AFO_FX_TYPE ("afoFxTune", tuneDesc)
    double getLatencySeconds() override { return 0.5 * win / sampleRate; }
    std::vector<float> extraMeters() override { return { detMidi.load(), tgtMidi.load(), shiftCents.load() }; }

    // Nota permitida más cercana a `midi` (float) en la escala de tónica `key`
    static int nearestInScale (float midi, int key, int scale)
    {
        static constexpr int masks[6] = { 0xFFF, 0xAB5, 0x5AD, 0x9AD, 0x295, 0x4A9 };   // bit k = semitono k
        const int mask = masks[juce::jlimit (0, 5, scale)];
        const int base = (int) std::floor (midi);
        int best = base; float bd = 1e9f;
        for (int n = base - 6; n <= base + 7; ++n)
        {
            const int rel = ((n - key) % 12 + 12) % 12;
            if (! (mask >> rel & 1)) continue;
            const float d = std::abs ((float) n - midi);
            if (d < bd) { bd = d; best = n; }
        }
        return best;
    }

protected:
    void prepareFx (double sr) override
    {
        win = juce::jmax (256, (int) std::round (0.030 * sr));
        line[0].prepare (win + 8); line[1].prepare (win + 8);
        tracker.prepare (sr);
        resetFx();
    }
    void resetFx() override
    {
        line[0].clear(); line[1].clear(); tracker.reset();
        phase = 0.5f; shift = 0.0f; want = 0.0f;
        curNote = -1; held = 0; voiced = false;
        detMidi.store (0.0f); tgtMidi.store (0.0f); shiftCents.store (0.0f);
    }

    void processFx (float* l, float* r, int n) override
    {
        const int key = choice (0), scale = choice (1), range = choice (5);
        const float speed = p (2), human = p (3) / 100.0f, amount = p (4) / 100.0f, mix = p (6) / 100.0f;
        const int rg = juce::jlimit (0, 2, range);
        for (int i = 0; i < n; ++i)
        {
            // --- detección (mono, diezmada) ---
            if (tracker.push (0.5f * (l[i] + r[i]), voiceLoHz[rg], voiceHiHz[rg]))
                detect (tracker.midi, key, scale, amount);
            // --- corrección: la desviación sigue a la deseada con la constante de tiempo elegida ---
            float tc = voiced ? speed * (held > holdSamples ? 1.0f + 3.0f * human : 1.0f) : 30.0f;
            const float c = tc <= 0.5f ? 1.0f : onePole (tc, sampleRate);
            shift += c * (want - shift);
            ++held;
            const float ratio = std::exp2 (shift / 12.0f);
            if (std::abs (shift) < 0.005f)        // en reposo: una sola lectura a media ventana (sin filtro peine)
            {
                const float to = phase < 0.25f || phase >= 0.75f ? (phase < 0.5f ? 0.0f : 1.0f) : 0.5f;
                phase += juce::jlimit (-0.0002f, 0.0002f, to - phase);
            }
            else
                phase += (1.0f - ratio) / (float) win;
            phase -= std::floor (phase);
            const float ph2 = phase + 0.5f - std::floor (phase + 0.5f);
            const float w1 = std::sin (juce::MathConstants<float>::pi * phase), g1 = w1 * w1, g2 = 1.0f - g1;
            const float d1 = 1.0f + phase * (float) win, d2 = 1.0f + ph2 * (float) win, dd = 1.0f + 0.5f * (float) win;
            for (int ch = 0; ch < 2; ++ch)
            {
                float* x = ch == 0 ? l : r;
                auto& ln = line[(size_t) ch];
                ln.push (x[i]);
                const float wet = g1 * ln.read (d1) + g2 * ln.read (d2);
                x[i] = mix * wet + (1.0f - mix) * ln.read (dd);
            }
        }
        shiftCents.store (shift * 100.0f);
    }

private:
    void detect (float midi, int key, int scale, float amount)
    {
        if (midi <= 0.0f)
        {
            voiced = false; want = 0.0f; curNote = -1;
            detMidi.store (0.0f); tgtMidi.store (0.0f);
            return;
        }
        int note = nearestInScale (midi, key, scale);
        if (curNote >= 0 && std::abs (midi - (float) curNote) < 0.65f && nearestInScale ((float) curNote, key, scale) == curNote)
            note = curNote;                        // histéresis: no salta de nota en la frontera
        if (note != curNote) { curNote = note; held = 0; }
        voiced = true;
        want = juce::jlimit (-12.0f, 12.0f, ((float) note - midi) * amount);
        detMidi.store (midi); tgtMidi.store ((float) note);
    }

    std::array<DelayLine, 2> line;
    PitchTracker tracker;
    int win = 1440, curNote = -1;
    int64_t held = 0;
    float phase = 0.5f, shift = 0.0f, want = 0.0f;
    bool voiced = false;
    static constexpr int64_t holdSamples = 6000;   // ~125 ms: a partir de aquí es una nota larga
    std::atomic<float> detMidi { 0.0f }, tgtMidi { 0.0f }, shiftCents { 0.0f };
};

//==============================================================================
// Harmonizer (AF-65): una o dos voces de armonía desplazadas de tono a partir de la voz en mono, con
// un desplazador de dos lecturas sincronizado con el tono: la separación entre lecturas (media
// ventana, ~25 ms) es un número entero de periodos de la nota detectada, así que las dos se suman en
// fase y no hay filtro peine (con una ventana fija, una 8ª daba picos a 40–77 cents de la nota). En la escala: se detecta la nota que se canta (el mismo
// YIN que el afinador), se toma la nota de la escala más cercana y se sube o baja N grados de la
// escala; la voz de armonía va a esa nota exacta, así que sale afinada aunque la voz principal no lo
// esté. Fijo: semitonos constantes, sin detección. Latencia fija de media ventana (la voz original se
// retrasa lo mismo y Tracktion compensa el total).
class HarmonizerFx : public FxBase
{
public:
    HarmonizerFx (te::PluginCreationInfo i) : FxBase (i, harmonizerDesc()) {}
    AFO_FX_TYPE ("afoFxHarmonizer", harmonizerDesc)
    double getLatencySeconds() override { return 0.5 * (double) win / sampleRate; }
    std::vector<float> extraMeters() override { return { detMidi.load(), tgt[0].load(), tgt[1].load() }; }

    // Desplazador de dos lecturas (ventanas sin², sumadas = 1) cuya ventana se acerca poco a poco
    // (como mucho 0,03 muestras por muestra: la voz apenas se dobla al cambiar) a la pedida
    struct SyncShifter
    {
        DelayLine d;
        float phase = 0.0f, win = 2400.0f, want = 2400.0f;
        void prepare (double sr) { d.prepare ((int) (0.09 * sr) + 8); win = want = (float) (0.05 * sr); reset(); }
        void reset() { d.clear(); phase = 0.0f; win = want; }
        float process (float x, float ratio) noexcept
        {
            win += juce::jlimit (-0.03f, 0.03f, want - win);
            d.push (x);
            phase += (1.0f - ratio) / win;
            phase -= std::floor (phase);
            float p2 = phase + 0.5f;
            if (p2 >= 1.0f) p2 -= 1.0f;
            const float w1 = std::sin (juce::MathConstants<float>::pi * phase), g1 = w1 * w1;
            return g1 * d.read (1.0f + win * phase) + (1.0f - g1) * d.read (1.0f + win * p2);
        }
    };

    // Grados de la escala (positivos arriba) y semitonos fijos de cada intervalo de la lista
    static constexpr int ivSteps[11] = { 0, 2, -2, 3, -3, 4, -4, 5, -5, 7, -7 };
    static constexpr int ivSemis[11] = { 0, 4, -4, 5, -5, 7, -7, 9, -9, 12, -12 };

    // Nota de la escala `steps` grados por encima (o debajo) de `note`, que ya está en la escala
    static int stepInScale (int note, int steps, int key, int scale)
    {
        static constexpr int masks[6] = { 0xFFF, 0xAB5, 0x5AD, 0x9AD, 0x295, 0x4A9 };
        const int mask = masks[juce::jlimit (0, 5, scale)];
        const int dir = steps > 0 ? 1 : -1;
        for (int k = 0; k != steps; k += dir)
        {
            do note += dir; while (! (mask >> (((note - key) % 12 + 12) % 12) & 1));
        }
        return note;
    }

protected:
    void prepareFx (double sr) override
    {
        for (auto& v : voice) v.prepare (sr);
        win = 2 * (int) std::round (0.025 * sr);         // par: la latencia es un número entero de muestras
        for (auto& d : dry) d.prepare (win + 8);
        tracker.prepare (sr);
        resetFx();
    }
    void resetFx() override
    {
        for (auto& v : voice) v.reset();
        for (auto& d : dry) d.clear();
        tracker.reset();
        curNote = -1;
        shift = { 0.0f, 0.0f }; want = { 0.0f, 0.0f };
        detMidi.store (0.0f); tgt[0].store (0.0f); tgt[1].store (0.0f);
    }

    void processFx (float* l, float* r, int n) override
    {
        const int key = choice (0), scale = choice (1), rg = juce::jlimit (0, 2, choice (10));
        const bool inScale = choice (2) == 0 && scale != 0;          // Cromática: intervalos fijos
        const int iv[2] = { juce::jlimit (0, 10, choice (3)), juce::jlimit (0, 10, choice (6)) };
        const float lev[2] = { dbToGain (p (4)), dbToGain (p (7)) };
        const float pan[2] = { p (5) / 100.0f, p (8) / 100.0f };
        const float c = onePole (p (9), sampleRate), dryG = p (11) / 100.0f;
        float gl[2], gr[2];
        for (int v = 0; v < 2; ++v)
        {
            const float a = (pan[v] + 1.0f) * 0.25f * juce::MathConstants<float>::pi;   // igual potencia
            gl[v] = std::cos (a) * lev[v];
            gr[v] = std::sin (a) * lev[v];
        }
        for (int v = 0; v < 2; ++v)
            if (! inScale) want[(size_t) v] = (float) ivSemis[iv[v]];
        const float dd = 1.0f + 0.5f * (float) win;
        for (int i = 0; i < n; ++i)
        {
            const float mono = 0.5f * (l[i] + r[i]);
            if (tracker.push (mono, voiceLoHz[rg], voiceHiHz[rg]))
            {
                if (tracker.midi > 0.0f)
                {
                    // media ventana = el número entero de periodos más cercano a 25 ms
                    const float period = (float) sampleRate / (440.0f * std::exp2 ((tracker.midi - 69.0f) / 12.0f));
                    const float half = juce::jmax (1.0f, std::round (0.5f * (float) win / period)) * period;
                    for (auto& v : voice) v.want = 2.0f * half;
                }
                if (inScale) retarget (tracker.midi, key, scale, iv);
            }
            float hl = 0.0f, hr = 0.0f;
            for (int v = 0; v < 2; ++v)
            {
                auto& s = shift[(size_t) v];
                s += c * (want[(size_t) v] - s);
                const float y = voice[(size_t) v].process (mono, std::exp2 (s / 12.0f));
                if (iv[v] == 0) continue;
                hl += gl[v] * y; hr += gr[v] * y;
            }
            dry[0].push (l[i]); dry[1].push (r[i]);
            l[i] = dryG * dry[0].read (dd) + hl;
            r[i] = dryG * dry[1].read (dd) + hr;
        }
    }

private:
    // Nota nueva: cada voz va a su grado de la escala; sin tono (consonantes, silencio) se queda donde estaba
    void retarget (float midi, int key, int scale, const int* iv)
    {
        detMidi.store (juce::jmax (0.0f, midi));
        if (midi <= 0.0f) { curNote = -1; return; }
        int note = TuneFx::nearestInScale (midi, key, scale);
        if (curNote >= 0 && std::abs (midi - (float) curNote) < 0.65f)
            note = curNote;                         // histéresis: no salta de grado en la frontera
        curNote = note;
        for (int v = 0; v < 2; ++v)
        {
            const int t = iv[v] >= 9 ? note + ivSemis[iv[v]] : stepInScale (note, ivSteps[iv[v]], key, scale);
            want[(size_t) v] = juce::jlimit (-24.0f, 24.0f, (float) t - midi);
            tgt[(size_t) v].store (iv[v] == 0 ? 0.0f : (float) t);
        }
    }

    std::array<SyncShifter, 2> voice;
    std::array<DelayLine, 2> dry;
    PitchTracker tracker;
    int win = 2400, curNote = -1;
    std::array<float, 2> shift {}, want {};
    std::atomic<float> detMidi { 0.0f };
    std::array<std::atomic<float>, 2> tgt;
};

//==============================================================================
// Doubler (AF-66): imita una segunda toma. Cada copia sale de la voz en mono por un retardo que se
// mueve despacio (seno lento más un recorrido aleatorio suavizado, distinto por copia) y un
// desplazador de tono de ventana corta (20 ms, cents alternando arriba y abajo); se reparten a
// izquierda y derecha con paneo de igual potencia. La voz original pasa sin retraso (latencia 0).
class DoublerFx : public FxBase
{
public:
    DoublerFx (te::PluginCreationInfo i) : FxBase (i, doublerDesc()) {}
    AFO_FX_TYPE ("afoFxDoubler", doublerDesc)
    std::vector<float> extraMeters() override { return { (float) active.load() }; }

protected:
    void prepareFx (double sr) override
    {
        for (auto& v : copies)
        {
            v.line.prepare ((int) (0.12 * sr) + 8);
            v.pitch.prepare (sr, 0.02);
        }
        resetFx();
    }
    void resetFx() override
    {
        rng.setSeed (66);
        for (size_t k = 0; k < copies.size(); ++k)
        {
            auto& v = copies[k];
            v.line.clear(); v.pitch.reset();
            v.lfo = 0.31f * (float) k; v.drift = 0.0f; v.target = 0.0f; v.count = 0;
        }
    }

    void processFx (float* l, float* r, int n) override
    {
        const int nv = juce::jlimit (1, 4, juce::roundToInt (p (0)));
        active.store (nv);
        const float sepMs = p (1), var = p (2) / 100.0f, cents = p (3), spread = p (4) / 100.0f, mix = p (5) / 100.0f;
        const float shifterMs = 10.0f;                       // retardo medio del desplazador (media ventana)
        const float norm = mix / std::sqrt ((float) nv);
        const float smooth = onePole (120.0f, sampleRate);
        const int every = juce::jmax (1, (int) (0.18 * sampleRate));
        for (int k = 0; k < nv; ++k)
        {
            auto& v = copies[(size_t) k];
            const float side = (k % 2 == 0 ? -1.0f : 1.0f) * (1.0f - 0.35f * (float) (k / 2));
            const float a = (side * spread + 1.0f) * 0.25f * juce::MathConstants<float>::pi;
            v.gl = std::cos (a) * norm; v.gr = std::sin (a) * norm;
            v.ratio = std::exp2 ((k % 2 == 0 ? cents : -cents) * (1.0f + 0.25f * (float) (k / 2)) / 1200.0f);
            v.base = sepMs * (1.0f + 0.45f * (float) k) - shifterMs;
            v.rate = (0.23f + 0.11f * (float) k) / (float) sampleRate;
        }
        for (int i = 0; i < n; ++i)
        {
            const float mono = 0.5f * (l[i] + r[i]);
            float wl = 0.0f, wr = 0.0f;
            for (int k = 0; k < nv; ++k)
            {
                auto& v = copies[(size_t) k];
                if (--v.count <= 0) { v.count = every; v.target = rng.nextFloat() * 2.0f - 1.0f; }
                v.drift += smooth * (v.target - v.drift);
                v.lfo += v.rate; v.lfo -= std::floor (v.lfo);
                const float mod = 0.5f * std::sin (juce::MathConstants<float>::twoPi * v.lfo) + 0.5f * v.drift;
                const float ms = juce::jmax (1.0f, v.base * (1.0f + 0.35f * var * mod));
                v.line.push (mono);
                const float y = v.pitch.process (v.line.read (1.0f + ms * 0.001f * (float) sampleRate), v.ratio);
                wl += v.gl * y; wr += v.gr * y;
            }
            l[i] += wl; r[i] += wr;
        }
    }

private:
    struct Copy
    {
        DelayLine line;
        GrainShifter pitch;
        float lfo = 0.0f, rate = 0.0f, drift = 0.0f, target = 0.0f, base = 10.0f, ratio = 1.0f, gl = 0.0f, gr = 0.0f;
        int count = 0;
    };
    std::array<Copy, 4> copies;
    juce::Random rng { 66 };
    std::atomic<int> active { 0 };
};

//==============================================================================
// Dynamic EQ (AF-08): hasta 3 bandas en paralelo con la señal, como el De-Esser en modo Banda. Cada
// una filtra la entrada (campana = paso banda de pico 0 dB; graves = paso bajo; agudos = paso alto,
// de 2.º orden) y sigue su nivel; por cada dB que pasa del umbral cambia 2/3 dB (3:1), hasta el
// rango: salida = entrada + (g − 1)·banda, que es una campana o un estante de ganancia g. Sin pasar
// del umbral g = 1 y la señal sale intacta. Latencia 0.
class DynEqFx : public FxBase
{
public:
    DynEqFx (te::PluginCreationInfo i) : FxBase (i, dynEqDesc()) {}
    AFO_FX_TYPE ("afoFxDynEq", dynEqDesc)
    std::vector<float> extraMeters() override { return { peak[0].exchange (0.0f), peak[1].exchange (0.0f), peak[2].exchange (0.0f) }; }

protected:
    void prepareFx (double) override { for (auto& b : bands) b.last = -1.0f; resetFx(); }
    void resetFx() override
    {
        for (auto& b : bands) { b.filt.reset(); b.env = 0.0f; b.g = 0.0f; }
        for (auto& pk : peak) pk.store (0.0f);
    }

    void processFx (float* l, float* r, int n) override
    {
        const float ca = att.get (p (15), sampleRate), cr = rel.get (p (16), sampleRate);
        const int listen = juce::jlimit (0, 3, choice (17));
        int type[3]; float thr[3], range[3];
        for (int b = 0; b < 3; ++b)
        {
            auto& B = bands[(size_t) b];
            type[b] = juce::jlimit (0, 3, choice (5 * b));
            const float f = p (5 * b + 1), q = p (5 * b + 2);
            thr[b] = p (5 * b + 3); range[b] = p (5 * b + 4);
            const float key = (float) type[b] * 1.0e6f + f + q * 1.0e-3f;
            if (type[b] != 0 && key != B.last)
            {
                Biquad t;
                if (type[b] == 1) t.set (Biquad::Type::bandpass, f, q, 0, sampleRate);
                else t.set (type[b] == 2 ? Biquad::Type::lowpass : Biquad::Type::highpass, f, 0.7071, 0, sampleRate);
                B.filt.b0 = t.b0; B.filt.b1 = t.b1; B.filt.b2 = t.b2; B.filt.a1 = t.a1; B.filt.a2 = t.a2;
                if (B.last < 0.0f || (int) (B.last / 1.0e6f) != type[b]) B.filt.reset();
                B.last = key;
            }
        }
        float pk[3] = { 0.0f, 0.0f, 0.0f };
        for (int i = 0; i < n; ++i)
        {
            const float xl = l[i], xr = r[i];
            float ol = xl, or_ = xr, sl = 0.0f, sr = 0.0f;
            for (int b = 0; b < 3; ++b)
            {
                if (type[b] == 0) continue;
                auto& B = bands[(size_t) b];
                const float bl = B.filt.process (xl, 0), br = B.filt.process (xr, 1);
                const float level = std::max (std::abs (bl), std::abs (br));
                B.env += (level > B.env ? ca : cr) * (level - B.env);
                const float over = gainToDb (B.env) - thr[b];
                const float amt = over > 0.0f ? std::min (std::abs (range[b]), over * (2.0f / 3.0f)) : 0.0f;
                const float target = range[b] < 0.0f ? -amt : amt;
                B.g += (std::abs (target) > std::abs (B.g) ? ca : cr) * (target - B.g);
                const float g = dbToGain (B.g) - 1.0f;
                ol += g * bl; or_ += g * br;
                if (listen == b + 1) { sl = bl; sr = br; }
                if (std::abs (B.g) > std::abs (pk[b])) pk[b] = B.g;
            }
            l[i] = listen ? sl : ol;
            r[i] = listen ? sr : or_;
        }
        for (int b = 0; b < 3; ++b)
            if (std::abs (pk[b]) > std::abs (peak[(size_t) b].load())) peak[(size_t) b].store (pk[b]);
    }

private:
    struct Band { Biquad filt; float env = 0.0f, g = 0.0f, last = -1.0f; };
    std::array<Band, 3> bands;
    Coef att, rel;
    std::array<std::atomic<float>, 3> peak;
};

//==============================================================================
// Noise Reducer (AF-68): STFT de N = 2048 (Hann en análisis y síntesis, salto N/4) sobre los dos
// canales con una sola ganancia por frecuencia (no mueve la imagen estéreo). Suelo de ruido por
// franja con estadística de mínimos: el mínimo en los últimos 3 s (6 tramos de 0,5 s) de la potencia
// suavizada en el tiempo (~100 ms) y entre 9 franjas vecinas, × 1,3 (el mínimo de un ruido queda ~1 dB
// bajo su media), sin contar lo que esté por debajo de −120 dBFS ni las 4 primeras ventanas tras un
// silencio (el render empieza con 1 s de silencio; un suelo casi a 0 no dejaría reducir nada en 3 s). Así sigue al ruido aunque cambie y una nota tenida no se toma por
// ruido salvo que dure más de 3 s. Ganancia = 1 − k·suelo/potencia (k = sensibilidad), nunca por
// debajo de −reducción, suavizada entre franjas vecinas y en el tiempo (cierra despacio, abre al
// momento). Hasta tener una pausa o un tramo de ruido mide el suelo con lo que haya. Latencia N.
class DenoiseFx : public FxBase
{
public:
    DenoiseFx (te::PluginCreationInfo i) : FxBase (i, denoiseDesc()) {}
    AFO_FX_TYPE ("afoFxDenoise", denoiseDesc)
    double getLatencySeconds() override { return N / sampleRate; }
    double getTailLength() const override { return 0.1; }
    std::vector<float> extraMeters() override { return { floorDb.load(), redDb.load() }; }
    static constexpr int order = 11, N = 1 << order, hop = N / 4, bins = N / 2 + 1;

protected:
    void prepareFx (double sr) override
    {
        fft = std::make_unique<juce::dsp::FFT> (order);
        win.resize (N);
        for (int i = 0; i < N; ++i) win[(size_t) i] = 0.5f - 0.5f * std::cos (2.0f * (float) pi * (float) i / (float) N);
        for (auto& f : frame) f.assign (2 * N, 0.0f);
        auto& t = frame[0];
        t[0] = 1.0f;                                     // escala de ida y vuelta de la FFT de JUCE, medida
        fft->performRealOnlyForwardTransform (t.data());
        fft->performRealOnlyInverseTransform (t.data());
        scale = 1.0f / (t[0] * 1.5f);
        for (auto& c : ch) { c.in.assign (N, 0.0f); c.out.assign (N, 0.0f); c.dry.assign (N, 0.0f); }
        blockFrames = juce::jmax (1, (int) std::round (0.5 * sr / hop));
        resetFx();
    }
    void resetFx() override
    {
        for (auto& c : ch)
        {
            std::fill (c.in.begin(), c.in.end(), 0.0f); std::fill (c.out.begin(), c.out.end(), 0.0f);
            std::fill (c.dry.begin(), c.dry.end(), 0.0f);
        }
        ps.fill (0.0f); pf.fill (0.0f); gs.fill (1.0f); cur.fill (none); alive.fill (0);
        for (auto& b : blocks) b.fill (none);
        w = 0; count = 0; frames = 0; block = 0; started = false;
        floorDb.store (-100.0f); redDb.store (0.0f);
    }

    void processFx (float* l, float* r, int n) override
    {
        const float mix = p (4) / 100.0f;
        const bool listen = choice (3) == 1;
        float* io[2] = { l, r };
        for (int i = 0; i < n; ++i)
        {
            for (int c = 0; c < 2; ++c)
            {
                auto& s = ch[(size_t) c];
                const float x = io[c][i];
                const float wet = s.out[(size_t) w], dry = s.dry[(size_t) w];
                s.out[(size_t) w] = 0.0f;
                s.in[(size_t) w] = x; s.dry[(size_t) w] = x;
                const float y = listen ? dry - wet : wet;
                io[c][i] = dry + mix * (y - dry);
            }
            if (++w >= N) w = 0;
            if (++count >= hop) { count = 0; doFrame(); }
        }
    }

private:
    struct Chan { std::vector<float> in, out, dry; };
    void doFrame()
    {
        const float gmin = dbToGain (-p (0)), kk = std::pow (10.0f, p (1) / 10.0f), sm = p (2) / 100.0f;
        std::array<std::array<float, 2>*, 2> bin;
        for (int c = 0; c < 2; ++c)
        {
            auto& f = frame[(size_t) c];
            for (int i = 0; i < N; ++i) f[(size_t) i] = ch[(size_t) c].in[(size_t) ((w + i) % N)] * win[(size_t) i];
            std::fill (f.begin() + N, f.end(), 0.0f);
            fft->performRealOnlyForwardTransform (f.data());
            bin[(size_t) c] = reinterpret_cast<std::array<float, 2>*> (f.data());
        }
        double noiseSum = 0.0, redSum = 0.0;
        for (int k = 0; k < bins; ++k)
        {
            const auto& a = bin[0][k]; const auto& b = bin[1][k];
            pw[(size_t) k] = 0.5f * (a[0] * a[0] + a[1] * a[1] + b[0] * b[0] + b[1] * b[1]);
        }
        // −120 dBFS de ruido blanco por franja: σ² · Σw² (Σw² = 3N/8)
        const float quiet = 1.0e-12f * 0.375f * (float) N;
        for (int k = 0; k < bins; ++k)
        {
            const int lo = juce::jmax (0, k - 4), hi = juce::jmin (bins - 1, k + 4);
            float nb = 0.0f;
            for (int j = lo; j <= hi; ++j) nb += pw[(size_t) j];
            nb /= (float) (hi - lo + 1);
            auto& s = ps[(size_t) k]; auto& sf = pf[(size_t) k];
            // Tras un silencio la ventana tarda 4 saltos en llenarse: hasta entonces la potencia sube y no
            // vale como suelo (el mínimo se quedaría con el principio de la entrada)
            auto& on = alive[(size_t) k];
            on = nb > quiet ? juce::jmin (on + 1, 1000) : 0;
            s = started && on > 4 ? 0.6f * s + 0.4f * pw[(size_t) k] : pw[(size_t) k];
            sf = on > 4 ? 0.9f * sf + 0.1f * nb : nb;
            if (on >= 4) cur[(size_t) k] = juce::jmin (cur[(size_t) k], sf);
            float nz = cur[(size_t) k];
            for (auto& b : blocks) nz = juce::jmin (nz, b[(size_t) k]);
            if (nz < none) nz *= 1.3f;
            graw[(size_t) k] = nz < none && s > quiet ? juce::jmax (gmin, 1.0f - kk * nz / s) : 1.0f;
            if (nz < none) noiseSum += nz;
        }
        started = true;
        if (++frames >= blockFrames)
        {
            frames = 0;
            blocks[(size_t) block] = cur; block = (block + 1) % (int) blocks.size();
            cur.fill (none);
        }
        const float side = 0.25f * sm, a = 0.85f * sm;
        for (int k = 0; k < bins; ++k)
        {
            const float lo = graw[(size_t) juce::jmax (0, k - 1)], hi = graw[(size_t) juce::jmin (bins - 1, k + 1)];
            const float g = (1.0f - 2.0f * side) * graw[(size_t) k] + side * (lo + hi);
            auto& t = gs[(size_t) k];
            t = g >= t ? g : a * t + (1.0f - a) * g;
            redSum += gainToDb (t);
            for (int c = 0; c < 2; ++c) { bin[(size_t) c][k][0] *= t; bin[(size_t) c][k][1] *= t; }
        }
        for (int c = 0; c < 2; ++c)
        {
            auto* bn = bin[(size_t) c];
            bn[0][1] = 0.0f; bn[bins - 1][1] = 0.0f;
            for (int k = 1; k < N / 2; ++k) { bn[N - k][0] = bn[k][0]; bn[N - k][1] = -bn[k][1]; }
            auto& f = frame[(size_t) c];
            fft->performRealOnlyInverseTransform (f.data());
            for (int i = 0; i < N; ++i) ch[(size_t) c].out[(size_t) ((w + i) % N)] += f[(size_t) i] * win[(size_t) i] * scale;
        }
        // Suelo en dBFS de un ruido blanco de esa potencia (Parseval con la ventana de Hann: Σw² = 3N/8)
        floorDb.store ((float) (10.0 * std::log10 (2.0 * noiseSum / ((double) N * 0.375 * N) + 1.0e-12)));
        redDb.store ((float) (redSum / bins));
    }
    std::unique_ptr<juce::dsp::FFT> fft;
    std::vector<float> win;
    std::array<std::vector<float>, 2> frame;
    std::array<Chan, 2> ch;
    static constexpr float none = 1.0e30f;
    std::array<float, bins> ps {}, pf {}, pw {}, gs {}, graw {}, cur {};
    std::array<int, bins> alive {};
    std::array<std::array<float, bins>, 6> blocks {};
    float scale = 1.0f;
    int w = 0, count = 0, frames = 0, block = 0, blockFrames = 47;
    bool started = false;
    std::atomic<float> floorDb { -100.0f }, redDb { 0.0f };
};

//==============================================================================
// FX Lab (AF-62): dos ramas en paralelo dentro de la cadena de la pista.
//   «FX Lab» → efectos de la rama A → «Rama B» → efectos de la rama B → «Fin»
// «FX Lab» guarda lo que entra y deja pasar la señal a la rama A; «Rama B» guarda la salida de A y
// entrega a la rama B lo que entró (retrasado lo que tarda A); «Fin» mezcla las dos ramas y el seco,
// alineados aunque cada rama tenga su latencia. Las tres procesan el bloque entero y en ese orden
// (el motor les quita el troceo por automatización), así que comparten la posición del bloque.
inline const FxDesc& fxLabDesc()
{
    static const FxDesc d { "fxlab", "AF-62", "FX Lab", "Racks y cadenas",
        "Dos ramas de efectos en paralelo con cruce A↔B, nivel, paneo y seco, y 4 macros que mueven parámetros de los efectos.",
        { { "m1", "Macro 1", 0, 100, 0, "%", 0, nullptr, "Mueve los parámetros que le asignes (también al exportar)" },
          { "m2", "Macro 2", 0, 100, 0, "%", 0, nullptr, "Mueve los parámetros que le asignes (también al exportar)" },
          { "m3", "Macro 3", 0, 100, 0, "%", 0, nullptr, "Mueve los parámetros que le asignes (también al exportar)" },
          { "m4", "Macro 4", 0, 100, 0, "%", 0, nullptr, "Mueve los parámetros que le asignes (también al exportar)" },
          { "cross", "A ↔ B", 0, 100, 50, "%", 0, nullptr, "0 = solo la rama A, 50 = las dos enteras, 100 = solo la rama B" },
          { "levelA", "Nivel A", -36, 12, 0, "dB", 0, nullptr, "Nivel de la rama A" },
          { "levelB", "Nivel B", -36, 12, 0, "dB", 0, nullptr, "Nivel de la rama B" },
          { "panA", "Pan A", -100, 100, 0, "%", 0, nullptr, "Paneo de la rama A" },
          { "panB", "Pan B", -100, 100, 0, "%", 0, nullptr, "Paneo de la rama B" },
          { "dry", "Seco", 0, 100, 0, "%", 0, nullptr, "Señal sin efectos sumada a las ramas" },
          { "output", "Salida", -24, 12, 0, "dB", 0, nullptr, "Nivel final del FX Lab" } },
        "rama A dB|rama B dB|compensación ms" };
    return d;
}
inline const FxDesc& fxLabSplitDesc()
{
    static const FxDesc d { "fxlab_b", "AF-62", "FX Lab · Rama B", "Racks y cadenas",
        "Separa las ramas del FX Lab: lo que va antes es la rama A; lo que va después, la rama B.", {}, "" };
    return d;
}
inline const FxDesc& fxLabEndDesc()
{
    static const FxDesc d { "fxlab_end", "AF-62", "FX Lab · Fin", "Racks y cadenas",
        "Cierra el FX Lab: mezcla las dos ramas y el seco.", {}, "" };
    return d;
}

class FxLabPart : public FxBase
{
public:
    using FxBase::FxBase;
    std::atomic<FxLabBus*> bus { nullptr };     // lo pone el motor al enlazar el FX Lab
protected:
    FxLabBus* linkedBus() const
    {
        auto* b = bus.load (std::memory_order_acquire);
        return b != nullptr && b->linked.load() ? b : nullptr;
    }
    static float panL (float p) { return p > 0.0f ? 1.0f - p : 1.0f; }
    static float panR (float p) { return p < 0.0f ? 1.0f + p : 1.0f; }
    FxLabBus* cur = nullptr;                    // el bus de este bloque (nullptr: pasa la señal tal cual)
    int64_t idx = 0;
};

class FxLabFx : public FxLabPart
{
public:
    FxLabFx (te::PluginCreationInfo i) : FxLabPart (i, fxLabDesc()) {}
    AFO_FX_TYPE ("afoFxLab", fxLabDesc)
    void applyToBuffer (const te::PluginRenderContext& fc) override
    {
        cur = linkedBus();
        if (cur != nullptr)
        {
            cur->blockStart = cur->w; cur->blockN = fc.bufferNumSamples; cur->pending = true;
            idx = cur->w;
            cur->w += fc.bufferNumSamples;
        }
        FxBase::applyToBuffer (fc);
    }
    std::vector<float> extraMeters() override
    {
        auto* b = bus.load();
        if (b == nullptr || ! b->linked.load()) return { -100.0f, -100.0f, 0.0f };
        return { gainToDb (b->peakA.exchange (0.0f)), gainToDb (b->peakB.exchange (0.0f)),
                 (float) (1000.0 * (b->latA.load() + b->latB.load()) / sampleRate) };
    }
protected:
    void processFx (float* l, float* r, int n) override
    {
        if (cur == nullptr) return;
        for (int k = 0; k < 4; ++k) cur->macro[(size_t) k].store (p (k) / 100.0f, std::memory_order_relaxed);
        const float c = p (4) / 100.0f;
        cur->gainA.store (juce::jmin (1.0f, 1.41421356f * (float) std::cos (c * 0.5 * pi)) * dbToGain (p (5)));
        cur->gainB.store (juce::jmin (1.0f, 1.41421356f * (float) std::sin (c * 0.5 * pi)) * dbToGain (p (6)));
        cur->panA.store (p (7) / 100.0f); cur->panB.store (p (8) / 100.0f);
        cur->dryGain.store (p (9) / 100.0f); cur->outGain.store (dbToGain (p (10)));
        for (int i = 0; i < n; ++i, ++idx)
        {
            const auto at = (size_t) (idx & FxLabBus::ringMask);
            cur->dry[0][at] = l[i]; cur->dry[1][at] = r[i];
        }
    }
};

class FxLabSplitFx : public FxLabPart
{
public:
    FxLabSplitFx (te::PluginCreationInfo i) : FxLabPart (i, fxLabSplitDesc()) {}
    AFO_FX_TYPE ("afoFxLabB", fxLabSplitDesc)
    void applyToBuffer (const te::PluginRenderContext& fc) override
    {
        cur = linkedBus();
        if (cur != nullptr && (! cur->pending || cur->blockN != fc.bufferNumSamples)) cur = nullptr;
        if (cur != nullptr) idx = cur->blockStart;
        FxBase::applyToBuffer (fc);
    }
protected:
    void processFx (float* l, float* r, int n) override
    {
        if (cur == nullptr) return;
        const int la = cur->latA.load();
        for (int i = 0; i < n; ++i, ++idx)
        {
            const auto at = (size_t) (idx & FxLabBus::ringMask), from = (size_t) ((idx - la) & FxLabBus::ringMask);
            cur->a[0][at] = l[i]; cur->a[1][at] = r[i];          // salida de la rama A
            l[i] = cur->dry[0][from]; r[i] = cur->dry[1][from];  // la rama B empieza con lo que entró
        }
    }
};

class FxLabEndFx : public FxLabPart
{
public:
    FxLabEndFx (te::PluginCreationInfo i) : FxLabPart (i, fxLabEndDesc()) {}
    AFO_FX_TYPE ("afoFxLabEnd", fxLabEndDesc)
    void applyToBuffer (const te::PluginRenderContext& fc) override
    {
        cur = linkedBus();
        if (cur != nullptr && (! cur->pending || cur->blockN != fc.bufferNumSamples)) cur = nullptr;
        if (cur != nullptr) idx = cur->blockStart;
        FxBase::applyToBuffer (fc);
        if (cur != nullptr) cur->pending = false;
    }
protected:
    void processFx (float* l, float* r, int n) override
    {
        if (cur == nullptr) return;
        const int la = cur->latA.load(), lb = cur->latB.load();
        const float gA = cur->gainA.load(), gB = cur->gainB.load(), pA = cur->panA.load(), pB = cur->panB.load();
        const float dg = cur->dryGain.load(), og = cur->outGain.load();
        float pkA = 0.0f, pkB = 0.0f;
        for (int i = 0; i < n; ++i, ++idx)
        {
            const auto ai = (size_t) ((idx - lb) & FxLabBus::ringMask), di = (size_t) ((idx - la - lb) & FxLabBus::ringMask);
            const float aL = cur->a[0][ai] * gA * panL (pA), aR = cur->a[1][ai] * gA * panR (pA);
            const float bL = l[i] * gB * panL (pB), bR = r[i] * gB * panR (pB);
            pkA = juce::jmax (pkA, std::abs (aL), std::abs (aR));
            pkB = juce::jmax (pkB, std::abs (bL), std::abs (bR));
            l[i] = og * (aL + bL + dg * cur->dry[0][di]);
            r[i] = og * (aR + bR + dg * cur->dry[1][di]);
        }
        cur->peakA.store (juce::jmax (cur->peakA.load(), pkA));
        cur->peakB.store (juce::jmax (cur->peakB.load(), pkB));
    }
};

} // namespace afo::fx

#include "FxMore.h"
#include "FxFiles.h"

namespace afo::fx
{
//==============================================================================
// Registro y creación por clave
struct FxType { const FxDesc& (*desc)(); const char* xml; };
inline const std::vector<FxType>& fxTypes()
{
    static const std::vector<FxType> t {
        { gainDesc, GainFx::xmlTypeName }, { stripDesc, StripFx::xmlTypeName }, { eqDesc, EqFx::xmlTypeName },
        { compDesc, CompressorFx::xmlTypeName }, { glueDesc, GlueFx::xmlTypeName }, { limiterDesc, LimiterFx::xmlTypeName }, { gateDesc, GateFx::xmlTypeName }, { deesserDesc, DeEsserFx::xmlTypeName },
        { transientDesc, TransientFx::xmlTypeName }, { satDesc, SaturatorFx::xmlTypeName },
        { delayDesc, DelayFx::xmlTypeName }, { spaceDesc, SpaceFx::xmlTypeName }, { analyzerDesc, AnalyzerFx::xmlTypeName },
        { tuneDesc, TuneFx::xmlTypeName }, { multitapDesc, MultiTapFx::xmlTypeName }, { tranceDesc, TranceGateFx::xmlTypeName },
        { shimmerDesc, ShimmerFx::xmlTypeName }, { textureDesc, TextureVerbFx::xmlTypeName }, { infinityDesc, InfinityFx::xmlTypeName },
        { granularDesc, GranularFx::xmlTypeName }, { spectralDesc, SpectralFx::xmlTypeName },
        { harmonizerDesc, HarmonizerFx::xmlTypeName }, { doublerDesc, DoublerFx::xmlTypeName },
        { dynEqDesc, DynEqFx::xmlTypeName }, { denoiseDesc, DenoiseFx::xmlTypeName },
        { fxLabDesc, FxLabFx::xmlTypeName }, { fxLabSplitDesc, FxLabSplitFx::xmlTypeName }, { fxLabEndDesc, FxLabEndFx::xmlTypeName },
#define AFO_X(descFn, Class) { descFn, Class::xmlTypeName },
        AFO_FX_MORE (AFO_X)
        AFO_FX_FILES (AFO_X)
#undef AFO_X
    };
    return t;
}

inline void registerFx (te::PluginManager& pm)
{
    pm.createBuiltInType<GainFx>();      pm.createBuiltInType<StripFx>();   pm.createBuiltInType<EqFx>();
    pm.createBuiltInType<CompressorFx>(); pm.createBuiltInType<GateFx>();   pm.createBuiltInType<SaturatorFx>();
    pm.createBuiltInType<DelayFx>();     pm.createBuiltInType<SpaceFx>();   pm.createBuiltInType<AnalyzerFx>();
    pm.createBuiltInType<DeEsserFx>();  pm.createBuiltInType<LimiterFx>();  pm.createBuiltInType<TuneFx>();
    pm.createBuiltInType<GlueFx>();     pm.createBuiltInType<TransientFx>();
    pm.createBuiltInType<MultiTapFx>(); pm.createBuiltInType<TranceGateFx>();
    pm.createBuiltInType<ShimmerFx>();  pm.createBuiltInType<TextureVerbFx>(); pm.createBuiltInType<InfinityFx>();
    pm.createBuiltInType<GranularFx>(); pm.createBuiltInType<SpectralFx>();
    pm.createBuiltInType<HarmonizerFx>(); pm.createBuiltInType<DoublerFx>();
    pm.createBuiltInType<DynEqFx>();    pm.createBuiltInType<DenoiseFx>();
    pm.createBuiltInType<FxLabFx>();    pm.createBuiltInType<FxLabSplitFx>(); pm.createBuiltInType<FxLabEndFx>();
#define AFO_X(descFn, Class) pm.createBuiltInType<Class>();
    AFO_FX_MORE (AFO_X)
    AFO_FX_FILES (AFO_X)
#undef AFO_X
}

inline const char* xmlTypeFor (const std::string& key)
{
    for (auto& t : fxTypes())
        if (key == t.desc().key) return t.xml;
    return nullptr;
}

} // namespace afo::fx
