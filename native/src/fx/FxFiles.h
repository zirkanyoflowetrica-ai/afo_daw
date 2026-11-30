// AllForOne — efectos que usan un archivo de audio (respuestas al impulso, canciones de referencia) y el
// enrutador de canales. Se incluye dentro de FxPlugins.h, después de FxMore.h.
//
// El archivo lo lee el motor en el hilo de mensajes (Engine::setEffectFile) y llega por fileLoaded(); lo
// que necesita el audio se prepara allí y se publica con un puntero atómico. Lo publicado se conserva
// hasta destruir el efecto: el hilo de audio nunca libera memoria.
#pragma once

#include "../AfoLoudness.h"

#include <map>
#include <mutex>

namespace afo::fx
{

//==============================================================================
inline const FxDesc& routingDesc()
{
    static const FxDesc d { "routing", "AF-05", "AFO Routing", "Utilidades y señal",
        "Decide qué sale por cada lado: un canal, el centro, los lados o la señal de otra pista, con nivel y polaridad.",
        { { "left", "Sale por L", 0, 5, 0, "", 0, "Izquierdo|Derecho|Centro|Lados|Otra pista|Silencio", "Qué suena por el canal izquierdo" },
          { "right", "Sale por R", 0, 5, 1, "", 0, "Izquierdo|Derecho|Centro|Lados|Otra pista|Silencio", "Qué suena por el canal derecho" },
          { "gainL", "Nivel L", -60, 12, 0, "dB", 0, nullptr, "Nivel del canal izquierdo" },
          { "gainR", "Nivel R", -60, 12, 0, "dB", 0, nullptr, "Nivel del canal derecho" },
          { "polL", "Polaridad L", 0, 1, 0, "", 0, "Normal|Invertida", "Invierte el canal izquierdo" },
          { "polR", "Polaridad R", 0, 1, 0, "", 0, "Normal|Invertida", "Invierte el canal derecho" },
          { "keyGain", "Otra pista", -60, 12, 0, "dB", 0, nullptr, "Nivel de la pista elegida en «Escucha»" },
          { "keyAdd", "Sumar otra", 0, 1, 0, "", 0, "No|Sí", "Suma la otra pista a los dos lados" } },
        "correlación L/R" };
    return d;
}

inline const FxDesc& convolutionDesc()
{
    static const FxDesc d { "convolution", "AF-36", "AFO Convolution", "Reverberación y espacios",
        "Reverb por convolución: seis espacios propios o tu respuesta al impulso (hasta 6 s).",
        { { "space", "Espacio", 0, 6, 2, "", 0, "Archivo|Sala|Escenario|Placa|Catedral|Muelle|Altavoz", "«Archivo» usa la respuesta que cargues" },
          { "predelay", "Predelay", 0, 200, 0, "ms", 30, nullptr, "Separa la reverb del sonido directo" },
          { "decay", "Caída", 5, 100, 100, "%", 0, nullptr, "Acorta la cola" },
          { "lowcut", "Paso alto", 20, 1000, 60, "Hz", 120, nullptr, "Quita graves a la reverb" },
          { "highcut", "Paso bajo", 1000, 20000, 14000, "Hz", 6000, nullptr, "Quita agudos a la reverb" },
          { "width", "Anchura", 0, 150, 100, "%", 0, nullptr, "0 = reverb en mono" },
          { "mix", "Mezcla", 0, 100, 25, "%", 0, nullptr, "Seco ↔ reverb" },
          { "output", "Salida", -24, 24, 0, "dB", 0, nullptr, "Nivel final" } },
        "duración s" };
    return d;
}

inline const FxDesc& creativeconvDesc()
{
    static const FxDesc d { "creativeconv", "AF-61", "AFO Creative Convolver", "FX creativos y sound design",
        "Convierte cualquier sonido en el eco del tuyo: campanas, cuerdas, viento, metal o el archivo que cargues.",
        { { "source", "Sonido", 0, 4, 1, "", 0, "Archivo|Campanas|Cuerdas|Viento|Metal", "«Archivo» usa el sonido que cargues" },
          { "mode", "Modo", 0, 2, 0, "", 0, "Normal|Al revés|Difuso", "Al revés crece hacia el golpe; Difuso lo deshace en granos" },
          { "decay", "Caída", 5, 100, 100, "%", 0, nullptr, "Acorta la cola" },
          { "lowcut", "Paso alto", 20, 2000, 120, "Hz", 200, nullptr, "Quita graves" },
          { "highcut", "Paso bajo", 1000, 20000, 12000, "Hz", 6000, nullptr, "Quita agudos" },
          { "width", "Anchura", 0, 150, 100, "%", 0, nullptr, "0 = en mono" },
          { "duck", "Se aparta", 0, 100, 0, "%", 0, nullptr, "Baja mientras suena la señal directa" },
          { "mix", "Mezcla", 0, 100, 35, "%", 0, nullptr, "Seco ↔ convolución" },
          { "output", "Salida", -24, 24, 0, "dB", 0, nullptr, "Nivel final" } },
        "duración s" };
    return d;
}

inline const FxDesc& matcheqDesc()
{
    static const FxDesc d { "matcheq", "AF-73", "AFO Match EQ", "Mastering y análisis",
        "Acerca tu tono al de una canción de referencia: escucha la tuya, compara y corrige en fase lineal.",
        { { "goal", "Objetivo", 0, 2, 0, "", 0, "Archivo|Rosa −3 dB/oct|Cálido −4,5 dB/oct", "El tono al que se acerca" },
          { "learn", "Medir", 0, 1, 0, "", 0, "Aplicar|Escuchar", "«Escuchar» mide tu señal mientras suena; «Aplicar» corrige" },
          { "amount", "Cantidad", 0, 100, 60, "%", 0, nullptr, "Cuánto de la diferencia se corrige" },
          { "smooth", "Suavidad", 0.1f, 2, 0.5f, "oct", 0.5f, nullptr, "Más alto = curva más ancha" },
          { "limit", "Tope", 1, 18, 6, "dB", 6, nullptr, "Lo máximo que sube o baja" },
          { "low", "Desde", 20, 500, 40, "Hz", 80, nullptr, "Por debajo no corrige" },
          { "high", "Hasta", 2000, 20000, 15000, "Hz", 10000, nullptr, "Por encima no corrige" },
          { "output", "Salida", -24, 24, 0, "dB", 0, nullptr, "Nivel final" } },
        "escuchado s|corrección dB" };
    return d;
}

inline const FxDesc& referenceDesc()
{
    static const FxDesc d { "reference", "AF-79", "AFO Reference", "Mastering y análisis",
        "Compara tu mezcla con una canción de referencia al mismo volumen. Nunca se exporta: el bounce siempre es tu mezcla.",
        { { "listen", "Se oye", 0, 1, 0, "", 0, "Tu mezcla|Referencia", "Cambia entre las dos" },
          { "match", "Volumen", 0, 1, 1, "", 0, "Tal cual|Igualado", "Igualado: la referencia suena a los LUFS de tu mezcla" },
          { "gain", "Nivel", -24, 24, 0, "dB", 0, nullptr, "Ajuste fino de la referencia" },
          { "start", "Inicio", 0, 360, 0, "s", 0, nullptr, "Punto de la referencia que suena al principio de tu canción" },
          { "loop", "Bucle", 0, 60, 0, "s", 0, nullptr, "Repite solo ese trozo (0 = entera)" } },
        "LUFS mezcla|LUFS referencia|diferencia LU" };
    return d;
}

//==============================================================================
// AF-05
class RoutingFx : public FxBase
{
    AFO_FX (RoutingFx, "afoFxRouting", routingDesc)
    bool keyed() const override { return true; }
    std::vector<float> extraMeters() override { return { corr.load() }; }
protected:
    void prepareFx (double) override { resetFx(); }
    void resetFx() override { ll = rr = lr = 0.0f; w.fill (0.0f); w[0] = w[7] = 1.0f; first = true; }
    void processFx (float* l, float* r, int n) override
    {
        // Cada salida es una suma ponderada [L, R, centro, lados, otra] que se desliza al cambiar (sin clic)
        std::array<float, 10> goal {};
        const int src[2] = { choice (0), choice (1) };
        for (int c = 0; c < 2; ++c)
        {
            auto* g = goal.data() + 5 * c;
            if (src[c] < 5) g[src[c]] = 1.0f;
            if (choice (7) == 1) g[4] = 1.0f;
            const float k = dbToGain (p (2 + c)) * (choice (4 + c) == 1 ? -1.0f : 1.0f) * (p (2 + c) <= -59.9f ? 0.0f : 1.0f);
            for (int j = 0; j < 5; ++j) g[j] *= k;
        }
        if (first) { w = goal; first = false; }
        const float kg = p (6) <= -59.9f ? 0.0f : dbToGain (p (6)), co = onePole (5.0f, sampleRate), cm = onePole (100.0f, sampleRate);
        for (int i = 0; i < n; ++i)
        {
            for (size_t j = 0; j < 10; ++j) w[j] += co * (goal[j] - w[j]);
            const float in[5] = { l[i], r[i], 0.5f * (l[i] + r[i]), 0.5f * (l[i] - r[i]), key != nullptr ? key[i] * kg : 0.0f };
            float a = 0.0f, b = 0.0f;
            for (int j = 0; j < 5; ++j) { a += w[(size_t) j] * in[j]; b += w[(size_t) (5 + j)] * in[j]; }
            l[i] = a; r[i] = b;
            ll += cm * (a * a - ll); rr += cm * (b * b - rr); lr += cm * (a * b - lr);
        }
        const float den = std::sqrt (ll * rr);
        corr.store (den > 1.0e-9f ? juce::jlimit (-1.0f, 1.0f, lr / den) : 0.0f);
    }
private:
    std::array<float, 10> w {};
    bool first = true;
    float ll = 0, rr = 0, lr = 0;
    std::atomic<float> corr { 0.0f };
};

//==============================================================================
// Convolución por particiones uniformes de 512 muestras (FFT de 1024, solape y guarda)
struct ConvKernel
{
    static constexpr int B = 512, N = 1024, stride = N + 2;
    int parts = 0;
    float seconds = 0.0f;
    std::array<std::vector<float>, 2> spec;

