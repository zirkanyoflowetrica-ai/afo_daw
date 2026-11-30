// El servicio MIDI de Windows puede no contestar (Windows Sandbox, instalación dañada): midiInGetNumDevs espera
// unos 20 minutos. JUCE lo llama en el hilo de la ventana, y además, colgado en CUALQUIER hilo, winmm bloquea
// DirectSound en todo el proceso. Por eso aquí no se llama a winmm: se mira el estado del servicio y, si está
// parado, lo despierta otro proceso (que se mata si no vuelve). Mientras tanto JUCE conserva su última lista.
// Lo instala afoMidiInstall() en el parche de cmake/deps.cmake.
#include <string>

extern "C" bool afoMidiReady();

#if defined(_WIN32)
#include <windows.h>

#include <atomic>
#include <chrono>
#include <cstdlib>
#include <mutex>
#include <thread>

namespace juce { extern bool (*afoMidiGate)(); }

namespace
{
using Clock = std::chrono::steady_clock;
constexpr int wakeLimitMs = 15000, answeredMs = 5000;
constexpr auto retryEvery = std::chrono::minutes (5);

struct Gate
{
    std::mutex lock;
    std::string waker;
    void (*onAwake)() = nullptr;       // avisa al motor para repasar en cuanto el servicio está listo
    std::atomic<bool> waking { false };
    std::atomic<long long> answered { 0 };  // cuándo acabó bien el proceso aparte: unos segundos se puede llamar sin servicio
    Clock::time_point lastTry {};
    const Clock::time_point start = Clock::now();
};

Gate& gate()
{
    static auto* g = new Gate();   // sin destructor: el hilo que espera al otro proceso puede seguir al cerrar
    return *g;
}

long long nowMs()
{
    return std::chrono::duration_cast<std::chrono::milliseconds> (Clock::now().time_since_epoch()).count();
}

bool pretendAsleep()               // AFO_MIDI_LENTO (ms): las pruebas imitan un servicio que no contesta ese tiempo
{
    char text[16] = {};
    if (GetEnvironmentVariableA ("AFO_MIDI_LENTO", text, sizeof (text)) == 0)
        return false;
    return Clock::now() - gate().start < std::chrono::milliseconds (std::strtoul (text, nullptr, 10));
}

bool serviceReady()
{
    if (pretendAsleep())
        return false;

    static const SC_HANDLE manager = OpenSCManagerW (nullptr, nullptr, SC_MANAGER_CONNECT);
    if (manager == nullptr)
        return true;
    static const SC_HANDLE service = OpenServiceW (manager, L"midisrv", SERVICE_QUERY_STATUS);
    if (service == nullptr)
        return true;               // Windows sin servicio MIDI: winmm habla directamente con el controlador
    SERVICE_STATUS s {};
    return ! QueryServiceStatus (service, &s) || s.dwCurrentState == SERVICE_RUNNING;
}

// El otro proceso muere con este (incluso si este se cierra de golpe): no queda nada abierto que bloquee
// reinstalar o desinstalar.
HANDLE tiedToUs()
{
    static const HANDLE job = []
    {
        auto h = CreateJobObjectW (nullptr, nullptr);
        JOBOBJECT_EXTENDED_LIMIT_INFORMATION info {};
        info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
        SetInformationJobObject (h, JobObjectExtendedLimitInformation, &info, sizeof (info));
        return h;
    }();
    return job;
}

void wake (std::string command)
{
    auto& g = gate();
    std::wstring line ((size_t) MultiByteToWideChar (CP_UTF8, 0, command.c_str(), -1, nullptr, 0), 0);
    MultiByteToWideChar (CP_UTF8, 0, command.c_str(), -1, line.data(), (int) line.size());
    STARTUPINFOW si {};
    si.cb = sizeof (si);
    PROCESS_INFORMATION pi {};

    if (CreateProcessW (nullptr, line.data(), nullptr, nullptr, FALSE, CREATE_NO_WINDOW | CREATE_SUSPENDED, nullptr, nullptr, &si, &pi))
    {
        AssignProcessToJobObject (tiedToUs(), pi.hProcess);
        ResumeThread (pi.hThread);
        bool running = false, ended = false;

        for (int ms = 0; ms < wakeLimitMs && ! running && ! ended; ms += 50)
        {
            ended = WaitForSingleObject (pi.hProcess, 50) == WAIT_OBJECT_0;
            running = serviceReady();
        }

        DWORD code = 1;
        if (ended && GetExitCodeProcess (pi.hProcess, &code) && code == 0 && ! pretendAsleep())
            g.answered = nowMs();
        if (! ended && ! running)
            TerminateProcess (pi.hProcess, 1);

        CloseHandle (pi.hThread);
        CloseHandle (pi.hProcess);

        const std::scoped_lock l (g.lock);
        if ((running || g.answered != 0) && g.onAwake != nullptr)
            g.onAwake();
    }

    g.waking = false;
}
}

// Solo lo llama el hilo de la ventana. true = se puede repasar el MIDI sin riesgo de esperar.
extern "C" bool afoMidiReady()
{
    auto& g = gate();

    if (serviceReady() || (g.answered != 0 && nowMs() - g.answered < answeredMs))
        return true;

    const std::scoped_lock l (g.lock);
    const auto now = Clock::now();

    if (! g.waking && ! g.waker.empty() && (g.lastTry == Clock::time_point() || now - g.lastTry > retryEvery))
    {
        g.lastTry = now;
        g.waking = true;
        std::thread (wake, g.waker).detach();
    }

    return false;
}

extern "C" void afoMidiOnAwake (void (*f)())
{
    auto& g = gate();
    const std::scoped_lock l (g.lock);
    g.onAwake = f;
}

void afoMidiWaker (const std::string& command)
{
    auto& g = gate();
    const std::scoped_lock l (g.lock);
    g.waker = command;
}
void afoMidiInstall() { juce::afoMidiGate = afoMidiReady; }
#else
void afoMidiInstall() {}
extern "C" bool afoMidiReady() { return true; }
extern "C" void afoMidiOnAwake (void (*)()) {}
void afoMidiWaker (const std::string&) {}
#endif
