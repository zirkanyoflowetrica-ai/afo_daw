// El servicio MIDI de Windows puede tardar o no contestar nunca (Windows recién instalado, escritorio remoto,
// Windows Sandbox) y Tracktion lo consulta en el hilo de la ventana: el programa entero se quedaba congelado.
// Aquí se pregunta primero en un hilo aparte; mientras no conteste, Tracktion conserva la última lista de
// dispositivos (vacía al arrancar) y lo vuelve a intentar en su siguiente repaso. Ver cmake/deps.cmake.
#if defined(_WIN32)
#include <windows.h>
#include <mmsystem.h>

#include <chrono>
#include <condition_variable>
#include <cstdlib>
#include <mutex>
#include <thread>

namespace
{
struct Gate
{
    std::mutex lock;
    std::condition_variable done;
    void (*onLate)() = nullptr;        // avisa al motor cuando contesta tarde, para repasar al momento
    bool late = false;
    bool busy = false, answered = false;   // answered: contestó después del último repaso
};

Gate& gate()
{
    static auto* g = new Gate();   // sin destructor: el hilo puede seguir esperando al servicio al cerrar
    return *g;
}

unsigned long testDelayMs()        // AFO_MIDI_LENTO: las pruebas imitan un servicio que tarda
{
    char text[16] = {};
    return GetEnvironmentVariableA ("AFO_MIDI_LENTO", text, sizeof (text)) > 0 ? std::strtoul (text, nullptr, 10) : 0;
}
}

// Solo lo llama el hilo de la ventana. true = el servicio acaba de contestar y se puede repasar sin riesgo.
extern "C" bool afoMidiReady()
{
    auto& g = gate();
    std::unique_lock l (g.lock);

    if (g.answered)                    // tardó, pero ya ha contestado
    {
        g.answered = false;
        return true;
    }

    if (g.busy)
        return false;

    g.busy = true;
    std::thread ([&g]
    {
        if (auto ms = testDelayMs())
            Sleep (ms);

        midiInGetNumDevs();
        midiOutGetNumDevs();
        const std::scoped_lock s (g.lock);
        if (g.late && g.onLate != nullptr)
            g.onLate();
        g.late = false;
        g.busy = false;
        g.answered = true;
        g.done.notify_all();
    }).detach();

    const bool ok = g.done.wait_for (l, std::chrono::milliseconds (150), [&g] { return g.answered; });

    if (ok)
        g.answered = false;
    else
        g.late = true;

    return ok;
}

extern "C" void afoMidiOnLate (void (*f)())
{
    auto& g = gate();
    const std::scoped_lock l (g.lock);
    g.onLate = f;
}
#else
extern "C" bool afoMidiReady() { return true; }
extern "C" void afoMidiOnLate (void (*)()) {}
#endif