    // `h`: respuesta estéreo a la frecuencia del motor. Se normaliza a energía 1: con ruido, lo que sale
    // suena igual de fuerte que lo que entra
    static std::shared_ptr<const ConvKernel> make (std::array<std::vector<float>, 2> h, double sr)
    {
        size_t len = juce::jmax (h[0].size(), h[1].size());
        if (len == 0) return nullptr;
        double e = 0.0;
        for (auto& c : h)
        {
            c.resize (len, 0.0f);
            double s = 0.0;
            for (auto v : c) s += (double) v * v;
            e = juce::jmax (e, s);
        }
        if (e < 1.0e-12) return nullptr;
        const float g = (float) (1.0 / std::sqrt (e));
        auto k = std::make_shared<ConvKernel>();
        k->parts = (int) ((len + B - 1) / B);
        k->seconds = (float) ((double) len / sr);
        juce::dsp::FFT fft (10);
        std::vector<float> w ((size_t) (2 * N), 0.0f);
        for (size_t c = 0; c < 2; ++c)
        {
            k->spec[c].assign ((size_t) (k->parts * stride), 0.0f);
            for (int q = 0; q < k->parts; ++q)
            {
                std::fill (w.begin(), w.end(), 0.0f);
                for (int i = 0; i < B && (size_t) (q * B + i) < len; ++i) w[(size_t) i] = h[c][(size_t) (q * B + i)] * g;
                fft.performRealOnlyForwardTransform (w.data(), true);
                std::copy (w.begin(), w.begin() + stride, k->spec[c].begin() + q * stride);
            }
        }
        return k;
    }
};

struct Convolver
{
    static constexpr int B = ConvKernel::B, N = ConvKernel::N, stride = ConvKernel::stride;
    void prepare (double sr, double maxSeconds)
    {
        fft = std::make_unique<juce::dsp::FFT> (10);
        work.assign ((size_t) (2 * N), 0.0f);
        work[0] = 1.0f; fft->performRealOnlyForwardTransform (work.data(), true); fft->performRealOnlyInverseTransform (work.data());
        scale = 1.0f / work[0];
        hist = (int) std::ceil (maxSeconds * sr / B) + 2;
        for (auto& c : ch) { c.in.assign (N, 0.0f); c.out.assign (B, 0.0f); c.spec.assign ((size_t) (hist * stride), 0.0f); c.sum.assign ((size_t) (2 * N), 0.0f); }
        reset();
    }
    void reset()
    {
        for (auto& c : ch) { std::fill (c.in.begin(), c.in.end(), 0.0f); std::fill (c.out.begin(), c.out.end(), 0.0f); std::fill (c.spec.begin(), c.spec.end(), 0.0f); }
        pos = head = 0; cur = nullptr; curDecay = -1.0f; started = false;
    }
    // Una muestra estéreo; sale con B muestras de retardo. En cada frontera usa `want` (con fundido si cambia)
    void tick (float& l, float& r, const ConvKernel* want, float decay)
    {
        float* io[2] = { &l, &r };
        for (size_t c = 0; c < 2; ++c)
        {
            const float x = *io[c];
            *io[c] = ch[c].out[(size_t) pos];
            ch[c].in[(size_t) (B + pos)] = x;
        }
        if (++pos < B) return;
        pos = 0;
        head = (head + 1) % hist;
        const bool fade = started && (want != cur || std::abs (decay - curDecay) > 1.0e-3f);
        for (auto& c : ch)
        {
            std::copy (c.in.begin(), c.in.end(), work.begin());
            std::fill (work.begin() + N, work.end(), 0.0f);
            fft->performRealOnlyForwardTransform (work.data(), true);
            std::copy (work.begin(), work.begin() + stride, c.spec.begin() + head * stride);
            const auto idx = (size_t) (&c - ch.data());
            convolve (c, want, decay, idx);
            std::copy (c.sum.begin() + B, c.sum.begin() + N, c.out.begin());
            if (fade)
            {
                convolve (c, cur, curDecay, idx);
                for (int i = 0; i < B; ++i)
                {
                    const float a = (float) (i + 1) / B;
                    c.out[(size_t) i] = a * c.out[(size_t) i] + (1.0f - a) * c.sum[(size_t) (B + i)];
                }
            }
            std::copy (c.in.begin() + B, c.in.end(), c.in.begin());
        }
        cur = want; curDecay = decay; started = true;
    }
private:
    struct Chan { std::vector<float> in, out, spec, sum; };
    void convolve (Chan& c, const ConvKernel* k, float decay, size_t idx)
    {
        std::fill (c.sum.begin(), c.sum.end(), 0.0f);
        if (k == nullptr) return;
        const int parts = juce::jmin (k->parts, hist);
        // Caída: cada partición baja; al 100 % intacta, al 50 % la cola cae el doble de deprisa (60 dB de más al final)
        const float slope = decay >= 0.999f ? 0.0f : -6.9078f * (1.0f / juce::jmax (0.05f, decay) - 1.0f) / (float) juce::jmax (1, parts);
        for (int q = 0; q < parts; ++q)
        {
            const float g = slope == 0.0f ? 1.0f : std::exp (slope * (float) q);
            if (g < 1.0e-5f) break;
            int s = head - q; if (s < 0) s += hist;
            const float* x = c.spec.data() + s * stride;
            const float* h = k->spec[idx].data() + q * stride;
            float* y = c.sum.data();
            for (int b = 0; b < stride; b += 2)
            {
                y[b]     += g * (x[b] * h[b] - x[b + 1] * h[b + 1]);
                y[b + 1] += g * (x[b] * h[b + 1] + x[b + 1] * h[b]);
            }
        }
        fft->performRealOnlyInverseTransform (c.sum.data());
        for (int i = 0; i < N; ++i) c.sum[(size_t) i] *= scale;
    }
    std::unique_ptr<juce::dsp::FFT> fft;
    std::vector<float> work;
    std::array<Chan, 2> ch;
    const ConvKernel* cur = nullptr;
    float curDecay = -1.0f, scale = 1.0f;
    bool started = false;
    int pos = 0, head = 0, hist = 2;
};

// Respuestas propias (síntesis repetible: siempre la misma)
namespace ir
{
    struct Rng { uint32_t s; float next() { s = s * 1664525u + 1013904223u; return (float) (s >> 8) / 8388608.0f - 1.0f; } };
    using Stereo = std::array<std::vector<float>, 2>;

    inline Stereo room (double sr, double rt, float hf, int taps, double tapSpan, uint32_t seed)
    {
        Stereo h;
        Rng g { seed };
        const auto n = (size_t) (juce::jmin (6.0, rt * 1.15) * sr);
        for (auto& c : h)
        {
            c.assign (n, 0.0f);
            Biquad lp; lp.set (Biquad::Type::lowpass, 2200, 0.6, 0, sr);
            for (size_t i = 0; i < n; ++i)
            {
                const double t = (double) i / sr;
                const float x = g.next(), lo = lp.process (x), build = (float) (1.0 - std::exp (-t / (0.012 + 0.01 * rt)));
                c[i] = build * (lo * (float) std::exp (-6.9078 * t / rt) + 0.45f * (x - lo) * (float) std::exp (-6.9078 * t / (rt * hf)));
            }
            for (int k = 0; k < taps; ++k)                       // primeras reflexiones
            {
                const double t = tapSpan * std::pow ((k + 0.5 + 0.35 * g.next()) / taps, 1.4);
                const auto i = (size_t) (t * sr);
                if (i < n) c[i] += (g.next() > 0 ? 1.0f : -1.0f) * (float) (2.2 * std::exp (-2.2 * t / tapSpan));
            }
        }
        return h;
    }
    inline Stereo spring (double sr)
    {
        Stereo h;
        Rng g { 77u };
        const auto n = (size_t) (2.2 * sr);
        for (int c = 0; c < 2; ++c)
        {
            auto& v = h[(size_t) c];
            v.assign (n, 0.0f);
            for (int e = 0; e < 34; ++e)                         // cada rebote es un barrido más largo (muelle dispersivo)
            {
                const double t0 = 0.033 * (e + 1) * (c ? 1.07 : 1.0), dur = 0.018 + 0.004 * e, amp = std::exp (-0.13 * e) * (e % 2 ? -1 : 1);
                double ph = 0.0;
                for (auto i = (size_t) (t0 * sr); i < n; ++i)
                {
                    const double u = ((double) i / sr - t0) / dur;
                    if (u >= 1.0) break;
                    const double f = 180.0 + 3400.0 * (1.0 - u) * (1.0 - u);
                    ph += f / sr;
                    v[i] += (float) (amp * std::sin (2 * pi * ph) * std::sin (pi * u) * (0.9 + 0.1 * g.next()));
                }
            }
        }
        return h;
    }
    inline Stereo speaker (double sr)
    {
        Stereo h;
        for (auto& v : h)
        {
            v.assign ((size_t) (0.09 * sr), 0.0f);
            v[0] = 1.0f;
            Biquad f[5];
            f[0].set (Biquad::Type::highpass, 180, 0.9, 0, sr); f[1].set (Biquad::Type::lowpass, 4200, 0.8, 0, sr);
            f[2].set (Biquad::Type::bell, 520, 3, 5, sr);       f[3].set (Biquad::Type::bell, 1700, 4, 7, sr);
            f[4].set (Biquad::Type::lowpass, 5200, 0.7, 0, sr);
            for (auto& x : v) for (auto& q : f) x = q.process (x);
        }
        return h;
    }
    // Parciales con su caída y su lugar en el estéreo
    inline void partial (Stereo& h, double sr, double f, double amp, double dec, double att, double pan, double ph)
    {
        if (f > 0.45 * sr) return;
        const float gl = (float) std::sqrt (0.5 * (1 - pan)), gr = (float) std::sqrt (0.5 * (1 + pan));
        for (size_t i = 0; i < h[0].size(); ++i)
        {
            const double t = (double) i / sr, e = amp * std::exp (-6.9078 * t / dec) * (1.0 - std::exp (-t / att));
            const auto x = (float) (e * std::sin (2 * pi * (f * t + ph)));
            h[0][i] += gl * x; h[1][i] += gr * x;
        }
    }
    inline Stereo texture (int kind, double sr)
    {
        Stereo h;
        Rng g { 1000u + (uint32_t) kind * 7919u };
        for (auto& c : h) c.assign ((size_t) (2.5 * sr), 0.0f);
        if (kind == 1)                                           // campanas
            for (double b : { 523.25, 659.26, 783.99, 1046.5 })
                for (double m : { 0.5, 1.0, 1.19, 1.5, 2.0, 2.74, 3.76, 5.4 })
                    partial (h, sr, b * m * (1.0 + 0.002 * g.next()), 1.0 / (1.0 + m), 2.4 / std::sqrt (m), 0.001, g.next(), 0.5 + 0.5 * g.next());
        else if (kind == 2)                                      // cuerdas
            for (double b : { 110.0, 138.59, 164.81, 220.0, 329.63 })
                for (int k = 1; k <= 8; ++k)
                    for (int d = 0; d < 2; ++d)
                        partial (h, sr, b * k * (1.0 + 0.004 * g.next()), 1.0 / k, 2.2, 0.25, g.next(), 0.5 + 0.5 * g.next());
        else if (kind == 3)                                      // viento
            for (auto& c : h)
            {
                Biquad f1, f2;
                for (size_t i = 0; i < c.size(); ++i)
                {
                    const double t = (double) i / sr;
                    if (i % 64 == 0)
                    {
                        const double s = 700 + 450 * std::sin (2 * pi * 0.7 * t) + 250 * std::sin (2 * pi * 1.9 * t);
                        f1.set (Biquad::Type::bandpass, s, 2.5, 0, sr); f2.set (Biquad::Type::bandpass, 2.3 * s, 4, 0, sr);
                    }
                    const float x = g.next();
                    c[i] = (f1.process (x) + 0.6f * f2.process (x)) * (float) (std::sin (pi * t / 2.5));
                }
            }
        else                                                     // metal
            for (int k = 0; k < 44; ++k)
                partial (h, sr, 180.0 * std::pow (1.0 + 0.5 * k, 1.17) * (1.0 + 0.03 * g.next()), 1.0 / (1 + 0.12 * k),
                         1.6 / (1 + 0.03 * k), 0.0006, g.next(), 0.5 + 0.5 * g.next());
        return h;
    }
    inline Stereo variant (Stereo h, int mode, double sr)
    {
        if (mode == 1) for (auto& c : h) std::reverse (c.begin(), c.end());
        if (mode == 2)                                           // difuso: granos de 60 ms en otro sitio
        {
            Rng g { 4242u };
            const auto n = (int) h[0].size(), gl = juce::jmin (n, (int) (0.06 * sr));
            Stereo o;
            for (auto& c : o) c.assign ((size_t) n, 0.0f);
            if (gl < 8) return h;
            for (int at = 0; at + gl <= n; at += gl / 4)
            {
                const int spread = (int) (0.35 * n), from = juce::jlimit (0, n - gl, at + (int) (g.next() * spread));
                for (size_t c = 0; c < 2; ++c)
                    for (int i = 0; i < gl; ++i)
                        o[c][(size_t) (at + i)] += h[c][(size_t) (from + i)] * (float) (0.5 - 0.5 * std::cos (2 * pi * i / gl));
            }
            return o;
        }
        return h;
    }
    // Lo construido se comparte entre efectos (clave: familia·100 + índice, y frecuencia)
    template <typename Fn>
    std::shared_ptr<const ConvKernel> cached (int id, double sr, Fn&& build)
    {
        static std::mutex m;
        static std::map<std::pair<int, int>, std::shared_ptr<const ConvKernel>> all;
        const std::lock_guard<std::mutex> lock (m);
        auto& k = all[{ id, (int) std::lround (sr) }];
        if (k == nullptr) k = ConvKernel::make (build(), sr);
        return k;
    }
    // El archivo, a la frecuencia del motor y como mucho `maxSeconds`, con un final suave
    inline Stereo fromFile (const FxAudio& a, double sr, double maxSeconds)
    {
        Stereo h;
        const double ratio = a.sampleRate / sr;
        const auto n = (size_t) juce::jlimit (1.0, maxSeconds * sr, std::floor ((double) a.l.size() / ratio));
        for (size_t c = 0; c < 2; ++c)
        {
            const auto& src = c == 0 ? a.l : a.r;
            h[c].assign (n, 0.0f);
            if (std::abs (ratio - 1.0) < 1.0e-9) std::copy (src.begin(), src.begin() + (std::ptrdiff_t) n, h[c].begin());
            else
            {
                juce::LagrangeInterpolator in;
                std::vector<float> pad (src); pad.resize (src.size() + 16, 0.0f);
                in.process (ratio, pad.data(), h[c].data(), (int) n);
            }
            const auto f = juce::jmin (n / 4, (size_t) (0.01 * sr));
            for (size_t i = 0; i < f; ++i) h[c][n - 1 - i] *= (float) i / (float) f;
        }
        return h;
    }
}

class ConvBase : public FxBase
{
public:
    using FxBase::FxBase;
    double getLatencySeconds() override { return Convolver::B / sampleRate; }
    double getTailLength() const override { return maxSeconds; }
    double fileSeconds() const override { return maxSeconds; }
    void fileLoaded (std::shared_ptr<const FxAudio> a) override { audio = std::move (a); buildFile(); }
    std::vector<float> extraMeters() override { const auto* k = kernel[(size_t) wanted (true)].load(); return { k != nullptr ? k->seconds : 0.0f }; }
protected:
    static constexpr double maxSeconds = 6.0;
    static constexpr int numKernels = 15;
    virtual int wanted (bool now) const = 0;                    // hueco que suena (now: valor sin suavizar)
    virtual void buildOwn() = 0;
    virtual void buildFile() = 0;
    virtual int decayIndex() const = 0;
    void publish (int slot, std::shared_ptr<const ConvKernel> k)
    {
        kernel[(size_t) slot].store (k.get(), std::memory_order_release);
        if (k != nullptr) keep.push_back (std::move (k));
    }
    void prepareFx (double sr) override
    {
        conv.prepare (sr, maxSeconds);
        pre[0].prepare ((int) (0.21 * sr)); pre[1].prepare ((int) (0.21 * sr));
        for (auto& d : dry) d.assign (Convolver::B, 0.0f);
        if (std::abs (builtRate - sr) > 0.5) { builtRate = sr; buildOwn(); buildFile(); }
        resetFx();
    }
    void resetFx() override
    {
        conv.reset();
        for (auto& d : pre) d.clear();
        for (auto& d : dry) std::fill (d.begin(), d.end(), 0.0f);
        hp.reset(); lp.reset(); dpos = 0; env = 0.0f; lastHp = lastLp = 0.0f;
    }
    void run (float* l, float* r, int n, float preMs, float lowcut, float highcut, float width, float duck, float mix, float outDb)
    {
        const auto* k = kernel[(size_t) wanted (false)].load (std::memory_order_acquire);
        if (std::abs (lowcut - lastHp) > 0.01f)  { lastHp = lowcut;  hp.set (Biquad::Type::highpass, lowcut, 0.7071, 0, sampleRate); }
        if (std::abs (highcut - lastLp) > 0.01f) { lastLp = highcut; lp.set (Biquad::Type::lowpass, highcut, 0.7071, 0, sampleRate); }
        const float decay = std::round (p (decayIndex())) / 100.0f, out = dbToGain (outDb), w = width / 100.0f;
        // Sin archivo cargado no hay reverb que mezclar: pasa la señal tal cual
        const float m = k != nullptr ? mix / 100.0f : 0.0f;
        const float up = onePole (5.0f, sampleRate), down = onePole (220.0f, sampleRate);
        const float d = juce::jmax (1.0f, preMs * 0.001f * (float) sampleRate);
        for (int i = 0; i < n; ++i)
        {
            float a = l[i], b = r[i];
            const float lev = juce::jmax (std::abs (a), std::abs (b));
            env += (lev > env ? up : down) * (lev - env);
            if (preMs > 0.05f)
            {
                pre[0].push (a); pre[1].push (b);
                a = pre[0].read (d); b = pre[1].read (d);
            }
            else { pre[0].push (a); pre[1].push (b); }
            conv.tick (a, b, k, decay);
            a = lp.process (hp.process (a, 0), 0); b = lp.process (hp.process (b, 1), 1);
            const float mid = 0.5f * (a + b), side = 0.5f * (a - b) * w;
            const float g = duck > 0.1f ? 1.0f / (1.0f + duck / 100.0f * 24.0f * env) : 1.0f;
            a = (mid + side) * g; b = (mid - side) * g;
            const float dl = dry[0][(size_t) dpos], dr = dry[1][(size_t) dpos];
            dry[0][(size_t) dpos] = l[i]; dry[1][(size_t) dpos] = r[i];
            if (++dpos >= Convolver::B) dpos = 0;
            l[i] = ((1.0f - m) * dl + m * a) * out;
            r[i] = ((1.0f - m) * dr + m * b) * out;
        }
    }
    std::array<std::atomic<const ConvKernel*>, (size_t) numKernels> kernel {};
    std::vector<std::shared_ptr<const ConvKernel>> keep;
    std::shared_ptr<const FxAudio> audio;
    double builtRate = 0.0;
private:
    Convolver conv;
    std::array<DelayLine, 2> pre;
    std::array<std::vector<float>, 2> dry;
    Biquad hp, lp;
    int dpos = 0;
    float env = 0.0f, lastHp = 0.0f, lastLp = 0.0f;
};

// AF-36
class ConvolutionFx : public ConvBase
{
public:
    ConvolutionFx (te::PluginCreationInfo i) : ConvBase (i, convolutionDesc()) {}
    AFO_FX_TYPE ("afoFxConvolution", convolutionDesc)
protected:
    int wanted (bool now) const override { return juce::jlimit (0, 6, now ? juce::roundToInt (target (0)) : choice (0)); }
    int decayIndex() const override { return 2; }
    void buildOwn() override
    {
        const double sr = builtRate;
        publish (1, ir::cached (1, sr, [sr] { return ir::room (sr, 0.55, 0.55f, 26, 0.05, 11u); }));
        publish (2, ir::cached (2, sr, [sr] { return ir::room (sr, 1.5, 0.5f, 30, 0.09, 22u); }));
        publish (3, ir::cached (3, sr, [sr] { return ir::room (sr, 2.1, 0.8f, 0, 0.01, 33u); }));
        publish (4, ir::cached (4, sr, [sr] { return ir::room (sr, 5.0, 0.35f, 40, 0.2, 44u); }));
        publish (5, ir::cached (5, sr, [sr] { return ir::spring (sr); }));
        publish (6, ir::cached (6, sr, [sr] { return ir::speaker (sr); }));
    }
    void buildFile() override
    {
        if (builtRate > 0.0) publish (0, audio != nullptr ? ConvKernel::make (ir::fromFile (*audio, builtRate, maxSeconds), builtRate) : nullptr);
    }
    void processFx (float* l, float* r, int n) override { run (l, r, n, p (1), p (3), p (4), p (5), 0.0f, p (6), p (7)); }
};

// AF-61
class CreativeConvFx : public ConvBase
{
public:
    CreativeConvFx (te::PluginCreationInfo i) : ConvBase (i, creativeconvDesc()) {}
    AFO_FX_TYPE ("afoFxCreativeConv", creativeconvDesc)
protected:
    int wanted (bool now) const override
    {
        const int s = now ? juce::roundToInt (target (0)) : choice (0), m = now ? juce::roundToInt (target (1)) : choice (1);
        return juce::jlimit (0, 4, s) * 3 + juce::jlimit (0, 2, m);
    }
    int decayIndex() const override { return 2; }
    void buildOwn() override
    {
        const double sr = builtRate;
        for (int s = 1; s <= 4; ++s)
            for (int m = 0; m < 3; ++m)
                publish (s * 3 + m, ir::cached (100 + s * 3 + m, sr, [=] { return ir::variant (ir::texture (s, sr), m, sr); }));
    }
    void buildFile() override
    {
        if (builtRate <= 0.0) return;
        for (int m = 0; m < 3; ++m)
            publish (m, audio != nullptr ? ConvKernel::make (ir::variant (ir::fromFile (*audio, builtRate, maxSeconds), m, builtRate), builtRate) : nullptr);
    }
    void processFx (float* l, float* r, int n) override { run (l, r, n, 0.0f, p (3), p (4), p (5), p (6), p (7), p (8)); }
};

//==============================================================================
// Espectro medio en 96 bandas logarítmicas (20 Hz … 20 kHz), en dB por hercio
struct ToneBands
{
    static constexpr int num = 96;
    using Bands = std::array<float, (size_t) num>;
    static double centre (int b) { return 20.0 * std::pow (1000.0, (b + 0.5) / num); }
    template <typename Power>                                   // power(k): potencia media del bin k
    static Bands from (Power&& power, int bins, double binHz)
    {
        Bands out {};
        for (int b = 0; b < num; ++b)
        {
            const double f0 = 20.0 * std::pow (1000.0, (double) b / num) / binHz, f1 = 20.0 * std::pow (1000.0, (double) (b + 1) / num) / binHz;
            const int k0 = juce::jlimit (1, bins - 1, (int) std::floor (f0 + 0.5)), k1 = juce::jlimit (k0, bins - 1, (int) std::ceil (f1 - 0.5));
            double s = 0.0;
            for (int k = k0; k <= k1; ++k) s += power (k);
            out[(size_t) b] = (float) (10.0 * std::log10 (s / (k1 - k0 + 1) + 1.0e-14));
        }
        return out;
    }
    static Bands smooth (const Bands& x, float octaves)
    {
        const double bandsPerOct = num / std::log2 (1000.0), s = juce::jmax (0.3, 0.5 * octaves * bandsPerOct);
        Bands y {};
        for (int b = 0; b < num; ++b)
        {
            double a = 0.0, w = 0.0;
            for (int j = juce::jmax (0, b - (int) (3 * s)); j <= juce::jmin (num - 1, b + (int) (3 * s)); ++j)
            {
                const double g = std::exp (-0.5 * (j - b) * (j - b) / (s * s));
                a += g * x[(size_t) j]; w += g;
            }
            y[(size_t) b] = (float) (a / w);
        }
        return y;
    }
};

// AF-73: mismo FIR de fase lineal que el Linear EQ; la curva es la diferencia entre el objetivo y lo medido
class MatchEq : public FxBase
{
    AFO_FX (MatchEq, "afoFxMatchEq", matcheqDesc)
    static constexpr int order = 13, N = 1 << order, B = N / 2, K = B, bins = N / 2 + 1, nb = ToneBands::num, shown = 48;
    double getLatencySeconds() override { return (B + K / 2) / sampleRate; }
    double getTailLength() const override { return 0.2; }
    double fileSeconds() const override { return 360.0; }

    // El tono de la referencia: media de toda la canción (los tramos casi en silencio no cuentan)
    void fileLoaded (std::shared_ptr<const FxAudio> a) override
    {
        auto v = std::make_unique<ToneBands::Bands>();
        bool ok = false;
        if (a != nullptr && a->l.size() > (size_t) N)
        {
            juce::dsp::FFT f (order);
            std::vector<float> w ((size_t) (2 * N));
            std::vector<double> acc ((size_t) bins, 0.0);
            for (size_t at = 0; at + N <= a->l.size(); at += N / 2)
            {
                double e = 0.0;
                for (int i = 0; i < N; ++i)
                {
                    const float x = 0.5f * (a->l[at + (size_t) i] + a->r[at + (size_t) i]);
                    e += x * x;
                    w[(size_t) i] = x * (0.5f - 0.5f * (float) std::cos (2 * pi * i / N));
                }
                if (e / N < 1.0e-6) continue;
                std::fill (w.begin() + N, w.end(), 0.0f);
                f.performFrequencyOnlyForwardTransform (w.data());
                for (int k = 0; k < bins; ++k) acc[(size_t) k] += (double) w[(size_t) k] * w[(size_t) k];
                ok = true;
            }
            if (ok) *v = ToneBands::from ([&] (int k) { return acc[(size_t) k]; }, bins, a->sampleRate / N);
        }
        publishRef (ok ? std::move (v) : nullptr);
    }
    // Lo aprendido: 96 de tu señal + 96 de la referencia (vale aunque falte el archivo)
    std::vector<float> learned() const override
    {
        std::vector<float> out;
        const auto* r = ref.load();
        if (frames.load() <= 0 && r == nullptr) return out;
        out.push_back ((float) frames.load());
        out.push_back (r != nullptr ? 1.0f : 0.0f);
        for (auto& m : mine) out.push_back (m.load());
        for (int b = 0; b < nb; ++b) out.push_back (r != nullptr ? (*r)[(size_t) b] : 0.0f);
        return out;
    }
    void setLearned (const std::vector<float>& v) override
    {
        if ((int) v.size() != 2 + 2 * nb) return;
        for (int b = 0; b < nb; ++b) mine[(size_t) b].store (v[(size_t) (2 + b)]);
        frames.store ((int) v[0]);
        if (v[1] > 0.5f && ref.load() == nullptr)
        {
            auto r = std::make_unique<ToneBands::Bands>();
            for (int b = 0; b < nb; ++b) (*r)[(size_t) b] = v[(size_t) (2 + nb + b)];
            publishRef (std::move (r));
        }
        dirty.store (true);
    }
    std::vector<float> extraMeters() override
    {
        std::vector<float> m { (float) (frames.load() * (double) B / sampleRate), maxDb.load() };
        for (auto& c : curve) m.push_back (c.load());
        return m;
    }
protected:
    void prepareFx (double) override
    {
        fft = std::make_unique<juce::dsp::FFT> (order);
        work.assign ((size_t) (2 * N), 0.0f); kern.assign ((size_t) (2 * N), 0.0f);
        work[0] = 1.0f; fft->performRealOnlyForwardTransform (work.data()); fft->performRealOnlyInverseTransform (work.data());
        scale = 1.0f / work[0];
        for (auto& c : ch) { c.in.assign (B, 0.0f); c.prev.assign (B, 0.0f); c.out.assign (B, 0.0f); c.tail.assign ((size_t) N, 0.0f); }
        acc.assign ((size_t) bins, 0.0);
        last.fill (1.0e9f);
        resetFx();
        design();
    }
    void resetFx() override
    {
        for (auto& c : ch) for (auto* v : { &c.in, &c.prev, &c.out, &c.tail }) std::fill (v->begin(), v->end(), 0.0f);
        pos = 0;
    }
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
            if (++pos >= B)
            {
                pos = 0;
                listen();
                design();
                for (auto& c : ch) { block (c); std::swap (c.in, c.prev); }
            }
        }
    }
private:
    struct Chan { std::vector<float> in, prev, out, tail; };
    void publishRef (std::unique_ptr<ToneBands::Bands> r)
    {
        ref.store (r.get(), std::memory_order_release);
        if (r != nullptr) refs.push_back (std::move (r));
        dirty.store (true);
    }
    // «Escuchar»: suma el espectro de la entrada (bloques solapados); al empezar, borra lo de antes
    void listen()
    {
        const bool on = choice (1) == 1;
        if (on && ! listening) { std::fill (acc.begin(), acc.end(), 0.0); heard = 0; }
        listening = on;
        if (! on) return;
        double e = 0.0;
        for (int i = 0; i < N; ++i)
        {
            const bool old = i < B;
            const auto j = (size_t) (old ? i : i - B);
            const float x = 0.5f * ((old ? ch[0].prev : ch[0].in)[j] + (old ? ch[1].prev : ch[1].in)[j]);
            e += x * x;
            work[(size_t) i] = x * (0.5f - 0.5f * (float) std::cos (2 * pi * i / N));
        }
        if (e / N < 1.0e-6) return;
        std::fill (work.begin() + N, work.end(), 0.0f);
        fft->performRealOnlyForwardTransform (work.data(), true);
        for (int k = 0; k < bins; ++k)
            acc[(size_t) k] += (double) work[(size_t) (2 * k)] * work[(size_t) (2 * k)] + (double) work[(size_t) (2 * k + 1)] * work[(size_t) (2 * k + 1)];
        ++heard;
        const auto b = ToneBands::from ([this] (int k) { return acc[(size_t) k]; }, bins, sampleRate / N);
        for (int i = 0; i < nb; ++i) mine[(size_t) i].store (b[(size_t) i]);
        frames.store (heard);
        dirty.store (true);
    }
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
        std::array<float, 8> v {};
        bool same = ! dirty.exchange (false);
        for (int i = 0; i < 8; ++i) { v[(size_t) i] = initialised ? p (i) : target (i); same = same && std::abs (v[(size_t) i] - last[(size_t) i]) < 1.0e-3f * juce::jmax (1.0f, std::abs (v[(size_t) i])); }
        if (same) return;
        last = v;
        ToneBands::Bands diff {};
        const auto* r = ref.load (std::memory_order_acquire);
        const int goal = juce::roundToInt (v[0]);
        // Mientras escucha, o si falta alguna de las dos mitades, no corrige
        if (juce::roundToInt (v[1]) == 0 && frames.load() > 0 && (goal > 0 || r != nullptr))
        {
            double mean = 0.0, w = 0.0;
            for (int b = 0; b < nb; ++b)
            {
                const double f = ToneBands::centre (b);
                const float t = goal == 0 ? (*r)[(size_t) b] : (float) (-(goal == 1 ? 3.0103 : 4.5) * std::log2 (f / 1000.0));
                diff[(size_t) b] = t - mine[(size_t) b].load();
                if (f >= v[5] && f <= v[6]) { mean += diff[(size_t) b]; w += 1.0; }
            }
            mean = w > 0.0 ? mean / w : 0.0;
            for (int b = 0; b < nb; ++b)
            {
                const double f = ToneBands::centre (b);              // fuera del margen, media octava hasta cero
                const double edge = juce::jmin (juce::jlimit (0.0, 1.0, 1.0 + 2.0 * std::log2 (f / v[5])), juce::jlimit (0.0, 1.0, 1.0 + 2.0 * std::log2 (v[6] / f)));
                diff[(size_t) b] = (float) ((diff[(size_t) b] - mean) * edge);
            }
            diff = ToneBands::smooth (diff, v[3]);
            for (auto& d : diff) d = juce::jlimit (-v[4], v[4], d * v[2] / 100.0f);
        }
        float mx = 0.0f;
        for (auto d : diff) mx = juce::jmax (mx, std::abs (d));
        maxDb.store (mx);
        for (int i = 0; i < shown; ++i) curve[(size_t) i].store (0.5f * (diff[(size_t) (2 * i)] + diff[(size_t) (2 * i + 1)]));
        std::fill (work.begin(), work.end(), 0.0f);
        for (int k = 0; k < bins; ++k)
        {
            const double f = juce::jmax (1.0, k * sampleRate / N), x = juce::jlimit (0.0, nb - 1.001, nb * std::log2 (f / 20.0) / std::log2 (1000.0) - 0.5);
            const auto b = (size_t) x;
            const float db = diff[b] + (float) (x - (double) b) * (diff[b + 1] - diff[b]) + v[7];
            const float m = std::pow (10.0f, db / 20.0f);
            work[(size_t) (2 * k)] = m;
            if (k > 0 && k < N / 2) work[(size_t) (2 * (N - k))] = m;
        }
        fft->performRealOnlyInverseTransform (work.data());
        std::fill (kern.begin(), kern.end(), 0.0f);
        for (int i = -K / 2; i <= K / 2; ++i)
            kern[(size_t) (i + K / 2)] = work[(size_t) ((i + N) % N)] * scale * (0.5f + 0.5f * (float) std::cos (2 * pi * i / (K + 2)));
        fft->performRealOnlyForwardTransform (kern.data());
    }
    std::unique_ptr<juce::dsp::FFT> fft;
    std::vector<float> work, kern;
    std::vector<double> acc;
    std::array<Chan, 2> ch;
    std::array<float, 8> last {};
    std::array<std::atomic<float>, (size_t) nb> mine {};
    std::array<std::atomic<float>, (size_t) shown> curve {};
    std::atomic<const ToneBands::Bands*> ref { nullptr };
    std::vector<std::unique_ptr<ToneBands::Bands>> refs;
    std::atomic<int> frames { 0 };
    std::atomic<float> maxDb { 0.0f };
    std::atomic<bool> dirty { true };
    bool listening = false;
    int heard = 0, pos = 0;
    float scale = 1.0f;
};

//==============================================================================
// AF-79
class ReferenceFx : public FxBase
{
    AFO_FX (ReferenceFx, "afoFxReference", referenceDesc)
    double fileSeconds() const override { return 360.0; }
    void fileLoaded (std::shared_ptr<const FxAudio> a) override
    {
        float lufs = -100.0f;
        if (a != nullptr)
        {
            auto m = std::make_unique<LoudnessMeter>();
            m->prepare (a->sampleRate);
            m->resetIntegrated();
            m->process (a->l.data(), a->r.data(), (int) a->l.size());
            lufs = m->integrated();
        }
        refLufs.store (lufs);
        audio.store (a.get(), std::memory_order_release);
        if (a != nullptr) keep.push_back (std::move (a));
        while (keep.size() > 3) keep.erase (keep.begin());      // son canciones enteras: solo las últimas
    }
    std::vector<float> extraMeters() override
    {
        const float m = mixLufs.load(), r = refLufs.load();
        return { m, r, m > -90.0f && r > -90.0f ? m - r : 0.0f };
    }
protected:
    void prepareFx (double sr) override { meter.prepare (sr); meter.resetIntegrated(); mixLufs.store (-100.0f); count = 0; fade = 0.0f; gain = 1.0f; }
    void processFx (float* l, float* r, int n) override
    {
        meter.process (l, r, n);
        if ((count += n) >= (int) (0.5 * sampleRate)) { count = 0; mixLufs.store (meter.integrated()); }
        const auto* a = audio.load (std::memory_order_acquire);
        const bool on = choice (0) == 1 && a != nullptr && ! rendering;      // al exportar, siempre tu mezcla
        if (! on && fade <= 0.0f) return;
        float g = dbToGain (p (2));
        if (choice (1) == 1 && mixLufs.load() > -90.0f && refLufs.load() > -90.0f) g *= dbToGain (juce::jlimit (-40.0f, 24.0f, mixLufs.load() - refLufs.load()));
        const float co = onePole (50.0f, sampleRate), step = 1.0f / (0.02f * (float) sampleRate);
        for (int i = 0; i < n; ++i)
        {
            fade = juce::jlimit (0.0f, 1.0f, fade + (on ? step : -step));
            gain += co * (g - gain);
            float x = 0.0f, y = 0.0f;
            if (a != nullptr)
            {
                double t = songPos + i / sampleRate;
                if (p (4) > 0.05f) t = std::fmod (t, (double) p (4));
                const double at = (t + p (3)) * a->sampleRate;
                const auto k = (int64_t) std::floor (at);
                const float f = (float) (at - (double) k);
                auto rd = [k] (const std::vector<float>& v, int o) { const auto j = k + o; return j >= 0 && j < (int64_t) v.size() ? v[(size_t) j] : 0.0f; };
                auto herm = [&] (const std::vector<float>& v)
                {
                    const float m1 = rd (v, -1), z = rd (v, 0), p1 = rd (v, 1), p2 = rd (v, 2);
                    const float c1 = 0.5f * (p1 - m1), c2 = m1 - 2.5f * z + 2.0f * p1 - 0.5f * p2, c3 = 0.5f * (p2 - m1) + 1.5f * (z - p1);
                    return ((c3 * f + c2) * f + c1) * f + z;
                };
                x = herm (a->l) * gain; y = herm (a->r) * gain;
            }
            l[i] += fade * (x - l[i]); r[i] += fade * (y - r[i]);
        }
    }
private:
    LoudnessMeter meter;
    std::atomic<const FxAudio*> audio { nullptr };
    std::vector<std::shared_ptr<const FxAudio>> keep;
    std::atomic<float> refLufs { -100.0f }, mixLufs { -100.0f };
    int count = 0;
    float fade = 0.0f, gain = 1.0f;
};

#undef AFO_FX

#define AFO_FX_FILES(X) \
    X(routingDesc, RoutingFx) \
    X(convolutionDesc, ConvolutionFx) \
    X(creativeconvDesc, CreativeConvFx) \
    X(matcheqDesc, MatchEq) \
    X(referenceDesc, ReferenceFx)

} // namespace afo::fx
