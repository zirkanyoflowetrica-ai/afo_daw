#include "AfoEngine.h"

#include <juce_audio_utils/juce_audio_utils.h>
#include <tracktion_engine/tracktion_engine.h>

#include "AfoPlugins.h"
#include "AfoLoudness.h"
#include "fx/FxPlugins.h"
#include "fx/VocalAlign.h"
#include "fx/PitchEdit.h"

#include <array>
#include <cmath>
#include <stdexcept>

namespace te = tracktion;

extern "C" void afoMidiOnAwake (void (*)());   // MidiGate.cpp
void afoMidiInstall();

namespace afo
{

namespace
{
    constexpr double renderPadSeconds = 1.0;     // silencio previo de cada render (se recorta)

    // Copia `src` (WAV) en `dst` sin sus primeras `skip` muestras, a 24 bits como el render de Tracktion
    bool trimWavStart (const juce::File& src, const juce::File& dst, int skip)
    {
        juce::WavAudioFormat wav;
        std::unique_ptr<juce::AudioFormatReader> reader (wav.createReaderFor (new juce::FileInputStream (src), true));
        if (reader == nullptr || reader->lengthInSamples <= skip)
            return false;
        auto os = std::make_unique<juce::FileOutputStream> (dst);
        if (! os->openedOk())
            return false;
        std::unique_ptr<juce::AudioFormatWriter> writer (wav.createWriterFor (os.get(), reader->sampleRate, reader->numChannels,
                                                                             24, reader->metadataValues, 0));
        if (writer == nullptr)
            return false;
        os.release();
        return writer->writeFromAudioReader (*reader, skip, reader->lengthInSamples - skip);
    }

    synth::Params toParams (const SynthSettings& s)
    {
        synth::Params p;
        p.mode = s.mode; p.wave = s.wave; p.vel = s.vel; p.bri = s.bri; p.sus = s.sus; p.vol = s.vol; p.tun = s.tun; p.rev = s.rev;
        p.glide = s.glide; p.drive = s.drive; p.punch = s.punch;
        p.arp = s.arp; p.arpRate = s.arpRate; p.arpOct = s.arpOct; p.arpGate = s.arpGate;
        for (size_t i = 0; i < 8 && i < s.lanes.size(); ++i)
        {
            const auto& l = s.lanes[i];
            if (l.size() > 0) p.dTun[i] = l[0];
            if (l.size() > 1) p.dDec[i] = l[1];
            if (l.size() > 2) p.dTone[i] = l[2];
            if (l.size() > 3) p.dLvl[i] = l[3];
            if (l.size() > 4) p.dPan[i] = l[4];
            if (l.size() > 5) p.dChoke[i] = l[5];
        }
        float* an[] = { &p.anDet, &p.anCut, &p.anRes, &p.anEnv, &p.anAtk, &p.anRel };
        for (size_t i = 0; i < 6 && i < s.analog.size(); ++i)
            *an[i] = s.analog[i];
        if (! s.wavetable.empty()) p.wtTab = (int) std::lround (s.wavetable[0]);
        float* wt[] = { &p.wtPos, &p.wtEnv, &p.wtLfo, &p.wtAtk, &p.wtRel };
        for (size_t i = 1; i < 6 && i < s.wavetable.size(); ++i)
            *wt[i - 1] = s.wavetable[i];
        const auto& sm = s.sampler;
        if (sm.size() > 0) p.smRoot = juce::jlimit (0, 127, (int) std::lround (sm[0]));
        if (sm.size() > 1) p.smStart = sm[1];
        if (sm.size() > 2) p.smLoop = sm[2] > 0.5f;
        if (sm.size() > 3) p.smLoopAt = sm[3];
        if (sm.size() > 4) p.smAtk = sm[4];
        if (sm.size() > 5) p.smRel = sm[5];
        const auto num = [] (const std::vector<float>& v, size_t i, int def) { return i < v.size() ? (int) std::lround (v[i]) : def; };
        const auto fill = [] (const std::vector<float>& v, size_t from, std::initializer_list<float*> to)
        {
            for (auto* t : to) { if (from < v.size()) *t = v[from]; ++from; }
        };
        p.fmAlg = num (s.fm, 0, p.fmAlg);
        fill (s.fm, 1, { &p.fmRatio, &p.fmIndex, &p.fmFb, &p.fmDec, &p.fmAtk, &p.fmRel });
        p.grRoot = num (s.granular, 0, p.grRoot);
        fill (s.granular, 1, { &p.grPos, &p.grSpray, &p.grSize, &p.grDens, &p.grMove, &p.grAtk, &p.grRel });
        p.kyType = num (s.keys, 0, p.kyType);
        fill (s.keys, 1, { &p.kyTone, &p.kyHit, &p.kyTrem, &p.kyRel });
        p.pmType = num (s.physical, 0, p.pmType);
        fill (s.physical, 1, { &p.pmDecay, &p.pmBright, &p.pmPos, &p.pmNoise, &p.pmRel });
        p.scale = juce::jlimit (0, synth::numScales, num (s.midi, 0, 0));
        p.scaleRoot = juce::jlimit (0, 11, num (s.midi, 1, 0));
        p.chord = juce::jlimit (0, synth::numChords, num (s.midi, 2, 0));
        p.chordInv = juce::jlimit (0, 3, num (s.midi, 3, 0));
        fill (s.midi, 4, { &p.strum, &p.humTime, &p.humVel });
        p.humSeed = num (s.midi, 7, 1);
        return p;
    }

    juce::File toFile (const std::string& p)  { return juce::File (juce::String::fromUTF8 (p.c_str())); }
    std::string toStd (const juce::String& s) { return s.toStdString(); }

    float clampDb (float db) { return juce::jlimit (-100.0f, 12.0f, db); }

    void requireMessageThread()
    {
        auto* mm = juce::MessageManager::getInstanceWithoutCreating();
        if (mm == nullptr || ! mm->isThisTheMessageThread())
            throw std::runtime_error ("afo_audio: el motor debe usarse desde el hilo que lo creó (hilo de mensajes).");
    }
}

//==============================================================================
struct TrackSlot
{
    int id = 0;
    te::AudioTrack::Ptr track;
    te::LevelMeasurer::Client meter;
    TrackInfo info;
    AfoSynthPlugin* synth = nullptr;         // solo en pistas de Instrumento/Batería
    AfoSynthPlugin::Kit drumKit;             // golpes grabados de la batería (para escuchar un pad)
    te::Plugin::Ptr instrument;              // instrumento VST3 externo (sustituye al sintetizador)
    std::string instrumentId;
    AfoMeterPlugin* loud = nullptr;          // medidor de sonoridad tras el fader
    int auxBus = -1;                         // pista Aux: bus que recibe (su Aux Return va primero)
    float staticDb = 0.0f, staticPan = 0.0f; // fader y paneo fijos (a los que se vuelve sin curva)
};

// Configuración de Tracktion dentro de la carpeta de datos de AllForOne (nada fuera de ella)
struct LocalPropertyStorage : public te::PropertyStorage
{
    LocalPropertyStorage (juce::String appName, juce::File dir) : te::PropertyStorage (appName), folder (dir) {}
    juce::File getAppPrefsFolder() override { folder.createDirectory(); return folder; }
    juce::File folder;
};

// Las tareas de Tracktion «con barra de progreso» (medir la mezcla) se ejecutan aquí mismo:
// AllForOne no tiene la interfaz de Tracktion y el motor se usa desde un solo hilo
struct AfoUIBehaviour : public te::UIBehaviour
{
    juce::String lastWarning;
    void showWarningMessage (const juce::String& message) override
    {
        lastWarning << (lastWarning.isEmpty() ? "" : "\n") << message;
    }
    void showWarningAlert (const juce::String& title, const juce::String& message) override
    {
        lastWarning = title + ": " + message;
    }
    void runTaskWithProgressBar (te::ThreadPoolJobWithProgress& t) override
    {
        while (t.runJob() == juce::ThreadPoolJob::jobNeedsRunningAgain) {}
    }
};

// Cadenas de efectos sin el tope de Tracktion (16 por pista, 4 en el master): el límite real es la CPU
struct AfoEngineBehaviour : public te::EngineBehaviour
{
    te::EditLimits getEditLimits() override
    {
        te::EditLimits l;
        l.maxPluginsOnTrack = 512;
        l.maxNumMasterPlugins = 512;
        return l;
    }
};

struct PreviewPlayer
{
    juce::AudioFormatManager formats;
    std::map<std::string, std::shared_ptr<const synth::Sample>> drumSamples;   // ruta|fecha → golpe leído
    juce::AudioTransportSource transport;
    juce::AudioSourcePlayer player;
    std::unique_ptr<juce::PositionableAudioSource> source;   // archivo, o nota sintetizada en memoria
    juce::AudioDeviceManager* dm = nullptr;
    std::string path;

    PreviewPlayer() { formats.registerBasicFormats(); player.setSource (&transport); }
    ~PreviewPlayer() { detach(); transport.setSource (nullptr); }
    void attach (juce::AudioDeviceManager& d) { if (dm == nullptr) { dm = &d; dm->addAudioCallback (&player); } }
    void detach() { if (dm != nullptr) { dm->removeAudioCallback (&player); dm = nullptr; } }
};

struct Engine::Impl
{
    static inline te::Engine* midiOwner = nullptr;   // el motor que repasa el MIDI si el servicio contesta tarde (solo hilo de mensajes)
    juce::ScopedJuceInitialiser_GUI juceInit;   // crea MessageManager en este hilo
    std::unique_ptr<te::Engine> engine;
    // FX Lab: un bus por FX Lab (id del efecto «FX Lab»). Se declaran antes que el Edit para que vivan
    // más que los plugins que los leen; uno quitado se queda sin enlazar, no se libera
    std::map<int, std::unique_ptr<fx::FxLabBus>> labBuses;
    struct LabAssign { int labId = 0; MacroAssign a; };
    std::vector<LabAssign> labAssigns;
    std::unique_ptr<te::Edit> edit;
    std::map<int, std::unique_ptr<TrackSlot>> slots;
    int nextId = 1;

    // Sonda de latencia: un callback más del dispositivo, solo mientras se mide
    struct LatencyProbe : public juce::AudioIODeviceCallback
    {
        LatencyProbe (int channels, double sr) : burst (Engine::latencyBurst()), rate (sr)
        {
            in.setSize (juce::jlimit (1, 8, channels), juce::roundToInt (sr * 1.0) + (int) burst.size());
            in.clear();
        }
        void audioDeviceIOCallbackWithContext (const float* const* inputs, int numIn, float* const* outputs, int numOut, int n,
                                               const juce::AudioIODeviceCallbackContext&) override
        {
            for (int o = 0; o < numOut; ++o)
                if (outputs[o] != nullptr)
                    for (int i = 0; i < n; ++i)
                        outputs[o][i] = pos + i < (int) burst.size() && o < 2 ? burst[(size_t) (pos + i)] : 0.0f;
            const int room = juce::jmin (n, in.getNumSamples() - pos);
            for (int c = 0; c < in.getNumChannels() && c < numIn && room > 0; ++c)
                if (inputs[c] != nullptr)
                    in.copyFrom (c, pos, inputs[c], room);
            pos += juce::jmax (0, room);
            if (room < n)
                full = true;
        }
        void audioDeviceAboutToStart (juce::AudioIODevice*) override {}
        void audioDeviceStopped() override {}
        std::vector<float> burst;
        juce::AudioBuffer<float> in;
        double rate = 48000;
        int pos = 0, reported = 0;
        std::atomic<bool> full { false };
    };
    std::unique_ptr<LatencyProbe> probe;
    LatencyResult latency;

    te::LevelMeasurer::Client masterClient;
    AfoMasterPlugin* master = nullptr;          // pertenece al Edit
    AfoMeterPlugin* masterLoud = nullptr;       // sonoridad tras la sección master
    AfoBusPlugin* mixBus = nullptr;             // bus de mezcla: efectos del bus delante, rack de master detrás

    // Efectos nativos insertados (el Edit es el dueño; aquí solo referencias)
    // fx == nullptr: plugin VST3 externo (extId)
    struct FxSlot { int id = 0, trackId = 0; te::Plugin::Ptr plugin; fx::FxBase* fx = nullptr; std::string extId; };
    std::map<int, FxSlot> fxSlots;
    int nextFxId = 1;

    // Plugins VST3 externos
    juce::File dataFolder;
    juce::KnownPluginList known;
    bool knownLoaded = false;
    std::vector<te::Plugin::Ptr> keep;
    std::map<te::Plugin*, std::unique_ptr<juce::DocumentWindow>> windows;
    juce::File pluginsFile() const { return dataFolder.getChildFile ("plugins_vst3.xml"); }
    void loadKnownPlugins();
    juce::PluginDescription findPlugin (const std::string& id);
    te::ExternalPlugin* createExternal (const std::string& id, const std::string& state);
    std::string stateOf (te::Plugin&);
    bool showEditor (te::Plugin&);
    void closeEditor (te::Plugin*);

    // Grabación
    int armedTrack = 0;
    bool monitor = false;
    te::WaveInputDevice* armedInput = nullptr;
    // ALFA-13: lo que mueve el controlador. Llega en el hilo MIDI (no el de audio) y la interfaz lo recoge.
    struct CcListener : public te::PhysicalMidiInputDevice::Listener
    {
        void handleIncomingMidiMessage (const juce::MidiMessage& m) override
        {
            if (m.isController())
                push (m.getChannel(), m.getControllerNumber(), m.getControllerValue());
        }
        void push (int ch, int cc, int v)
        {
            const std::scoped_lock l (lock);
            if (queue.size() < 1024)
                queue.emplace_back (ch, cc, v);
        }
        std::mutex lock;
        std::vector<std::tuple<int, int, int>> queue;
    };
    CcListener ccListener;
    std::vector<std::shared_ptr<te::MidiInputDevice>> ccDevices;
    void closeMidiInputs()
    {
        for (auto& d : ccDevices)
            if (auto* p = dynamic_cast<te::PhysicalMidiInputDevice*> (d.get()))
                p->removeListener (&ccListener);
        ccDevices.clear();
    }

    std::map<int, juce::String> wantedOut;                  // ALFA-12: salida pedida (pista → nombre)
    te::WaveOutputDevice* waveOut (const juce::String& name)
    {
        for (auto* d : engine->getDeviceManager().getWaveOutputDevices())
            if (d != nullptr && d->getName() == name)
                return d;
        return nullptr;
    }
    // true si cambió por dónde sale alguna pista
    bool routeOutputs()
    {
        bool changed = false;
        auto* main = engine->getDeviceManager().getDefaultWaveOutDevice();
        for (auto& [id, name] : wantedOut)
        {
            auto it = slots.find (id);
            if (it == slots.end())
                continue;
            auto& out = it->second->track->getOutput();
            auto* dev = name.isEmpty() ? nullptr : waveOut (name);
            if (dev != nullptr && dev->isEnabled() && dev != main)
            {
                if (out.getOutputDevice (false) != dev) { out.setOutputToDeviceID (dev->getDeviceID()); changed = true; }
            }
            else if (! out.usesDefaultAudioOut()) { out.setOutputToDefaultDevice (false); changed = true; }
        }
        return changed;
    }
    bool toMaster (te::AudioTrack& t)
    {
        auto& out = t.getOutput();
        return out.usesDefaultAudioOut() || out.getOutputDevice (false) == engine->getDeviceManager().getDefaultWaveOutDevice();
    }

    std::shared_ptr<te::MidiInputDevice> armedMidi;      // G2: «All MIDI Ins» dirigida a armedTrack
    std::vector<te::EditItemID> clipsBeforeRec;          // G2: clips de la pista antes de grabar MIDI
    std::map<int, te::FolderTrack::Ptr> vcaFolders;      // G6: grupos VCA por id
    int nextVcaId = 1;
    std::map<int, te::WaveInputDevice*> armedSet;        // G3: todas las pistas armadas y su entrada
    std::map<int, std::vector<te::EditItemID>> clipsBefore;   // G3: clips de cada pista armada antes de grabar
    std::map<int, std::vector<std::string>> takesOf;     // G3: archivos de la última grabación de cada pista
    std::map<int, std::pair<std::string, std::vector<ClipInfo>>> baseOf;   // G3: audio y clips de cada pista antes de grabar
    te::LevelMeasurer::Client inputClient;
    double recordStart = 0.0;
    te::EditPlaybackContext* attachedContext = nullptr;
    PreviewPlayer preview;

    Impl (const std::string& appName, const std::string& dataDir)
    {
        juce::File base = dataDir.empty() ? juce::File::getSpecialLocation (juce::File::tempDirectory).getChildFile (appName)
                                          : toFile (dataDir);
        dataFolder = base;
        afoMidiInstall();            // antes del motor: ya al abrir el dispositivo guardado se consulta el MIDI
        engine = std::make_unique<te::Engine> (std::make_unique<LocalPropertyStorage> (juce::String (appName), base.getChildFile ("tracktion")),
                                               std::make_unique<AfoUIBehaviour>(), std::make_unique<AfoEngineBehaviour>());
        midiOwner = engine.get();
        afoMidiOnAwake ([] { juce::MessageManager::callAsync ([] { if (midiOwner != nullptr) midiOwner->getDeviceManager().rescanMidiDeviceList(); }); });
        engine->getPluginManager().createBuiltInType<AfoSynthPlugin>();
        engine->getPluginManager().createBuiltInType<AfoMasterPlugin>();
        engine->getPluginManager().createBuiltInType<AfoMeterPlugin>();
        engine->getPluginManager().createBuiltInType<AfoBusPlugin>();
        fx::registerFx (engine->getPluginManager());
        // Las piezas del FX Lab procesan el bloque entero (sin troceo por automatización): así las
        // tres comparten la posición del bloque. Los demás plugins siguen con la automatización fina
        engine->getPluginManager().canUseFineGrainAutomation = [] (te::Plugin& p) { return dynamic_cast<fx::FxLabPart*> (&p) == nullptr; };

        // Edit vacío en memoria. El formato de proyecto .afo (V0.2) guardará su estado.
        auto editFile = base.getChildFile ("sesion").getChildFile ("session.tracktionedit");
        editFile.getParentDirectory().createDirectory();
        edit = te::createEmptyEdit (*engine, editFile);
        if (auto mv = edit->getMasterVolumePlugin())
            mv->setVolumeDb (0.0f);   // Tracktion crea el master a -3 dB; AllForOne parte de unidad
        edit->setCountInMode (te::Edit::CountIn::none);   // grabar empieza al pulsar
        // Bus de mezcla: lo primero del master; su id de cadena es mixBusId
        auto bp = edit->getPluginCache().createNewPlugin (AfoBusPlugin::xmlTypeName, {});
        mixBus = dynamic_cast<AfoBusPlugin*> (bp.get());
        if (mixBus == nullptr)
            throw std::runtime_error ("afo_audio: no se pudo crear el bus de mezcla");
        edit->getMasterPluginList().insertPlugin (bp, -1, nullptr);
        // Sección master propia (fader, saturación, tono, limitador, VU) al final de la cadena del master
        auto mp = edit->getPluginCache().createNewPlugin (AfoMasterPlugin::xmlTypeName, {});
        master = dynamic_cast<AfoMasterPlugin*> (mp.get());
        if (master == nullptr)
            throw std::runtime_error ("afo_audio: no se pudo crear la sección master");
        edit->getMasterPluginList().insertPlugin (mp, -1, nullptr);
        auto lp = edit->getPluginCache().createNewPlugin (AfoMeterPlugin::xmlTypeName, {});
        masterLoud = dynamic_cast<AfoMeterPlugin*> (lp.get());
        edit->getMasterPluginList().insertPlugin (lp, -1, nullptr);
        edit->getTransport().ensureContextAllocated();
        attachMasterMeter();
    }

    ~Impl()
    {
        preview.transport.stop();
        preview.detach();
        if (edit != nullptr)
            edit->getTransport().stop (false, true);

        if (probe != nullptr)
            engine->getDeviceManager().deviceManager.removeAudioCallback (probe.get());
        closeMidiInputs();
        windows.clear();                         // las ventanas de los plugins, antes que los plugins
        detachMasterMeter();
        if (armedInput != nullptr)
            armedInput->levelMeasurer.removeClient (inputClient);
        fxSlots.clear();

        for (auto& [id, slot] : slots)
            if (auto* lm = slot->track->getLevelMeterPlugin())
                lm->measurer.removeClient (slot->meter);

        slots.clear();
        vcaFolders.clear();
        edit.reset();
        if (midiOwner == engine.get())
            midiOwner = nullptr;
        engine.reset();
    }

    // Tracktion puede recrear el EditPlaybackContext (y el nuevo puede ocupar la misma dirección
    // que el anterior), así que no basta con comparar punteros: en cada lectura se vuelve a
    // registrar el cliente en el contexto ACTUAL. removeClient/addClient son baratos y seguros.
    // Medidor de sonoridad al final de la pista (después del volumen/pan)
    void addLoudness (TrackSlot& s)
    {
        auto p = edit->getPluginCache().createNewPlugin (AfoMeterPlugin::xmlTypeName, {});
        s.loud = dynamic_cast<AfoMeterPlugin*> (p.get());
        s.track->pluginList.insertPlugin (p, -1, nullptr);
    }

    static Loudness read (AfoMeterPlugin* p)
    {
        Loudness l;
        if (p == nullptr) return l;
        auto& m = p->meter;
        l.peakDb = m.readPeakDb(); l.maxPeakDb = m.maxPeakDb(); l.rmsDb = juce::jmax (-100.0f, m.rmsValue());
        l.momentary = juce::jmax (-100.0f, m.momentary()); l.shortTerm = juce::jmax (-100.0f, m.shortTerm());
        l.integrated = m.integrated();
        return l;
    }

    // Pistas que suenan (respeta solo y silencio), como índices de te::getAllTracks
    juce::BigInteger audibleTracks()
    {
        auto all = te::getAllTracks (*edit);
        bool anySolo = false;
        for (auto& [id, s] : slots)
            anySolo = anySolo || s->track->isSolo (false);
        juce::BigInteger audible;
        for (auto& [id, s] : slots)
        {
            const bool hear = anySolo ? (s->track->isSolo (false) || s->track->isSoloIsolate (false)) && ! s->track->isMuted (false)
                                      : ! s->track->isMuted (false);
            const int index = all.indexOf (s->track.get());
            if (hear && index >= 0 && toMaster (*s->track))   // lo que sale por otra salida no es parte de la mezcla
                audible.setBit (index);
        }
        return audible;
    }

    void attachMasterMeter()
    {
        auto* ctx = edit->getCurrentPlaybackContext();
        if (ctx != nullptr)
        {
            ctx->masterLevels.removeClient (masterClient);
            ctx->masterLevels.addClient (masterClient);
        }
        attachedContext = ctx;
    }

    void detachMasterMeter()
    {
        if (edit != nullptr)
            if (auto* ctx = edit->getCurrentPlaybackContext())
                ctx->masterLevels.removeClient (masterClient);
        attachedContext = nullptr;
    }

    te::PluginList& pluginList (int trackId) const
    {
        return trackId == 0 || trackId == mixBusId ? edit->getMasterPluginList() : slot (trackId).track->pluginList;
    }

    // Efectos de una pista en el orden de la cadena
    std::vector<const FxSlot*> chain (int trackId) const
    {
        std::vector<const FxSlot*> c;
        for (auto& [id, f] : fxSlots)
            if (f.trackId == trackId) c.push_back (&f);
        auto& list = pluginList (trackId);
        std::sort (c.begin(), c.end(), [&] (auto* a, auto* b) { return list.indexOf (a->plugin.get()) < list.indexOf (b->plugin.get()); });
        return c;
    }

    // G5: una pista congelada suena desde su audio renderizado: lo que lo cambiaría se rechaza
    void unfrozen (int trackId) const
    {
        if (trackId == 0 || trackId == mixBusId) return;
        auto it = slots.find (trackId);
        if (it != slots.end() && it->second->track != nullptr && it->second->track->isFrozen (te::Track::individualFreeze))
            throw std::runtime_error ("La pista «" + it->second->info.name + "» está congelada: descongélala para editarla");
    }
    void unfrozenFx (int effectId) const
    {
        auto it = fxSlots.find (effectId);
        if (it != fxSlots.end()) unfrozen (it->second.trackId);
    }

    // Plugin delante del cual van los efectos: el volumen/pan de la pista o la sección master
    te::Plugin* anchor (int trackId) const
    {
        if (trackId == 0) return master;
        if (trackId == mixBusId) return mixBus;
        auto& s = slot (trackId);
        auto* vol = s.track->getVolumePlugin();
        // Los envíos pre-fader van justo antes del fader: los efectos se insertan delante de ellos
        auto& list = s.track->pluginList;
        const int volAt = list.indexOf (vol);
        for (int i = 0; i < volAt; ++i)
            if (dynamic_cast<te::AuxSendPlugin*> (list[i]) != nullptr)
                return list[i];
        return vol;
    }

    te::AuxSendPlugin* findSend (int trackId, int bus) const
    {
        for (auto* p : slot (trackId).track->pluginList)
            if (auto* a = dynamic_cast<te::AuxSendPlugin*> (p); a != nullptr && a->getBusNumber() == bus)
                return a;
        return nullptr;
    }

    fx::FxLabBus& labBus (int labId)
    {
        auto& b = labBuses[labId];
        if (b == nullptr) b = std::make_unique<fx::FxLabBus>();
        return *b;
    }

    // Enlaza los FX Lab de una pista: «FX Lab» → rama A → «Rama B» → rama B → «Fin», cada rama con la
    // latencia de sus efectos activos (los desactivados no suenan ni retrasan), y aplica las macros.
    // Se llama tras cualquier cambio de la cadena (añadir, quitar, mover, activar, parámetros)
    void relinkLabs (int trackId)
    {
        auto c = chain (trackId);
        const double sr = engine->getDeviceManager().getSampleRate() > 0 ? engine->getDeviceManager().getSampleRate() : 48000.0;
        for (auto* f : c)
            if (auto* part = dynamic_cast<fx::FxLabPart*> (f->fx))
            {
                part->bus.store (nullptr);
                if (dynamic_cast<fx::FxLabFx*> (f->fx) != nullptr) labBus (f->id).linked.store (false);
            }
        for (size_t i = 0; i < c.size(); ++i)
        {
            auto* s = dynamic_cast<fx::FxLabFx*> (c[i]->fx);
            if (s == nullptr) continue;
            fx::FxLabPart* split = nullptr; fx::FxLabPart* end = nullptr;
            int la = 0, lb = 0;
            for (size_t j = i + 1; j < c.size() && end == nullptr; ++j)
            {
                auto* f = c[j]->fx;
                if (dynamic_cast<fx::FxLabFx*> (f) != nullptr) break;
                if (auto* m = dynamic_cast<fx::FxLabSplitFx*> (f)) { if (split != nullptr) break; split = m; continue; }
                if (auto* e = dynamic_cast<fx::FxLabEndFx*> (f)) { if (split != nullptr) end = e; break; }
                if (c[j]->fx != nullptr) c[j]->fx->prepareIfNew (sr);
                if (c[j]->plugin->isEnabled())
                    (split == nullptr ? la : lb) += juce::roundToInt (c[j]->plugin->getLatencySeconds() * sr);
            }
            if (end == nullptr || la + lb > fx::FxLabBus::ringSize - 16384)
                continue;
            auto& bus = labBus (c[i]->id);
            bus.latA.store (la); bus.latB.store (lb);
            s->bus.store (&bus); split->bus.store (&bus); end->bus.store (&bus);
            bus.linked.store (true);
        }
        // Macros: las de los efectos de esta pista, desde su FX Lab si está en la misma pista y enlazado
        for (auto* f : c)
            if (f->fx != nullptr) f->fx->clearModulations();
        for (auto& la : labAssigns)
        {
            auto lab = fxSlots.find (la.labId), tgt = fxSlots.find (la.a.effectId);
            if (lab == fxSlots.end() || tgt == fxSlots.end() || tgt->second.trackId != trackId
                || lab->second.trackId != trackId || tgt->second.fx == nullptr)
                continue;
            auto& bus = labBus (la.labId);
            if (bus.linked.load())
                tgt->second.fx->setModulation (juce::String::fromUTF8 (la.a.paramId.c_str()), &bus, la.a.macro - 1, la.a.amount);
        }
    }
    void relinkAllLabs()
    {
        relinkLabs (0);
        relinkLabs (mixBusId);
        for (auto& [id, s] : slots) relinkLabs (id);
    }

    FxSlot& fxSlot (int id)
    {
        auto it = fxSlots.find (id);
        if (it == fxSlots.end())
            throw std::out_of_range ("afo_audio: efecto inexistente " + std::to_string (id));
        return it->second;
    }

    int sidechainTrackOf (te::Plugin& p) const
    {
        const auto src = p.getSidechainSourceID();
        if (src.isValid())
            for (auto& [id, s] : slots)
                if (s->track != nullptr && s->track->itemID == src)
                    return id;
        return 0;
    }

    EffectInfo describe (const FxSlot& f) const
    {
        EffectInfo e;
        e.id = f.id; e.trackId = f.trackId; e.enabled = f.plugin->isEnabled();
        e.latencySeconds = f.plugin->getLatencySeconds();
        if (f.fx == nullptr)                    // plugin VST3 externo
        {
            e.key = "vst3"; e.name = toStd (f.plugin->getName()); e.pluginId = f.extId;
            e.canSidechain = f.plugin->canSidechain();
            e.sidechainTrack = sidechainTrackOf (*f.plugin);
            return e;
        }
        e.key = f.fx->desc.key;
        e.canSidechain = f.fx->keyed();
        e.wantsFile = f.fx->fileSeconds() > 0.0;
        e.file = f.fx->filePath;
        e.learned = f.fx->learned();
        e.sidechainTrack = sidechainTrackOf (*f.plugin);
        for (auto& p : f.fx->desc.params)
        {
            e.values.push_back (f.fx->value (p.id));
            if (auto* ap = f.fx->parameter (p.id); ap != nullptr && ap->hasAutomationPoints())
                e.automated.push_back (p.id);
        }
        e.latencySeconds = f.plugin->getLatencySeconds();
        return e;
    }

    te::WaveInputDevice* findInput (const std::string& name) const
    {
        auto& dm = engine->getDeviceManager();
        for (int i = 0; i < dm.getNumWaveInDevices(); ++i)
            if (auto* w = dm.getWaveInDevice (i); w != nullptr && (name.empty() || toStd (w->getName()) == name))
                return w;
        return nullptr;
    }

    std::shared_ptr<te::MidiInputDevice> allMidiIns() const
    {
        auto& dm = engine->getDeviceManager();
        if (auto d = dm.findMidiInputDeviceForID ("all_midi_in"))
            return d;
        dm.rescanMidiDeviceList();                 // la lista se rehace en un temporizador: la próxima vez estará
        return {};
    }

    te::InputDeviceInstance* instanceFor (te::InputDevice* dev) const
    {
        for (auto* inst : edit->getAllInputDevices())
            if (&inst->getInputDevice() == dev)
                return inst;
        return nullptr;
    }

    TrackSlot& slot (int id) const
    {
        auto it = slots.find (id);
        if (it == slots.end())
            throw std::out_of_range ("afo_audio: pista inexistente " + std::to_string (id));
        return *it->second;
    }
};

//==============================================================================
Engine::Engine (const std::string& appName, const std::string& dataDir) : impl (std::make_unique<Impl> (appName, dataDir))
{
    synth::warmUp();                    // tablas de onda listas antes de que el audio las pida
}

bool Engine::previewPlay (const std::string& path, double startSeconds)
{
    requireMessageThread();
    auto& pv = impl->preview;
    auto file = toFile (path);
    if (pv.path != path || pv.source == nullptr)
    {
        std::unique_ptr<juce::AudioFormatReader> reader (pv.formats.createReaderFor (file));
        if (reader == nullptr)
            return false;
        const double sr = reader->sampleRate;
        pv.transport.stop();
        pv.transport.setSource (nullptr);
        pv.source = std::make_unique<juce::AudioFormatReaderSource> (reader.release(), true);
        pv.transport.setSource (pv.source.get(), 0, nullptr, sr, 2);
        pv.path = path;
    }
    pv.attach (impl->engine->getDeviceManager().deviceManager);
    pv.transport.setPosition (juce::jlimit (0.0, juce::jmax (0.0, pv.transport.getLengthInSeconds() - 0.05), startSeconds));
    pv.transport.start();
    return true;
}

bool Engine::auditionSynth (const SynthSettings& s, int midiNote, double seconds, int trackId)
{
    requireMessageThread();
    auto& pv = impl->preview;
    double sr = 48000.0;
    if (auto* dev = impl->engine->getDeviceManager().deviceManager.getCurrentAudioDevice())
        sr = dev->getCurrentSampleRate();
    const auto p = toParams (s);
    const synth::Sample* sample = nullptr;
    const int lane = midiNote - synth::firstDrumNote;
    if (p.mode == 1 && trackId >= 0 && lane >= 0 && lane < synth::drumLanes)
        sample = impl->slot (trackId).drumKit[(size_t) lane].get();
    else if (p.mode == 0 && (p.wave == synth::sampler || p.wave == synth::granular) && trackId >= 0)
        sample = impl->slot (trackId).drumKit[0].get();
    const int len = synth::hitLengthSamples (p, midiNote, seconds, sr, sample);
    if (len <= 0)
        return false;
    juce::AudioBuffer<float> buf (2, len);
    synth::renderHit (p, midiNote, seconds, sr, buf.getWritePointer (0), len, sample);
    buf.copyFrom (1, 0, buf, 0, 0, len);
    if (p.mode == 1 && lane >= 0 && lane < synth::drumLanes)        // Drum Rack: el pad suena en su paneo
    {
        const double pan = juce::jlimit (0.0f, 100.0f, p.dPan[(size_t) lane]) / 100.0;
        buf.applyGain (0, 0, len, (float) juce::jmin (1.0, 2.0 * (1.0 - pan)));
        buf.applyGain (1, 0, len, (float) juce::jmin (1.0, 2.0 * pan));
    }
    pv.transport.stop();
    pv.transport.setSource (nullptr);
    pv.source = std::make_unique<juce::MemoryAudioSource> (buf, true, false);
    pv.transport.setSource (pv.source.get(), 0, nullptr, sr, 2);
    pv.path.clear();
    pv.attach (impl->engine->getDeviceManager().deviceManager);
    pv.transport.setPosition (0.0);
    pv.transport.start();
    return true;
}

void Engine::previewStop()            { impl->preview.transport.stop(); }
bool Engine::previewPlaying() const   { return impl->preview.transport.isPlaying(); }
double Engine::previewPosition() const{ return impl->preview.transport.getCurrentPosition(); }
double Engine::previewLength() const  { return impl->preview.transport.getLengthInSeconds(); }
std::string Engine::previewPath() const { return impl->preview.path; }
Engine::~Engine() = default;

DeviceInfo Engine::deviceInfo() const
{
    DeviceInfo d;
    auto& dm = impl->engine->getDeviceManager().deviceManager;
    for (auto* type : dm.getAvailableDeviceTypes())
        d.availableTypes.push_back (toStd (type->getTypeName()));

    if (auto* dev = dm.getCurrentAudioDevice())
    {
        juce::AudioDeviceManager::AudioDeviceSetup setup;
        dm.getAudioDeviceSetup (setup);
        d.typeName = toStd (dev->getTypeName());
        d.outputName = toStd (setup.outputDeviceName);
        d.inputName = toStd (setup.inputDeviceName);
        d.sampleRate = dev->getCurrentSampleRate();
        d.bufferSize = dev->getCurrentBufferSizeSamples();
        d.numOutputChannels = dev->getActiveOutputChannels().countNumberOfSetBits();
        d.numInputChannels = dev->getActiveInputChannels().countNumberOfSetBits();
        d.open = dev->isOpen();
    }
    return d;
}

TrackInfo Engine::addAudioTrack (const std::string& filePath, const std::string& name)
{
    requireMessageThread();
    auto file = toFile (filePath);
    te::AudioFile audioFile (*impl->engine, file);
    if (! file.existsAsFile() || ! audioFile.isValid())
        throw std::runtime_error ("afo_audio: no se puede leer el audio: " + filePath);

    auto& edit = *impl->edit;
    edit.ensureNumberOfAudioTracks ((int) te::getAudioTracks (edit).size() + 1);
    auto* track = te::getAudioTracks (edit).getLast();
    const auto trackName = name.empty() ? file.getFileNameWithoutExtension() : juce::String::fromUTF8 (name.c_str());
    track->setName (trackName);

    const auto len = te::TimeDuration::fromSeconds (audioFile.getLength());
    auto clip = track->insertWaveClip (trackName, file, { { te::TimePosition(), len }, te::TimeDuration() }, false);
    if (clip == nullptr)
        throw std::runtime_error ("afo_audio: Tracktion no pudo crear el clip");

    auto slot = std::make_unique<TrackSlot>();
    slot->id = impl->nextId++;
    slot->track = track;
    slot->info.id = slot->id;
    slot->info.name = toStd (trackName);
    slot->info.sourcePath = filePath;
    slot->info.lengthSeconds = audioFile.getLength();
    slot->info.sampleRate = audioFile.getSampleRate();
    slot->info.numChannels = audioFile.getNumChannels();
    if (auto* lm = track->getLevelMeterPlugin())
        lm->measurer.addClient (slot->meter);
    impl->addLoudness (*slot);

    auto info = slot->info;
    impl->slots[slot->id] = std::move (slot);
    edit.getTransport().ensureContextAllocated();
    impl->attachMasterMeter();
    return info;
}

TrackInfo Engine::addSynthTrack (const std::string& name, int mode)
{
    requireMessageThread();
    auto& edit = *impl->edit;
    edit.ensureNumberOfAudioTracks ((int) te::getAudioTracks (edit).size() + 1);
    auto* track = te::getAudioTracks (edit).getLast();
    track->setName (juce::String::fromUTF8 (name.c_str()));

    auto plugin = edit.getPluginCache().createNewPlugin (AfoSynthPlugin::xmlTypeName, {});
    auto* synthPlugin = dynamic_cast<AfoSynthPlugin*> (plugin.get());
    if (synthPlugin == nullptr)
        throw std::runtime_error ("afo_audio: no se pudo crear el sintetizador");
    track->pluginList.insertPlugin (plugin, 0, nullptr);
    synth::Params p;
    p.mode = mode;
    synthPlugin->params.store (p);
    synthPlugin->bpm = (float) tempo();

    auto slot = std::make_unique<TrackSlot>();
    slot->id = impl->nextId++;
    slot->track = track;
    slot->synth = synthPlugin;
    slot->info.id = slot->id;
    slot->info.name = name;
    slot->info.numChannels = 2;
    if (auto* lm = track->getLevelMeterPlugin())
        lm->measurer.addClient (slot->meter);
    impl->addLoudness (*slot);
    auto info = slot->info;
    impl->slots[slot->id] = std::move (slot);
    edit.getTransport().ensureContextAllocated();
    impl->attachMasterMeter();
    return info;
}

// Lee un archivo de audio a mono (media de los canales), como mucho `maxSeconds`; guardado en caché por ruta y fecha
static std::shared_ptr<const synth::Sample> loadSample (PreviewPlayer& pv, const std::string& path, double maxSeconds, const char* what)
{
    const juce::File f (juce::String::fromUTF8 (path.c_str()));
    const auto key = path + "|" + std::to_string (f.getLastModificationTime().toMilliseconds()) + "|" + std::to_string (maxSeconds);
    auto& cached = pv.drumSamples[key];
    if (cached == nullptr)
    {
        std::unique_ptr<juce::AudioFormatReader> reader (pv.formats.createReaderFor (f));
        if (reader == nullptr || reader->lengthInSamples <= 1)
        {
            pv.drumSamples.erase (key);
            throw std::runtime_error (std::string ("afo_audio: no se pudo leer ") + what + " " + path);
        }
        const int n = (int) juce::jmin<juce::int64> (reader->lengthInSamples, (juce::int64) (maxSeconds * reader->sampleRate));
        juce::AudioBuffer<float> buf ((int) juce::jmax (1u, reader->numChannels), n);
        reader->read (&buf, 0, n, 0, true, true);
        auto s = std::make_shared<synth::Sample>();
        s->sampleRate = reader->sampleRate;
        s->data.assign ((size_t) n, 0.0f);
        for (int c = 0; c < buf.getNumChannels(); ++c)
            juce::FloatVectorOperations::addWithMultiply (s->data.data(), buf.getReadPointer (c),
                                                          1.0f / (float) buf.getNumChannels(), n);
        cached = std::move (s);
    }
    return cached;
}

int Engine::setDrumSamples (int id, const std::vector<std::string>& paths)
{
    requireMessageThread();
    impl->unfrozen (id);
    auto& slot = impl->slot (id);
    if (slot.synth == nullptr)
        throw std::invalid_argument ("afo_audio: la pista no es de síntesis");
    AfoSynthPlugin::Kit kit;
    int loaded = 0;
    for (size_t lane = 0; lane < paths.size() && lane < kit.size(); ++lane)
    {
        if (paths[lane].empty())
            continue;
        kit[lane] = loadSample (impl->preview, paths[lane], synth::maxSampleSeconds, "el golpe");
        ++loaded;
    }
    slot.synth->setKit (kit);
    slot.drumKit = kit;
    return loaded;
}

bool Engine::setInstrumentSample (int id, const std::string& path)
{
    requireMessageThread();
    impl->unfrozen (id);
    auto& slot = impl->slot (id);
    if (slot.synth == nullptr)
        throw std::invalid_argument ("afo_audio: la pista no es de síntesis");
    AfoSynthPlugin::Kit kit;
    if (! path.empty())
        kit[0] = loadSample (impl->preview, path, synth::maxInstSampleSeconds, "el sonido");
    slot.synth->setKit (kit);
    slot.drumKit = kit;
    return kit[0] != nullptr;
}

void Engine::setSynthSettings (int id, const SynthSettings& s)
{
    requireMessageThread();
    impl->unfrozen (id);
    auto& slot = impl->slot (id);
    if (slot.synth == nullptr)
        throw std::invalid_argument ("afo_audio: la pista no es de síntesis");
    slot.synth->params.store (toParams (s));
}

double Engine::setSynthNotes (int id, const std::vector<std::pair<double, int>>& notes, double lengthBeats)
{
    requireMessageThread();
    impl->unfrozen (id);
    auto& slot = impl->slot (id);
    if (slot.synth == nullptr)
        throw std::invalid_argument ("afo_audio: la pista no es de síntesis");
    slot.synth->heldNotes = false;
    auto& edit = *impl->edit;
    for (auto* c : juce::Array<te::Clip*> (slot.track->getClips()))          // el patrón se rehace entero: es pequeño
        c->removeFromParent();
    slot.info.lengthSeconds = 0.0;
    if (notes.empty())
        return 0.0;
    // Las notas van en tiempos de compás; la duración del clip se fija con el tempo actual
    // (al cambiar el tempo, la interfaz vuelve a mandar el patrón)
    const auto end = edit.tempoSequence.toTime (te::BeatPosition::fromBeats (juce::jmax (1.0, lengthBeats)));
    auto clip = slot.track->insertMIDIClip (slot.track->getName(), { te::TimePosition(), end }, nullptr);
    if (clip == nullptr)
        throw std::runtime_error ("afo_audio: Tracktion no pudo crear el clip MIDI");
    auto& seq = clip->getSequence();
    for (auto& [beat, note] : notes)
        seq.addNote (juce::jlimit (0, 127, note), te::BeatPosition::fromBeats (beat), te::BeatDuration::fromBeats (0.25), 100, 0, nullptr);
    slot.info.lengthSeconds = end.inSeconds();
    edit.getTransport().ensureContextAllocated();
    return slot.info.lengthSeconds;
}

double Engine::setSynthMidi (int id, const std::vector<std::tuple<double, double, int, int>>& notes, double lengthBeats)
{
    requireMessageThread();
    impl->unfrozen (id);
    auto& slot = impl->slot (id);
    if (slot.synth == nullptr)
        throw std::invalid_argument ("afo_audio: la pista no es de síntesis");
    slot.synth->heldNotes = true;
    auto& edit = *impl->edit;
    for (auto* c : juce::Array<te::Clip*> (slot.track->getClips()))
        c->removeFromParent();
    slot.info.lengthSeconds = 0.0;
    if (notes.empty())
        return 0.0;
    double last = 1.0;
    for (auto& [beat, dur, note, vel] : notes)
        last = juce::jmax (last, beat + dur);
    const auto end = edit.tempoSequence.toTime (te::BeatPosition::fromBeats (juce::jmax (last, lengthBeats)));
    auto clip = slot.track->insertMIDIClip (slot.track->getName(), { te::TimePosition(), end }, nullptr);
    if (clip == nullptr)
        throw std::runtime_error ("afo_audio: Tracktion no pudo crear el clip MIDI");
    auto& seq = clip->getSequence();
    for (auto& [beat, dur, note, vel] : notes)
        seq.addNote (juce::jlimit (0, 127, note), te::BeatPosition::fromBeats (juce::jmax (0.0, beat)),
                     te::BeatDuration::fromBeats (juce::jlimit (1.0 / 64.0, 64.0, dur)), juce::jlimit (1, 127, vel), 0, nullptr);
    slot.info.lengthSeconds = end.inSeconds();
    edit.getTransport().ensureContextAllocated();
    return slot.info.lengthSeconds;
}

double Engine::setStepPattern (int id, const synth::StepPattern& pattern)
{
    std::vector<std::tuple<double, double, int, int>> notes;
    for (const auto& n : synth::expandSteps (pattern))
        notes.emplace_back (n.beat, n.length, n.note, n.vel);
    return setSynthMidi (id, notes, std::max (1, pattern.totalSteps) / 4.0);
}

TrackInfo Engine::addAuxTrack (const std::string& name)
{
    requireMessageThread();
    std::array<bool, 16> used {};
    for (auto& [id, s] : impl->slots)
        if (s->auxBus >= 0 && s->auxBus < 16) used[(size_t) s->auxBus] = true;
    int bus = 0;
    while (bus < 16 && used[(size_t) bus]) ++bus;
    if (bus >= 16)
        throw std::runtime_error ("afo_audio: ya hay 16 buses Aux");
    auto info = addRecordTrack (name);
    auto& s = impl->slot (info.id);
    auto& edit = *impl->edit;
    auto plugin = edit.getPluginCache().createNewPlugin (te::AuxReturnPlugin::xmlTypeName, {});
    auto* ret = dynamic_cast<te::AuxReturnPlugin*> (plugin.get());
    if (ret == nullptr)
        throw std::runtime_error ("afo_audio: no se pudo crear el retorno Aux");
    ret->busNumber = bus;
    s.track->pluginList.insertPlugin (plugin, 0, nullptr);
    s.track->setSoloIsolate (true);            // el bus sigue sonando cuando se pone otra pista en solo
    edit.setAuxBusName (bus, juce::String::fromUTF8 (name.c_str()));
    s.auxBus = bus;
    s.info.auxBus = bus;
    edit.getTransport().ensureContextAllocated();
    return s.info;
}

bool Engine::setSend (int trackId, int auxTrackId, float db, bool pre)
{
    requireMessageThread();
    auto& aux = impl->slot (auxTrackId);
    if (aux.auxBus < 0)
        throw std::invalid_argument ("afo_audio: la pista destino no es un bus Aux");
    auto& s = impl->slot (trackId);
    if (s.auxBus >= 0)
        throw std::invalid_argument ("afo_audio: un bus Aux no envía a otro bus");
    auto& list = s.track->pluginList;
    auto* send = impl->findSend (trackId, aux.auxBus);
    if (db <= -100.0f)
    {
        if (send != nullptr)
            send->deleteFromParent();
        return true;
    }
    auto* vol = s.track->getVolumePlugin();
    const bool isPre = send != nullptr && list.indexOf (send) < list.indexOf (vol);
    if (send == nullptr || isPre != pre)
    {
        if (send != nullptr)
            send->deleteFromParent();
        auto v = te::AuxSendPlugin::create();
        v.setProperty (te::IDs::busNum, aux.auxBus, nullptr);
        auto plugin = impl->edit->getPluginCache().createNewPlugin (v);
        send = dynamic_cast<te::AuxSendPlugin*> (plugin.get());
        if (send == nullptr)
            throw std::runtime_error ("afo_audio: no se pudo crear el envío");
        const int volAt = list.indexOf (vol);
        list.insertPlugin (plugin, pre ? volAt : volAt + 1, nullptr);
    }
    send->setGainDb (juce::jlimit (-100.0f, 6.0f, db));
    impl->edit->getTransport().ensureContextAllocated();
    return true;
}

std::vector<SendInfo> Engine::sends (int trackId) const
{
    requireMessageThread();
    std::vector<SendInfo> r;
    auto& s = impl->slot (trackId);
    auto& list = s.track->pluginList;
    const int volAt = list.indexOf (s.track->getVolumePlugin());
    for (int i = 0; i < list.size(); ++i)
        if (auto* a = dynamic_cast<te::AuxSendPlugin*> (list[i]))
            for (auto& [id, t] : impl->slots)
                if (t->auxBus == a->getBusNumber())
                    r.push_back ({ id, a->getGainDb(), i < volAt });
    return r;
}

bool Engine::removeTrack (int id)
{
    requireMessageThread();
    auto it = impl->slots.find (id);
    if (it == impl->slots.end())
        return false;
    auto& s = *it->second;
    if (s.auxBus >= 0)                          // quitar un bus quita los envíos que le llegaban
        for (auto& [oid, o] : impl->slots)
            if (oid != id)
                if (auto* a = impl->findSend (oid, s.auxBus))
                    a->deleteFromParent();
    if (auto* lm = s.track->getLevelMeterPlugin())
        lm->measurer.removeClient (s.meter);
    if (impl->armedTrack == id)
        disarm();
    for (auto f = impl->fxSlots.begin(); f != impl->fxSlots.end();)
    {
        if (f->second.trackId == id)
        {
            const int fid = f->first;
            if (auto* part = dynamic_cast<fx::FxLabPart*> (f->second.fx)) part->bus.store (nullptr);
            impl->labAssigns.erase (std::remove_if (impl->labAssigns.begin(), impl->labAssigns.end(),
                                                    [&] (auto& a) { return a.labId == fid || a.a.effectId == fid; }),
                                    impl->labAssigns.end());
            f = impl->fxSlots.erase (f);
        }
        else
            f = std::next (f);
    }
    impl->edit->deleteTrack (s.track.get());
    impl->slots.erase (it);
    return true;
}

std::vector<TrackInfo> Engine::tracks() const
{
    std::vector<TrackInfo> r;
    for (auto& [id, s] : impl->slots)
    {
        r.push_back (s->info);
        r.back().frozen = s->track != nullptr && s->track->isFrozen (te::Track::individualFreeze);
    }
    return r;
}

// ---------------- plugins VST3 externos ----------------
namespace
{
    PluginDesc toDesc (const juce::PluginDescription& d)
    {
        PluginDesc p;
        p.id = toStd (d.createIdentifierString());
        p.name = toStd (d.name);
        p.vendor = toStd (d.manufacturerName);
        p.category = toStd (d.category);
        p.path = toStd (d.fileOrIdentifier);
        p.format = toStd (d.pluginFormatName);
        p.instrument = d.isInstrument;
        return p;
    }

    // Ventana del editor de un plugin (la de JUCE: Qt y JUCE comparten el hilo de mensajes)
    struct PluginWindow : public juce::DocumentWindow
    {
        PluginWindow (juce::AudioProcessorEditor* ed, const juce::String& title)
            : juce::DocumentWindow (title, juce::Colours::black, juce::DocumentWindow::closeButton)
        {
            setUsingNativeTitleBar (true);
            setContentOwned (ed, true);
            setResizable (ed->isResizable(), false);
            centreWithSize (getWidth(), getHeight());
            setAlwaysOnTop (true);
            setVisible (true);
        }
        void closeButtonPressed() override { setVisible (false); }
    };
}

void Engine::Impl::loadKnownPlugins()
{
    if (knownLoaded) return;
    knownLoaded = true;
    if (auto xml = juce::XmlDocument::parse (pluginsFile()))
        known.recreateFromXml (*xml);
    for (auto& d : known.getTypes())
        engine->getPluginManager().knownPluginList.addType (d);
}

juce::PluginDescription Engine::Impl::findPlugin (const std::string& id)
{
    loadKnownPlugins();
    for (auto& d : known.getTypes())
        if (toStd (d.createIdentifierString()) == id)
            return d;
    throw std::invalid_argument ("afo_audio: plugin desconocido (búscalo de nuevo): " + id);
}

te::ExternalPlugin* Engine::Impl::createExternal (const std::string& id, const std::string& state)
{
    auto desc = findPlugin (id);
    auto plugin = edit->getPluginCache().createNewPlugin (te::ExternalPlugin::xmlTypeName, desc);
    auto* ext = dynamic_cast<te::ExternalPlugin*> (plugin.get());
    if (ext == nullptr || ext->getAudioPluginInstance() == nullptr)
        throw std::runtime_error ("afo_audio: no se pudo cargar el plugin " + toStd (desc.name)
                                  + (ext != nullptr ? " (" + toStd (ext->getLoadError()) + ")" : ""));
    if (! state.empty())
    {
        juce::MemoryBlock mb;
        if (mb.fromBase64Encoding (juce::String (state)))
            ext->getAudioPluginInstance()->setStateInformation (mb.getData(), (int) mb.getSize());
    }
    keep.push_back (plugin);            // la caché del Edit lo suelta si nadie lo referencia antes de insertarlo
    return ext;
}

std::string Engine::Impl::stateOf (te::Plugin& p)
{
    auto* ext = dynamic_cast<te::ExternalPlugin*> (&p);
    if (ext == nullptr || ext->getAudioPluginInstance() == nullptr)
        return {};
    juce::MemoryBlock mb;
    ext->getAudioPluginInstance()->getStateInformation (mb);
    return toStd (mb.toBase64Encoding());
}

bool Engine::Impl::showEditor (te::Plugin& p)
{
    auto* ext = dynamic_cast<te::ExternalPlugin*> (&p);
    if (ext == nullptr || ext->getAudioPluginInstance() == nullptr)
        return false;
    auto& w = windows[&p];
    if (w == nullptr)
    {
        auto* inst = ext->getAudioPluginInstance();
        juce::AudioProcessorEditor* ed = inst->hasEditor() ? inst->createEditorIfNeeded() : nullptr;
        if (ed == nullptr)
            ed = new juce::GenericAudioProcessorEditor (*inst);
        w = std::make_unique<PluginWindow> (ed, ext->getName());
    }
    w->setVisible (true);
    w->toFront (true);
    return true;
}

void Engine::Impl::closeEditor (te::Plugin* p)
{
    windows.erase (p);
}

PluginScan scanPluginFolders (const std::string& listFile, const std::vector<std::string>& extraFolders,
                              const std::function<void (const std::string&)>& progress)
{
    juce::ScopedJuceInitialiser_GUI juceInit;
    auto file = toFile (listFile);
    file.getParentDirectory().createDirectory();
    juce::KnownPluginList known;
    if (auto xml = juce::XmlDocument::parse (file))
        known.recreateFromXml (*xml);
    PluginScan r;
    juce::VST3PluginFormat vst3;
    auto path = vst3.getDefaultLocationsToSearch();
    for (auto& f : extraFolders)
        if (toFile (f).isDirectory())
            path.add (toFile (f));
    for (int i = 0; i < path.getNumPaths(); ++i)
        r.folders.push_back (toStd (path.getRawString (i)));
    // «Pedal»: el archivo que se está abriendo. Si el proceso muere con él, el siguiente escáner lo
    // pone en la lista negra y sigue desde ahí (la lista se guarda tras cada archivo).
    auto pedal = file.getSiblingFile ("plugins_scan_pendiente.txt");
    juce::PluginDirectoryScanner scanner (known, vst3, path, true, pedal, false);
    juce::String name;
    for (;;)
    {
        auto next = scanner.getNextPluginFileThatWillBeScanned();
        if (progress && next.isNotEmpty())
            progress (toStd (next));
        bool more = scanner.scanNextFile (true, name);
        if (auto xml = known.createXml())
            xml->writeTo (file);
        if (! more)
            break;
    }
    for (auto& f : scanner.getFailedFiles())
        r.failed.push_back (toStd (f));
    for (auto& f : known.getBlacklistedFiles())
        r.failed.push_back (toStd (f));
    for (auto& d : known.getTypes())
        if (d.pluginFormatName == "VST3")
            r.plugins.push_back (toDesc (d));
    return r;
}

PluginScan Engine::scanPlugins (const std::vector<std::string>& extraFolders)
{
    requireMessageThread();
    auto r = scanPluginFolders (toStd (impl->pluginsFile().getFullPathName()), extraFolders, nullptr);
    reloadPlugins();
    r.plugins = knownPlugins();
    return r;
}

void Engine::reloadPlugins()
{
    requireMessageThread();
    impl->known.clear();
    impl->knownLoaded = false;
    impl->loadKnownPlugins();
}

std::vector<PluginDesc> Engine::knownPlugins()
{
    requireMessageThread();
    impl->loadKnownPlugins();
    std::vector<PluginDesc> r;
    for (auto& d : impl->known.getTypes())
        if (d.pluginFormatName == "VST3")
            r.push_back (toDesc (d));
    std::sort (r.begin(), r.end(), [] (const PluginDesc& a, const PluginDesc& b) { return a.name < b.name; });
    return r;
}

EffectInfo Engine::addPluginEffect (int trackId, const std::string& pluginId, int index, const std::string& state)
{
    requireMessageThread();
    impl->unfrozen (trackId);
    auto& list = impl->pluginList (trackId);
    auto* ext = impl->createExternal (pluginId, state);
    te::Plugin::Ptr plugin (ext);
    auto c = impl->chain (trackId);
    int at = list.indexOf (impl->anchor (trackId));
    if (index >= 0 && index < (int) c.size())
        at = list.indexOf (c[(size_t) index]->plugin.get());
    list.insertPlugin (plugin, juce::jmax (0, at), nullptr);
    impl->keep.clear();
    if (list.indexOf (plugin.get()) < 0)
        throw std::runtime_error ("afo_audio: Tracktion no aceptó el plugin " + toStd (ext->getName()));
    Impl::FxSlot s { impl->nextFxId++, trackId, plugin, nullptr, pluginId };
    impl->fxSlots[s.id] = s;
    impl->relinkLabs (trackId);
    impl->edit->getTransport().ensureContextAllocated();
    return impl->describe (impl->fxSlots[s.id]);
}

std::string Engine::effectState (int effectId)
{
    requireMessageThread();
    return impl->stateOf (*impl->fxSlot (effectId).plugin);
}

bool Engine::showEffectEditor (int effectId)
{
    requireMessageThread();
    return impl->showEditor (*impl->fxSlot (effectId).plugin);
}

bool Engine::setTrackInstrument (int trackId, const std::string& pluginId, const std::string& state)
{
    requireMessageThread();
    impl->unfrozen (trackId);
    auto& s = impl->slot (trackId);
    if (s.synth == nullptr)
        throw std::invalid_argument ("afo_audio: la pista no es de instrumento");
    if (s.instrument != nullptr)
    {
        impl->closeEditor (s.instrument.get());
        s.instrument->deleteFromParent();
        s.instrument = nullptr;
        s.instrumentId.clear();
    }
    if (pluginId.empty())                       // vuelve el sintetizador del motor
    {
        s.synth->setEnabled (true);
        return true;
    }
    auto* ext = impl->createExternal (pluginId, state);
    te::Plugin::Ptr plugin (ext);
    s.track->pluginList.insertPlugin (plugin, 0, nullptr);   // el clip MIDI de la pista llega aquí
    impl->keep.clear();
    s.synth->setEnabled (false);
    s.instrument = plugin;
    s.instrumentId = pluginId;
    impl->edit->getTransport().ensureContextAllocated();
    return true;
}

std::string Engine::trackInstrument (int trackId)
{
    return impl->slot (trackId).instrumentId;
}

std::string Engine::trackInstrumentState (int trackId)
{
    requireMessageThread();
    auto& s = impl->slot (trackId);
    return s.instrument != nullptr ? impl->stateOf (*s.instrument) : std::string();
}

bool Engine::showInstrumentEditor (int trackId)
{
    requireMessageThread();
    auto& s = impl->slot (trackId);
    return s.instrument != nullptr && impl->showEditor (*s.instrument);
}

// ---------------- clips de audio ----------------
namespace
{
    te::WaveAudioClip* waveClip (te::Edit& edit, long long id)
    {
        auto* c = te::findClipForID (edit, te::EditItemID::fromRawID ((juce::uint64) id));
        auto* w = dynamic_cast<te::WaveAudioClip*> (c);
        if (w == nullptr)
            throw std::out_of_range ("afo_audio: clip inexistente " + std::to_string (id));
        if (auto* at = dynamic_cast<te::AudioTrack*> (w->getTrack()); at != nullptr && at->isFrozen (te::Track::individualFreeze))
            throw std::runtime_error ("La pista «" + toStd (at->getName()) + "» está congelada: descongélala para editarla");
        return w;
    }

    ClipInfo clipInfoOf (te::WaveAudioClip& c, int trackId)
    {
        ClipInfo r;
        r.id = (long long) c.itemID.getRawID();
        r.trackId = trackId;
        auto pos = c.getPosition();
        r.start = pos.getStart().inSeconds();
        r.length = pos.getLength().inSeconds();
        r.offset = pos.getOffset().inSeconds();
        r.gainDb = c.getGainDB();
        r.fadeIn = c.getFadeIn().inSeconds();
        r.fadeOut = c.getFadeOut().inSeconds();
        r.speed = c.getSpeedRatio();
        r.semitones = c.getPitchChange();
        r.sourceLength = c.getSourceLength().inSeconds() / std::max (0.01, r.speed);
        return r;
    }

    // Velocidad y tono de un clip (F11). SoundTouch en tiempo real: sin archivo intermedio que esperar
    void applyStretch (te::WaveAudioClip& c, double speed, float semitones)
    {
        const bool on = std::abs (speed - 1.0) > 1e-6 || std::abs (semitones) > 1e-4f;
        c.setUsesProxy (false);
        c.setResamplingQuality (te::ResamplingQuality::sincMedium);
        c.setTimeStretchMode (on ? te::TimeStretcher::soundtouchBetter : te::TimeStretcher::disabled);
        c.setSpeedRatio (speed);
        c.setPitchChange (semitones);
    }

    // Id de la pista de AllForOne que contiene el clip
    int trackIdOf (const std::map<int, std::unique_ptr<TrackSlot>>& slots, te::Clip& c)
    {
        for (auto& [id, s] : slots)
            if (s->track.get() == c.getTrack())
                return id;
        return 0;
    }

    // Tras editar: la pista empieza en su primer clip y dura hasta el final del último
    void refreshLength (TrackSlot& s)
    {
        double start = 1e18, end = 0.0;
        for (auto* c : s.track->getClips())
        {
            start = std::min (start, c->getPosition().getStart().inSeconds());
            end = std::max (end, c->getPosition().getEnd().inSeconds());
        }
        if (end > 0.0)
        {
            s.info.startSeconds = start;
            s.info.lengthSeconds = end - start;
        }
    }
}

std::vector<ClipInfo> Engine::clips (int trackId)
{
    requireMessageThread();
    auto& s = impl->slot (trackId);
    std::vector<ClipInfo> r;
    for (auto* c : s.track->getClips())
        if (auto* w = dynamic_cast<te::WaveAudioClip*> (c))
            r.push_back (clipInfoOf (*w, trackId));
    std::sort (r.begin(), r.end(), [] (const ClipInfo& a, const ClipInfo& b) { return a.start < b.start; });
    return r;
}

ClipInfo Engine::setClipRange (long long clipId, double start, double length, double offset)
{
    requireMessageThread();
    auto* c = waveClip (*impl->edit, clipId);
    const double src = c->getSourceLength().inSeconds() / std::max (0.01, c->getSpeedRatio());
    offset = juce::jlimit (0.0, std::max (0.0, src - 0.01), offset);
    length = juce::jlimit (0.01, std::max (0.01, src - offset), length);
    start = std::max (0.0, start);
    c->setPosition ({ { te::TimePosition::fromSeconds (start), te::TimeDuration::fromSeconds (length) },
                      te::TimeDuration::fromSeconds (offset) });
    // un fundido no puede ser más largo que el clip
    const double fin = std::min (c->getFadeIn().inSeconds(), length);
    c->setFadeIn (te::TimeDuration::fromSeconds (fin));
    c->setFadeOut (te::TimeDuration::fromSeconds (std::min (c->getFadeOut().inSeconds(), length - fin)));
    const int tid = trackIdOf (impl->slots, *c);
    if (tid) refreshLength (impl->slot (tid));
    return clipInfoOf (*c, tid);
}

std::vector<ClipInfo> Engine::splitClip (long long clipId, double atSeconds)
{
    requireMessageThread();
    auto* c = waveClip (*impl->edit, clipId);
    const int tid = trackIdOf (impl->slots, *c);
    auto pos = c->getPosition();
    if (atSeconds <= pos.getStart().inSeconds() + 0.01 || atSeconds >= pos.getEnd().inSeconds() - 0.01)
        throw std::runtime_error ("afo_audio: el punto de corte está fuera del clip");
    auto* ct = dynamic_cast<te::ClipTrack*> (c->getTrack());
    if (ct == nullptr || ct->splitClip (*c, te::TimePosition::fromSeconds (atSeconds)) == nullptr)
        throw std::runtime_error ("afo_audio: Tracktion no pudo dividir el clip");
    return clips (tid);
}

ClipInfo Engine::duplicateClip (long long clipId)
{
    requireMessageThread();
    auto* c = waveClip (*impl->edit, clipId);
    const int tid = trackIdOf (impl->slots, *c);
    auto& s = impl->slot (tid);
    auto pos = c->getPosition();
    double end = 0.0;                          // la copia va detrás del último clip de la pista
    for (auto* o : s.track->getClips())
        end = std::max (end, o->getPosition().getEnd().inSeconds());
    const auto start = te::TimePosition::fromSeconds (end);
    auto copy = s.track->insertWaveClip (c->getName(), c->getOriginalFile(),
                                         { { start, pos.getLength() }, pos.getOffset() }, false);
    if (copy == nullptr)
        throw std::runtime_error ("afo_audio: Tracktion no pudo duplicar el clip");
    applyStretch (*copy, c->getSpeedRatio(), c->getPitchChange());
    copy->setPosition ({ { start, pos.getLength() }, pos.getOffset() });
    copy->setGainDB (c->getGainDB());
    copy->setFadeIn (c->getFadeIn());
    copy->setFadeOut (c->getFadeOut());
    refreshLength (s);
    return clipInfoOf (*copy, tid);
}

bool Engine::removeClip (long long clipId)
{
    requireMessageThread();
    te::WaveAudioClip* c = nullptr;
    try { c = waveClip (*impl->edit, clipId); } catch (const std::out_of_range&) { return false; }
    const int tid = trackIdOf (impl->slots, *c);
    c->removeFromParent();
    if (tid) refreshLength (impl->slot (tid));
    return true;
}

ClipInfo Engine::setClipGain (long long clipId, float db)
{
    requireMessageThread();
    auto* c = waveClip (*impl->edit, clipId);
    c->setGainDB (juce::jlimit (-60.0f, 24.0f, db));
    return clipInfoOf (*c, trackIdOf (impl->slots, *c));
}

ClipInfo Engine::setClipFades (long long clipId, double fadeIn, double fadeOut)
{
    requireMessageThread();
    auto* c = waveClip (*impl->edit, clipId);
    const double len = c->getPosition().getLength().inSeconds();
    fadeIn = juce::jlimit (0.0, len, fadeIn);
    fadeOut = juce::jlimit (0.0, len - fadeIn, fadeOut);
    c->setFadeIn (te::TimeDuration::fromSeconds (fadeIn));
    c->setFadeOut (te::TimeDuration::fromSeconds (fadeOut));
    return clipInfoOf (*c, trackIdOf (impl->slots, *c));
}

ClipInfo Engine::setClipStretch (long long clipId, double speed, float semitones)
{
    requireMessageThread();
    auto* c = waveClip (*impl->edit, clipId);
    speed = juce::jlimit (0.25, 4.0, speed);
    semitones = juce::jlimit (-24.0f, 24.0f, semitones);
    const double f = c->getSpeedRatio() / speed;          // > 1: más lento, el clip se alarga
    auto pos = c->getPosition();
    const double fin = c->getFadeIn().inSeconds() * f, fout = c->getFadeOut().inSeconds() * f;
    applyStretch (*c, speed, semitones);
    c->setPosition ({ { pos.getStart(), te::TimeDuration::fromSeconds (pos.getLength().inSeconds() * f) },
                      te::TimeDuration::fromSeconds (pos.getOffset().inSeconds() * f) });
    c->setFadeIn (te::TimeDuration::fromSeconds (fin));
    c->setFadeOut (te::TimeDuration::fromSeconds (fout));
    const int tid = trackIdOf (impl->slots, *c);
    if (tid) refreshLength (impl->slot (tid));
    impl->edit->getTransport().ensureContextAllocated();
    return clipInfoOf (*c, tid);
}

float Engine::clipPeakDb (long long clipId)
{
    requireMessageThread();
    auto* c = waveClip (*impl->edit, clipId);
    juce::AudioFormatManager fm;
    fm.registerBasicFormats();
    std::unique_ptr<juce::AudioFormatReader> reader (fm.createReaderFor (c->getOriginalFile()));
    if (reader == nullptr)
        throw std::runtime_error ("afo_audio: no se puede leer el audio del clip");
    auto pos = c->getPosition();
    const auto sr = reader->sampleRate;
    const auto from = (juce::int64) (pos.getOffset().inSeconds() * sr);
    const auto num = (juce::int64) (pos.getLength().inSeconds() * sr);
    float lowL = 0, highL = 0, lowR = 0, highR = 0;
    reader->readMaxLevels (from, num, lowL, highL, lowR, highR);
    const float peak = juce::jmax (std::abs (lowL), std::abs (highL), std::abs (lowR), std::abs (highR));
    return peak > 0.0f ? juce::Decibels::gainToDecibels (peak) : -100.0f;
}

std::vector<ClipInfo> Engine::setClips (int trackId, const std::vector<ClipInfo>& list)
{
    requireMessageThread();
    impl->unfrozen (trackId);
    auto& s = impl->slot (trackId);
    auto file = toFile (s.info.sourcePath);
    if (! file.existsAsFile())
        throw std::runtime_error ("afo_audio: la pista no tiene audio");
    for (auto* c : juce::Array<te::Clip*> (s.track->getClips()))      // copia: quitar uno cambia la lista
        c->removeFromParent();
    for (auto& ci : list)
    {
        auto w = s.track->insertWaveClip (file.getFileNameWithoutExtension(), file,
                                          { { te::TimePosition::fromSeconds (std::max (0.0, ci.start)),
                                              te::TimeDuration::fromSeconds (std::max (0.01, ci.length)) },
                                            te::TimeDuration::fromSeconds (std::max (0.0, ci.offset)) }, false);
        if (w == nullptr)
            throw std::runtime_error ("afo_audio: Tracktion no pudo crear el clip");
        applyStretch (*w, ci.speed, ci.semitones);
        w->setPosition ({ { te::TimePosition::fromSeconds (std::max (0.0, ci.start)), te::TimeDuration::fromSeconds (std::max (0.01, ci.length)) },
                          te::TimeDuration::fromSeconds (std::max (0.0, ci.offset)) });
        w->setGainDB (ci.gainDb);
        w->setFadeIn (te::TimeDuration::fromSeconds (ci.fadeIn));
        w->setFadeOut (te::TimeDuration::fromSeconds (ci.fadeOut));
    }
    refreshLength (s);
    impl->edit->getTransport().ensureContextAllocated();
    return clips (trackId);
}

// G5: consolidar. Tracktion renderiza solo esta pista sin plugins (ni los suyos, ni el fader, ni el
// master): quedan los clips con su ganancia, fundidos y estiramiento. Como en la exportación, se empieza
// un segundo antes y se recorta (el primer bloque del render sale corrido).
TrackInfo Engine::consolidateTrack (int trackId, const std::string& outPath)
{
    requireMessageThread();
    impl->unfrozen (trackId);
    auto& s = impl->slot (trackId);
    auto& edit = *impl->edit;
    double a = 1.0e12, b = 0.0;
    int n = 0;
    for (auto* c : s.track->getClips())
        if (dynamic_cast<te::WaveAudioClip*> (c) != nullptr)
        {
            auto p = c->getPosition();
            a = std::min (a, p.getStart().inSeconds());
            b = std::max (b, p.getEnd().inSeconds());
            ++n;
        }
    if (n == 0)
        throw std::runtime_error ("La pista no tiene clips de audio que consolidar");
    auto file = toFile (outPath);
    file.getParentDirectory().createDirectory();
    if (file.exists() && ! file.deleteFile())
        throw std::runtime_error ("No se puede escribir " + outPath);
    if (edit.getTransport().isPlaying())
        edit.getTransport().stop (false, false);
    impl->relinkAllLabs();
    const double sr = impl->engine->getDeviceManager().getSampleRate();
    const int padSamples = juce::roundToInt (sr * renderPadSeconds);
    const auto pad = te::TimeDuration::fromSamples (padSamples, sr);
    juce::BigInteger one;
    one.setBit (te::getAllTracks (edit).indexOf (s.track.get()));
    auto raw = file.getSiblingFile (file.getFileNameWithoutExtension() + ".afo-render.wav");
    raw.deleteFile();
    const bool ok = te::Renderer::renderToFile ("AllForOne", raw, edit,
                                                te::TimeRange (te::TimePosition::fromSeconds (a) - pad, te::TimePosition::fromSeconds (b)),
                                                one, false, false, {}, false)
                    && raw.existsAsFile() && trimWavStart (raw, file, padSamples);
    raw.deleteFile();
    if (! ok || ! file.existsAsFile())
        throw std::runtime_error ("No se pudo consolidar la pista");
    return setTrackAudio (trackId, outPath, a);
}

std::string Engine::freezeTrack (int trackId, bool on)
{
    requireMessageThread();
    auto& ui = static_cast<AfoUIBehaviour&> (impl->engine->getUIBehaviour());
    ui.lastWarning.clear();
    auto& s = impl->slot (trackId);
    auto& t = *s.track;
    if (on == t.isFrozen (te::Track::individualFreeze))
        return "";
    auto& edit = *impl->edit;
    if (edit.getTransport().isRecording())
        return "Termina de grabar antes de congelar";
    if (edit.getTransport().isPlaying())
        edit.getTransport().stop (false, false);
    if (on)
    {
        if (t.getClips().isEmpty())
            return "La pista no tiene nada que congelar";
        if (impl->armedTrack == trackId || impl->armedSet.count (trackId) > 0)
            return "Desarma la pista antes de congelarla";
        // Punto de congelación delante del fader y de los envíos pre-fader: instrumento y efectos quedan
        // dentro; volumen, paneo, envíos y automatización de la pista siguen vivos
        t.removeFreezePoint();
        t.pluginList.insertPlugin (te::FreezePointPlugin::create(), t.pluginList.indexOf (impl->anchor (trackId)));
        edit.dispatchPendingUpdatesSynchronously();
        t.setFrozen (true, te::Track::individualFreeze);
        if (! t.isFrozen (te::Track::individualFreeze) || ! te::TemporaryFileManager::getFreezeFileForTrack (t).existsAsFile())
        {
            t.setFrozen (false, te::Track::individualFreeze);
            t.removeFreezePoint();
            return ui.lastWarning.isNotEmpty() ? toStd (ui.lastWarning) : "No se pudo congelar la pista";
        }
    }
    else
    {
        auto f = te::TemporaryFileManager::getFreezeFileForTrack (t);
        t.setFrozen (false, te::Track::individualFreeze);
        t.removeFreezePoint();
        f.deleteFile();
    }
    edit.getTransport().ensureContextAllocated();
    return "";
}

// ---------------- G6: grupos VCA ----------------
namespace
{
    VcaInfo vcaInfoOf (int id, te::FolderTrack& f, const std::map<int, std::unique_ptr<TrackSlot>>& slots)
    {
        VcaInfo v;
        v.id = id;
        v.name = toStd (f.getName());
        if (auto* p = f.getVCAPlugin()) v.db = p->getVolumeDb();
        for (auto& [tid, s] : slots)
            if (s->track != nullptr && s->track->getParentFolderTrack() == &f)
                v.members.push_back (tid);
        return v;
    }
}

VcaInfo Engine::addVca (const std::string& name)
{
    requireMessageThread();
    auto& edit = *impl->edit;
    // La carpeta nace ya con su VCA en el estado: así FolderTrack lo encuentra al inicializarse (con
    // insertNewFolderTrack el VCA llega después y la carpeta solo se entera en un aviso asíncrono)
    juce::ValueTree v (te::IDs::FOLDERTRACK);
    v.addChild (te::VCAPlugin::create(), -1, nullptr);
    te::FolderTrack::Ptr f = dynamic_cast<te::FolderTrack*> (edit.insertTrack (te::TrackInsertPoint::getEndOfTracks (edit), v, nullptr).get());
    if (f == nullptr || f->getVCAPlugin() == nullptr)
        throw std::runtime_error ("afo_audio: Tracktion no pudo crear el grupo VCA");
    f->setName (juce::String::fromUTF8 (name.c_str()));
    const int id = impl->nextVcaId++;
    impl->vcaFolders[id] = f;
    return vcaInfoOf (id, *f, impl->slots);
}

bool Engine::removeVca (int vcaId)
{
    requireMessageThread();
    auto it = impl->vcaFolders.find (vcaId);
    if (it == impl->vcaFolders.end())
        return false;
    setVcaMembers (vcaId, {});
    impl->edit->deleteTrack (it->second.get());
    impl->vcaFolders.erase (it);
    impl->edit->restartPlayback();
    return true;
}

std::string Engine::setVcaMembers (int vcaId, const std::vector<int>& trackIds)
{
    requireMessageThread();
    auto it = impl->vcaFolders.find (vcaId);
    if (it == impl->vcaFolders.end())
        return "Ese grupo VCA ya no existe";
    auto& edit = *impl->edit;
    auto folder = it->second;
    for (int tid : trackIds)
    {
        auto st = impl->slots.find (tid);
        if (st == impl->slots.end() || st->second->track == nullptr)
            return "Esa pista ya no existe";
        if (st->second->auxBus >= 0)
            return "Un bus Aux no entra en un grupo VCA: mete las pistas que le mandan";
    }
    // fuera las que ya no están (vuelven sueltas, justo detrás del grupo)
    for (auto& [tid, s] : impl->slots)
        if (s->track != nullptr && s->track->getParentFolderTrack() == folder.get()
            && std::find (trackIds.begin(), trackIds.end(), tid) == trackIds.end())
            edit.moveTrack (s->track, te::TrackInsertPoint (nullptr, folder.get()));
    // dentro las nuevas (si estaban en otro grupo, salen de él: una pista, un grupo)
    for (int tid : trackIds)
    {
        auto& t = impl->slots[tid]->track;
        if (t->getParentFolderTrack() == folder.get())
            continue;
        auto subs = folder->getAllSubTracks (false);
        edit.moveTrack (t, te::TrackInsertPoint (folder.get(), subs.isEmpty() ? nullptr : subs.getLast()));
    }
    edit.restartPlayback();                     // el fader de cada pista vuelve a buscar su VCA
    return "";
}

void Engine::setVcaGainDb (int vcaId, float db)
{
    requireMessageThread();
    auto it = impl->vcaFolders.find (vcaId);
    if (it == impl->vcaFolders.end())
        throw std::out_of_range ("afo_audio: grupo VCA inexistente " + std::to_string (vcaId));
    if (auto* p = it->second->getVCAPlugin())
        p->setVolumeDb (juce::jlimit (-100.0f, 6.0f, db));
}

std::vector<VcaInfo> Engine::vcas() const
{
    std::vector<VcaInfo> r;
    for (auto& [id, f] : impl->vcaFolders)
        r.push_back (vcaInfoOf (id, *f, impl->slots));
    return r;
}

int Engine::trackVca (int trackId) const
{
    auto* parent = impl->slot (trackId).track->getParentFolderTrack();
    for (auto& [id, f] : impl->vcaFolders)
        if (f.get() == parent) return id;
    return 0;
}

bool Engine::trackFrozen (int trackId) const
{
    return impl->slot (trackId).track->isFrozen (te::Track::individualFreeze);
}

std::string Engine::frozenFile (int trackId) const
{
    auto& t = *impl->slot (trackId).track;
    return t.isFrozen (te::Track::individualFreeze) ? toStd (te::TemporaryFileManager::getFreezeFileForTrack (t).getFullPathName()) : std::string();
}

// El motor congela en su formato propio de coma flotante: aquí se copia a WAV (32 bits) para quien lo lea fuera
bool Engine::exportFrozen (int trackId, const std::string& outPath) const
{
    requireMessageThread();
    const auto src = frozenFile (trackId);
    if (src.empty())
        return false;
    std::unique_ptr<juce::AudioFormatReader> reader (te::AudioFileUtils::createReaderFor (*impl->engine, toFile (src)));
    if (reader == nullptr || reader->lengthInSamples <= 0)
        return false;
    auto dst = toFile (outPath);
    dst.getParentDirectory().createDirectory();
    if (dst.exists() && ! dst.deleteFile())
        return false;
    auto os = std::make_unique<juce::FileOutputStream> (dst);
    if (! os->openedOk())
        return false;
    juce::WavAudioFormat wav;
    std::unique_ptr<juce::AudioFormatWriter> writer (wav.createWriterFor (os.get(), reader->sampleRate, reader->numChannels, 32, {}, 0));
    if (writer == nullptr)
        return false;
    os.release();
    return writer->writeFromAudioReader (*reader, 0, reader->lengthInSamples);
}

std::vector<float> Engine::trackPeaks (int id, int numBuckets) const
{
    auto& s = impl->slot (id);
    numBuckets = juce::jlimit (1, 20000, numBuckets);
    std::vector<float> peaks ((size_t) numBuckets, 0.0f);

    juce::AudioFormatManager fm;
    fm.registerBasicFormats();
    std::unique_ptr<juce::AudioFormatReader> reader (fm.createReaderFor (toFile (s.info.sourcePath)));
    if (reader == nullptr || reader->lengthInSamples <= 0)
        return peaks;

    const auto total = reader->lengthInSamples;
    for (int b = 0; b < numBuckets; ++b)
    {
        const auto start = total * b / numBuckets;
        const auto end = total * (b + 1) / numBuckets;
        float lowL = 0, highL = 0, lowR = 0, highR = 0;
        reader->readMaxLevels (start, juce::jmax ((juce::int64) 1, end - start), lowL, highL, lowR, highR);
        peaks[(size_t) b] = juce::jmax (std::abs (lowL), std::abs (highL), std::abs (lowR), std::abs (highR));
    }
    return peaks;
}

void Engine::setTrackGainDb (int id, float db)
{
    requireMessageThread();
    auto& s = impl->slot (id);
    s.staticDb = clampDb (db);
    if (auto* vp = s.track->getVolumePlugin())
        vp->setVolumeDb (s.staticDb);
}

void Engine::setTrackPan (int id, float pan)
{
    requireMessageThread();
    auto& s = impl->slot (id);
    s.staticPan = juce::jlimit (-1.0f, 1.0f, pan);
    if (auto* vp = s.track->getVolumePlugin())
        vp->setPan (s.staticPan);
}

bool Engine::setTrackAutomation (int trackId, const std::string& param, const std::vector<std::pair<double, float>>& points)
{
    requireMessageThread();
    auto& s = impl->slot (trackId);
    auto* vp = s.track->getVolumePlugin();
    if (vp == nullptr || (param != "volume" && param != "pan"))
        return false;
    const bool vol = param == "volume";
    auto& ap = vol ? *vp->volParam : *vp->panParam;
    auto& curve = ap.getCurve();
    curve.clear();
    for (auto& [t, v] : points)
    {
        const float x = vol ? te::decibelsToVolumeFaderPosition (clampDb (v)) : juce::jlimit (-1.0f, 1.0f, v);
        curve.addPoint (te::TimePosition::fromSeconds (std::max (0.0, t)), x, 0.0f);
    }
    ap.updateStream();
    if (points.empty())
    {
        if (vol) vp->setVolumeDb (s.staticDb); else vp->setPan (s.staticPan);
    }
    else
        ap.updateToFollowCurve (impl->edit->getTransport().getPosition());
    return true;
}

std::vector<std::pair<double, float>> Engine::trackAutomation (int trackId, const std::string& param) const
{
    std::vector<std::pair<double, float>> r;
    auto* vp = impl->slot (trackId).track->getVolumePlugin();
    if (vp == nullptr || (param != "volume" && param != "pan"))
        return r;
    const bool vol = param == "volume";
    auto& curve = (vol ? *vp->volParam : *vp->panParam).getCurve();
    for (int i = 0; i < curve.getNumPoints(); ++i)
    {
        const float x = curve.getPointValue (i);
        r.emplace_back (curve.getPointTime (i).inSeconds(), vol ? te::volumeFaderPositionToDB (x) : x);
    }
    return r;
}

void Engine::setTrackMute (int id, bool muted) { requireMessageThread(); impl->slot (id).track->setMute (muted); }
void Engine::setTrackSolo (int id, bool solo)  { requireMessageThread(); impl->slot (id).track->setSolo (solo); }

void Engine::setMasterGainDb (float db)
{
    requireMessageThread();
    impl->master->gainDb = clampDb (db);
}

float Engine::masterGainDb() const { return impl->master->gainDb.load(); }

void Engine::setBusGainDb (float db) { requireMessageThread(); impl->mixBus->gainDb = clampDb (db); }
float Engine::busGainDb() const      { return impl->mixBus->gainDb.load(); }

void Engine::setMasterCeiling (float db) { requireMessageThread(); impl->master->ceilingDb = juce::jlimit (-6.0f, 0.0f, db); }
float Engine::masterCeiling() const      { return impl->master->ceilingDb.load(); }

void Engine::setMasterProcessing (float drive, float tone, bool limiter)
{
    requireMessageThread();
    impl->master->drive = juce::jlimit (0.0f, 100.0f, drive);
    impl->master->tone = juce::jlimit (0.0f, 100.0f, tone);
    impl->master->limiterOn = limiter;
}

void Engine::play()
{
    requireMessageThread();
    auto& t = impl->edit->getTransport();
    t.ensureContextAllocated();
    impl->relinkAllLabs();                       // latencia de plugins externos ya preparados
    impl->attachMasterMeter();
    t.play (false);
}

void Engine::pause()  { requireMessageThread(); impl->edit->getTransport().stop (false, false); }

void Engine::stop()
{
    requireMessageThread();
    auto& t = impl->edit->getTransport();
    t.stop (false, false);
    t.setPosition (te::TimePosition());
}

bool Engine::isPlaying() const          { return impl->edit->getTransport().isPlaying(); }
double Engine::positionSeconds() const  { return impl->edit->getTransport().getPosition().inSeconds(); }
void Engine::setPositionSeconds (double s)
{
    requireMessageThread();
    impl->edit->getTransport().setPosition (te::TimePosition::fromSeconds (juce::jmax (0.0, s)));
}
double Engine::lengthSeconds() const    { return impl->edit->getLength().inSeconds(); }

void Engine::setTempo (double bpm)
{
    requireMessageThread();
    if (auto* t = impl->edit->tempoSequence.getTempo (0))
        t->setBpm (juce::jlimit (20.0, 400.0, bpm));
    for (auto& [id, f] : impl->fxSlots)
        if (f.fx != nullptr)
            f.fx->bpm = (float) juce::jlimit (20.0, 400.0, bpm);
    for (auto& [id, s] : impl->slots)
        if (s->synth != nullptr)
            s->synth->bpm = (float) juce::jlimit (20.0, 400.0, bpm);         // arpegiador
}

void Engine::setMeter (int beats)
{
    requireMessageThread();
    if (auto* t = impl->edit->tempoSequence.getTimeSig (0))
        t->setStringTimeSig (juce::String (juce::jlimit (2, 7, beats)) + "/4");
}
int Engine::meter() const
{
    if (auto* t = impl->edit->tempoSequence.getTimeSig (0))
        return t->numerator;
    return 4;
}

void Engine::setClickEnabled (bool on)
{
    requireMessageThread();
    impl->edit->clickTrackEnabled = on;
    impl->edit->clickTrackRecordingOnly = false;
    impl->edit->clickTrackEmphasiseBars = true;          // el primer tiempo de cada compás, acentuado
}
bool Engine::clickEnabled() const         { return impl->edit->clickTrackEnabled.get(); }
void Engine::setClickVolume (float gain)  { requireMessageThread(); impl->edit->setClickTrackVolume (gain); }
float Engine::clickVolume() const         { return impl->edit->getClickTrackVolume(); }

void Engine::setLoop (bool on, double startSeconds, double endSeconds)
{
    requireMessageThread();
    auto& t = impl->edit->getTransport();
    const double a = juce::jmax (0.0, juce::jmin (startSeconds, endSeconds));
    const double b = juce::jmax (startSeconds, endSeconds);
    if (b - a >= 0.05)
        t.setLoopRange (te::TimeRange (te::TimePosition::fromSeconds (a), te::TimePosition::fromSeconds (b)));
    t.looping = on && t.getLoopRange().getLength().inSeconds() >= 0.05;
}
bool Engine::loopEnabled() const  { return impl->edit->getTransport().looping.get(); }
double Engine::loopStart() const  { return impl->edit->getTransport().getLoopRange().getStart().inSeconds(); }
double Engine::loopEnd() const    { return impl->edit->getTransport().getLoopRange().getEnd().inSeconds(); }

double Engine::tempo() const
{
    if (auto* t = impl->edit->tempoSequence.getTempo (0))
        return t->getBpm();
    return 0.0;
}

Levels Engine::readLevels()
{
    Levels l;
    impl->attachMasterMeter();
    l.masterL = impl->masterClient.getAndClearAudioLevel (0).dB;
    l.masterR = impl->masterClient.getAndClearAudioLevel (1).dB;
    l.masterVu = juce::jmax (-100.0f, impl->master->vuDb.load());
    for (auto& [id, s] : impl->slots)
    {
        l.tracks[id] = juce::jmax (s->meter.getAndClearAudioLevel (0).dB, s->meter.getAndClearAudioLevel (1).dB);
        l.loud[id] = Impl::read (s->loud);
    }
    l.master = Impl::read (impl->masterLoud);
    l.bus = Impl::read (impl->mixBus);
    return l;
}

void Engine::resetLoudness()
{
    requireMessageThread();
    if (impl->masterLoud != nullptr) impl->masterLoud->meter.resetIntegrated();
    if (impl->mixBus != nullptr) impl->mixBus->meter.resetIntegrated();
    for (auto& [id, s] : impl->slots)
        if (s->loud != nullptr) s->loud->meter.resetIntegrated();
}

MixMeasure Engine::measureMix()
{
    requireMessageThread();
    MixMeasure r;
    auto& edit = *impl->edit;
    const auto audible = impl->audibleTracks();
    if (edit.getLength() <= te::TimeDuration() || audible.isZero())
        return r;
    if (edit.getTransport().isPlaying())
        edit.getTransport().stop (false, false);
    resetLoudness();
    double sr = 48000.0;
    if (auto* dev = impl->engine->getDeviceManager().deviceManager.getCurrentAudioDevice())
        sr = dev->getCurrentSampleRate();
    // Como Renderer::measureStatistics pero con los plugins del master (su medidor es el que cuenta)
    // y sin archivo de destino: el audio solo pasa por los medidores
    auto turnOff = [&edit]
    {
        for (auto f : te::getAllPlugins (edit, true))
            while (! f->baseClassNeedsInitialising())
                f->baseClassDeinitialise();
    };
    {
        const te::Edit::ScopedRenderStatus srs (edit, true);
        te::TransportControl::stopAllTransports (*impl->engine, false, true);
        turnOff();
        te::Renderer::Parameters p (edit);
        p.audioFormat = impl->engine->getAudioFileFormatManager().getDefaultFormat();
        p.blockSizeForAudio = 512;
        p.sampleRateForAudio = sr;
        // Empieza antes, en silencio, como el export (renderToWav): el primer bloque no sale corrido
        p.time = te::TimeRange (te::TimePosition() - te::TimeDuration::fromSeconds (renderPadSeconds), te::TimePosition() + edit.getLength());
        p.tracksToDo = audible;
        p.usePlugins = true;
        p.useMasterPlugins = true;
        te::Renderer::RenderTask task ("AllForOne", p, nullptr, nullptr);
        while (task.runJob() == juce::ThreadPoolJob::jobNeedsRunningAgain) {}
        turnOff();
    }
    r.master = Impl::read (impl->masterLoud);
    r.bus = Impl::read (impl->mixBus);
    r.ok = r.master.maxPeakDb > -100.0f;
    r.seconds = edit.getLength().inSeconds();
    for (auto& [id, s] : impl->slots)
        r.tracks[id] = Impl::read (s->loud);
    edit.getTransport().ensureContextAllocated();
    impl->attachMasterMeter();
    return r;
}

bool Engine::renderToWav (const std::string& path)
{
    requireMessageThread();
    auto& edit = *impl->edit;
    if (edit.getLength() <= te::TimeDuration())
        return false;

    // Tracktion renderiza todas las pistas que recibe, aunque estén silenciadas.
    // Exportamos lo que se escucha: con solo activo, solo esas; si no, las no silenciadas.
    auto audible = impl->audibleTracks();
    if (audible.isZero())
        return false;

    auto file = toFile (path);
    file.getParentDirectory().createDirectory();
    // Los streams de JUCE no truncan: un archivo existente quedaría con datos viejos/corruptos
    if (file.exists() && ! file.deleteFile())
        return false;
    if (edit.getTransport().isPlaying())
        edit.getTransport().stop (false, false);
    impl->relinkAllLabs();

    // Tracktion arranca el render con un salto del cabezal: el primer bloque sale corrido (64 muestras
    // sin efectos, y con latencia se desplaza o se pierde lo que suena en él). Se empieza un segundo
    // antes, en silencio, y se recorta ese segundo: la canción entera sale en su sitio
    const double sr = impl->engine->getDeviceManager().getSampleRate();
    const int padSamples = juce::roundToInt (sr * renderPadSeconds);
    const auto pad = te::TimeDuration::fromSamples (padSamples, sr);
    auto raw = file.getSiblingFile (file.getFileNameWithoutExtension() + ".afo-render.wav");
    raw.deleteFile();
    const bool ok = te::Renderer::renderToFile ("AllForOne", raw, edit, te::TimeRange (te::TimePosition() - pad, te::TimePosition() + edit.getLength()),
                                                audible, true, true, {}, false)
                    && raw.existsAsFile() && trimWavStart (raw, file, padSamples);
    raw.deleteFile();
    return ok && file.existsAsFile();
}

//==============================================================================
// Dispositivo de audio
AudioDeviceOptions Engine::audioDeviceOptions (const std::string& typeName) const
{
    AudioDeviceOptions o;
    auto& dm = impl->engine->getDeviceManager().deviceManager;
    const auto wanted = typeName.empty() ? dm.getCurrentAudioDeviceType() : juce::String::fromUTF8 (typeName.c_str());
    juce::AudioIODeviceType* type = nullptr;
    for (auto* t : dm.getAvailableDeviceTypes())
        if (t->getTypeName() == wanted)
            type = t;
    if (type == nullptr)
        return o;
    type->scanForDevices();
    o.typeName = toStd (type->getTypeName());
    for (auto& n : type->getDeviceNames (false)) o.outputs.push_back (toStd (n));
    for (auto& n : type->getDeviceNames (true))  o.inputs.push_back (toStd (n));
    o.separateInputsAndOutputs = type->hasSeparateInputsAndOutputs();
    if (auto* dev = dm.getCurrentAudioDevice(); dev != nullptr && dev->getTypeName() == type->getTypeName())
    {
        for (auto r : dev->getAvailableSampleRates()) o.sampleRates.push_back (r);
        for (auto b : dev->getAvailableBufferSizes()) o.bufferSizes.push_back (b);
        for (auto& n : dev->getInputChannelNames())  o.inputChannels.push_back (toStd (n));
        for (auto& n : dev->getOutputChannelNames()) o.outputChannels.push_back (toStd (n));
        o.hasControlPanel = dev->hasControlPanel();
        const double sr = juce::jmax (1.0, dev->getCurrentSampleRate());
        o.inputLatencyMs = 1000.0 * dev->getInputLatencyInSamples() / sr;
        o.outputLatencyMs = 1000.0 * dev->getOutputLatencyInSamples() / sr;
    }
    return o;
}

std::string Engine::setAudioDevice (const std::string& typeName, const std::string& output, const std::string& input,
                                    double sampleRate, int bufferSize)
{
    requireMessageThread();
    auto& tdm = impl->engine->getDeviceManager();
    auto& dm = tdm.deviceManager;
    auto& transport = impl->edit->getTransport();
    if (transport.isRecording())
        return "No se puede cambiar el dispositivo mientras se graba";
    transport.stop (false, false);
    impl->preview.transport.stop();
    if (impl->armedTrack != 0)
        disarm();

    // Lo que funcionaba antes: si el driver nuevo no abre, se vuelve a él (nunca quedarse sin audio)
    const auto prevType = dm.getCurrentAudioDeviceType();
    juce::AudioDeviceManager::AudioDeviceSetup prevSetup;
    dm.getAudioDeviceSetup (prevSetup);
    const bool prevOpen = dm.getCurrentAudioDevice() != nullptr;

    const auto type = juce::String::fromUTF8 (typeName.c_str());
    if (type.isNotEmpty() && type != dm.getCurrentAudioDeviceType())
        dm.setCurrentAudioDeviceType (type, true);
    juce::AudioDeviceManager::AudioDeviceSetup setup;
    dm.getAudioDeviceSetup (setup);
    bool separate = true;
    if (auto* t = dm.getCurrentDeviceTypeObject())
        separate = t->hasSeparateInputsAndOutputs();
    if (! output.empty()) setup.outputDeviceName = juce::String::fromUTF8 (output.c_str());
    setup.inputDeviceName = separate ? juce::String::fromUTF8 (input.c_str()) : setup.outputDeviceName;
    if (sampleRate > 0) setup.sampleRate = sampleRate;
    if (bufferSize > 0) setup.bufferSize = bufferSize;
    // Todos los canales: Tracktion los ofrece como entradas/salidas mono y estéreo
    setup.useDefaultInputChannels = setup.useDefaultOutputChannels = false;
    setup.inputChannels.clear();  setup.inputChannels.setRange (0, 64, true);
    setup.outputChannels.clear(); setup.outputChannels.setRange (0, 64, true);
    auto err = dm.setAudioDeviceSetup (setup, true);
    if (err.isEmpty() && dm.getCurrentAudioDevice() == nullptr)
        err = "El driver no abrió ningún dispositivo";
    if (err.isNotEmpty() && prevOpen)
    {
        dm.setCurrentAudioDeviceType (prevType, true);
        if (dm.setAudioDeviceSetup (prevSetup, true).isEmpty())
            err << " (se mantiene " << prevType << " · " << prevSetup.outputDeviceName << ")";
    }

    // JUCE avisa del cambio y Tracktion rehace sus entradas/salidas de forma asíncrona: se aplica
    // ya, para que al volver de aquí las entradas existan y nada pendiente pare luego el transporte
    dm.dispatchPendingMessages();
    tdm.rescanWaveDeviceList();
    tdm.dispatchPendingUpdates();
    tdm.saveSettings();
    impl->routeOutputs();                        // ALFA-12: cada pista a su salida, si el dispositivo nuevo la tiene
    transport.freePlaybackContext();
    transport.ensureContextAllocated();
    impl->attachMasterMeter();
    impl->relinkAllLabs();                       // la latencia de cada rama, en muestras de la frecuencia nueva
    return toStd (err);
}

Performance Engine::performance() const
{
    auto& dm = impl->engine->getDeviceManager().deviceManager;
    return { dm.getCpuUsage(), dm.getXRunCount() };
}

std::vector<float> Engine::latencyBurst()
{
    // 100 ms de ruido de media banda (−12 dB de pico), siempre el mismo: su autocorrelación es una aguja
    constexpr int n = 4800;
    std::vector<float> x ((size_t) n);
    juce::Random r (20261129);
    float low = 0;
    for (int i = 0; i < n; ++i)
    {
        const float w = r.nextFloat() * 2.0f - 1.0f;
        low += 0.45f * (w - low);
        const float edge = (float) juce::jmin (i, n - 1 - i) / 240.0f;
        x[(size_t) i] = 0.25f * juce::jmin (1.0f, edge) * juce::jlimit (-1.0f, 1.0f, low * 1.8f);
    }
    return x;
}

std::pair<int, double> Engine::findLatencyBurst (const std::vector<float>& rec)
{
    const auto ref = latencyBurst();
    const int n = (int) ref.size(), m = (int) rec.size() - n;
    if (m < 8)
        return { -1, 0.0 };
    int best = -1;
    double peak = 0, sum = 0;
    for (int d = 0; d < m; ++d)
    {
        float c = 0;
        for (int i = 0; i < n; ++i)
            c += ref[(size_t) i] * rec[(size_t) (d + i)];
        const double a = std::abs ((double) c);
        sum += a * a;
        if (a > peak) { peak = a; best = d; }
    }
    const double rms = std::sqrt (sum / m);
    const double conf = rms > 1.0e-12 ? peak / rms : 0.0;
    return { conf >= 8.0 ? best : -1, conf };
}

std::string Engine::latencyStart()
{
    requireMessageThread();
    auto& dm = impl->engine->getDeviceManager().deviceManager;
    auto* dev = dm.getCurrentAudioDevice();
    if (dev == nullptr)
        return "No hay dispositivo de audio abierto";
    if (dev->getActiveInputChannels().isZero())
        return "Elige antes una entrada en Audio: sin entrada no se puede medir";
    if (impl->edit->getTransport().isPlaying())
        return "Detén la reproducción para medir";
    if (impl->probe != nullptr)
        dm.removeAudioCallback (impl->probe.get());
    impl->probe = std::make_unique<Impl::LatencyProbe> (dev->getActiveInputChannels().countNumberOfSetBits(), dev->getCurrentSampleRate());
    impl->probe->reported = dev->getInputLatencyInSamples() + dev->getOutputLatencyInSamples();
    impl->latency = {};
    impl->latency.running = true;
    dm.addAudioCallback (impl->probe.get());
    return {};
}

LatencyResult Engine::latencyResult()
{
    requireMessageThread();
    auto& r = impl->latency;
    if (! r.running || impl->probe == nullptr || ! impl->probe->full.load())
    {
        r.adjustMs = recordAdjustMs();
        return r;
    }
    impl->engine->getDeviceManager().deviceManager.removeAudioCallback (impl->probe.get());
    auto& p = *impl->probe;
    const double sr = p.rate;
    r.running = false; r.done = true;
    r.reportedMs = 1000.0 * p.reported / sr;
    for (int c = 0; c < p.in.getNumChannels(); ++c)
    {
        std::vector<float> x (p.in.getReadPointer (c), p.in.getReadPointer (c) + p.in.getNumSamples());
        auto [at, conf] = findLatencyBurst (x);
        if (conf > r.confidence)
        {
            r.confidence = conf; r.channel = c;
            r.valid = at >= 0; r.samples = juce::jmax (0, at);
        }
    }
    r.ms = 1000.0 * r.samples / sr;
    r.adjustMs = recordAdjustMs();
    impl->probe.reset();
    return r;
}

void Engine::setRecordAdjustMs (double ms)
{
    requireMessageThread();
    auto& tdm = impl->engine->getDeviceManager();
    for (int i = 0; i < tdm.getNumWaveInDevices(); ++i)
        if (auto* w = tdm.getWaveInDevice (i))
            w->setRecordAdjustmentMs (ms);
    tdm.saveSettings();
}

double Engine::recordAdjustMs() const
{
    auto& tdm = impl->engine->getDeviceManager();
    for (int i = 0; i < tdm.getNumWaveInDevices(); ++i)
        if (auto* w = tdm.getWaveInDevice (i))
            return w->getRecordAdjustmentMs();
    return 0.0;
}

bool Engine::showAudioControlPanel()
{
    requireMessageThread();
    auto& dm = impl->engine->getDeviceManager().deviceManager;
    auto* dev = dm.getCurrentAudioDevice();
    if (dev == nullptr || ! dev->hasControlPanel())
        return false;
    if (dev->showControlPanel())          // el driver pide reiniciar (cambió búfer o frecuencia)
    {
        dm.closeAudioDevice();
        dm.restartLastAudioDevice();
    }
    impl->engine->getDeviceManager().saveSettings();
    return true;
}

//==============================================================================
// Grabación
std::vector<std::string> Engine::recordInputs() const
{
    std::vector<std::string> r;
    auto& dm = impl->engine->getDeviceManager();
    for (int i = 0; i < dm.getNumWaveInDevices(); ++i)
        if (auto* w = dm.getWaveInDevice (i))
            r.push_back (toStd (w->getName()));
    return r;
}

TrackInfo Engine::addRecordTrack (const std::string& name)
{
    requireMessageThread();
    auto& edit = *impl->edit;
    edit.ensureNumberOfAudioTracks ((int) te::getAudioTracks (edit).size() + 1);
    auto* track = te::getAudioTracks (edit).getLast();
    track->setName (juce::String::fromUTF8 (name.c_str()));
    auto slot = std::make_unique<TrackSlot>();
    slot->id = impl->nextId++;
    slot->track = track;
    slot->info.id = slot->id;
    slot->info.name = name;
    slot->info.numChannels = 2;
    if (auto* lm = track->getLevelMeterPlugin())
        lm->measurer.addClient (slot->meter);
    impl->addLoudness (*slot);
    auto info = slot->info;
    impl->slots[slot->id] = std::move (slot);
    edit.getTransport().ensureContextAllocated();
    impl->attachMasterMeter();
    return info;
}

std::string Engine::armTrack (int trackId, const std::string& input, bool monitor, bool add)
{
    requireMessageThread();
    impl->unfrozen (trackId);
    auto& slot = impl->slot (trackId);
    auto& edit = *impl->edit;
    auto& transport = edit.getTransport();
    if (transport.isRecording())
        return "Ya se está grabando";
    auto* dev = impl->findInput (input);
    if (dev == nullptr)
        return "No hay entradas de audio en el dispositivo actual (revisa la configuración de audio)";
    if (! dev->isEnabled())
        dev->setEnabled (true);
    dev->setMonitorMode (monitor ? te::InputDevice::MonitorMode::on : te::InputDevice::MonitorMode::off);

    transport.ensureContextAllocated();
    auto* inst = impl->instanceFor (dev);
    if (inst == nullptr)                       // entrada recién activada: el contexto debe recrearse
    {
        transport.freePlaybackContext();
        transport.ensureContextAllocated();
        inst = impl->instanceFor (dev);
    }
    if (inst == nullptr)
        return "La entrada no está disponible";

    if (impl->armedMidi != nullptr)            // el teclado MIDI deja de estar armado
    {
        impl->armedMidi->setMonitorMode (te::InputDevice::MonitorMode::off);
        impl->armedMidi = nullptr;
    }
    if (add)                                   // G3: quita solo lo que esta pista tuviera armado
    {
        for (auto* other : edit.getAllInputDevices())
            for (auto id : other->getTargets())
                if (id == slot.track->itemID)
                {
                    other->setRecordingEnabled (id, false);
                    [[maybe_unused]] auto r = other->removeTarget (id, nullptr);
                }
    }
    else
    {
        for (auto* other : edit.getAllInputDevices())      // una sola pista armada
            for (auto id : other->getTargets())
            {
                other->setRecordingEnabled (id, false);
                [[maybe_unused]] auto r = other->removeTarget (id, nullptr);
            }
        impl->armedSet.clear();
    }
    auto res = inst->setTarget (slot.track->itemID, ! add, nullptr);   // añadir: la entrada sigue en las otras
    if (! res)
        return toStd (res.error());
    inst->setRecordingEnabled (slot.track->itemID, true);
    impl->armedSet[trackId] = dev;

    if (! add || impl->armedTrack == 0 || impl->armedInput == nullptr)   // la principal: su medidor y su estado
    {
        if (impl->armedInput != nullptr)
            impl->armedInput->levelMeasurer.removeClient (impl->inputClient);
        dev->levelMeasurer.addClient (impl->inputClient);
        impl->armedInput = dev;
        impl->armedTrack = trackId;
    }
    impl->monitor = monitor;
    edit.restartPlayback();
    impl->attachMasterMeter();
    return {};
}

void Engine::disarm()
{
    requireMessageThread();
    auto& edit = *impl->edit;
    if (impl->armedMidi != nullptr)
        impl->armedMidi->setMonitorMode (te::InputDevice::MonitorMode::off);
    impl->armedMidi = nullptr;
    if (edit.getTransport().isRecording())
        edit.getTransport().stop (true, false);
    for (auto* inst : edit.getAllInputDevices())
        for (auto id : inst->getTargets())
        {
            inst->setRecordingEnabled (id, false);
            [[maybe_unused]] auto r = inst->removeTarget (id, nullptr);
        }
    if (impl->armedInput != nullptr)
    {
        impl->armedInput->levelMeasurer.removeClient (impl->inputClient);
        impl->armedInput->setMonitorMode (te::InputDevice::MonitorMode::off);
    }
    impl->armedInput = nullptr;
    impl->armedTrack = 0;
    impl->armedSet.clear();
}

std::string Engine::startRecording()
{
    requireMessageThread();
    auto& ui = static_cast<AfoUIBehaviour&> (impl->engine->getUIBehaviour());
    ui.lastWarning.clear();
    if (impl->armedTrack == 0 || (impl->armedInput == nullptr && impl->armedMidi == nullptr))
        return "Arma una pista primero";
    auto& t = impl->edit->getTransport();
    if (t.isRecording())
        return {};
    if (t.looping && impl->armedMidi == nullptr)   // G3: las condiciones de Tracktion, dichas antes de intentarlo
    {
        if (impl->edit->recordingPunchInOut)
            return "Punch y bucle a la vez no se puede: apaga el bucle para el punch, o el punch para grabar una toma por vuelta";
        if (t.getLoopRange().getLength().inSeconds() < 2.0)
            return "Para grabar en bucle el tramo debe durar al menos 2 s";
    }
    impl->clipsBeforeRec.clear();
    for (auto* c : impl->slot (impl->armedTrack).track->getClips())
        impl->clipsBeforeRec.push_back (c->itemID);
    impl->clipsBefore.clear();
    impl->baseOf.clear();
    for (auto& [id, dev] : impl->armedSet)
    {
        const auto& src = impl->slot (id).info.sourcePath;
        if (! src.empty() && toFile (src).existsAsFile())
            if (auto cl = clips (id); ! cl.empty())
                impl->baseOf[id] = { src, cl };
        auto& v = impl->clipsBefore[id];
        for (auto* c : impl->slot (id).track->getClips())
            v.push_back (c->itemID);
        if (dev != nullptr)
            dev->setMergeMode (te::WaveInputDevice::getMergeModes()[1]);   // la toma reemplaza lo que había en su tramo (punch: solo ahí)
    }
    impl->recordStart = t.getPosition().inSeconds();
    t.record (false, false);
    impl->attachMasterMeter();
    if (ui.lastWarning.isNotEmpty())
    {
        t.stop (false, false);
        return toStd (ui.lastWarning);
    }
    if (! t.isRecording())
        return "Tracktion no pudo empezar a grabar (¿dispositivo cerrado?)";
    for (const auto& [id, dev] : impl->armedSet)
    {
        auto* input = dev != nullptr ? impl->instanceFor (dev) : nullptr;
        if (input == nullptr || input->getRecordingFile (impl->slot (id).track->itemID) == juce::File())
        {
            t.stop (true, false);
            return "Tracktion no abrió el archivo de toma para " + impl->slot (id).info.name;
        }
    }
    return {};
}

TrackInfo Engine::setTrackAudio (int trackId, const std::string& path, double startSeconds)
{
    requireMessageThread();
    impl->unfrozen (trackId);
    auto& slot = impl->slot (trackId);
    auto file = toFile (path);
    te::AudioFile af (*impl->engine, file);
    if (! file.existsAsFile() || ! af.isValid())
        throw std::runtime_error ("afo_audio: no se puede leer el audio: " + path);
    for (auto* c : juce::Array<te::Clip*> (slot.track->getClips()))   // copia: quitar uno cambia la lista
        c->removeFromParent();
    const auto start = te::TimePosition::fromSeconds (std::max (0.0, startSeconds));
    const auto len = te::TimeDuration::fromSeconds (af.getLength());
    if (slot.track->insertWaveClip (file.getFileNameWithoutExtension(), file, { { start, start + len }, te::TimeDuration() }, false) == nullptr)
        throw std::runtime_error ("afo_audio: Tracktion no pudo crear el clip");
    slot.info.sourcePath = path;
    slot.info.startSeconds = start.inSeconds();
    slot.info.lengthSeconds = af.getLength();
    slot.info.sampleRate = af.getSampleRate();
    slot.info.numChannels = af.getNumChannels();
    impl->edit->getTransport().ensureContextAllocated();
    return slot.info;
}

TrackInfo Engine::stopRecording (bool discard)
{
    requireMessageThread();
    if (impl->armedTrack == 0)
        throw std::runtime_error ("afo_audio: no hay pista armada");
    if (! impl->armedSet.empty())
    {
        const int primary = impl->armedTrack;
        for (auto& info : stopRecordingAll (discard))
            if (info.id == primary)
                return info;
        return impl->slot (primary).info;
    }
    auto& t = impl->edit->getTransport();
    auto& slot = impl->slot (impl->armedTrack);
    if (t.isRecording() || t.isPlaying())
        t.stop (discard, false);

    // La toma más reciente queda como el audio de la pista (las anteriores salen del Edit; sus archivos siguen en disco)
    te::WaveAudioClip* take = nullptr;
    for (auto* c : slot.track->getClips())
        if (auto* w = dynamic_cast<te::WaveAudioClip*> (c))
            if (take == nullptr || w->getPosition().getStart() >= take->getPosition().getStart())
                take = w;
    if (take != nullptr && ! discard)
    {
        for (auto* c : juce::Array<te::Clip*> (slot.track->getClips()))
            if (c != take) c->removeFromParent();
        te::AudioFile af (*impl->engine, take->getOriginalFile());
        slot.info.sourcePath = toStd (take->getOriginalFile().getFullPathName());
        slot.info.startSeconds = take->getPosition().getStart().inSeconds();
        slot.info.lengthSeconds = take->getPosition().getLength().inSeconds();
        slot.info.sampleRate = af.getSampleRate();
        slot.info.numChannels = af.getNumChannels();
    }
    return slot.info;
}

std::vector<std::string> Engine::midiInputs()
{
    requireMessageThread();
    std::vector<std::string> r;
    for (auto& d : impl->engine->getDeviceManager().getMidiInDevices())
        if (d != nullptr && d->getDeviceType() == te::InputDevice::physicalMidiDevice)
            r.push_back (toStd (d->getName()));
    return r;
}

std::string Engine::armMidi (int trackId)
{
    requireMessageThread();
    impl->unfrozen (trackId);
    auto& slot = impl->slot (trackId);
    if (slot.synth == nullptr && slot.instrument == nullptr)
        return "Solo una pista de instrumento o de batería recibe MIDI";
    auto& edit = *impl->edit;
    auto& transport = edit.getTransport();
    if (transport.isRecording())
        return "Ya se está grabando";
    auto dev = impl->allMidiIns();
    if (dev == nullptr)
        return "La entrada MIDI se está preparando: vuelve a intentarlo en un momento";
    if (impl->armedTrack != 0)                 // una sola pista armada a la vez (audio o MIDI)
        disarm();
    for (auto& d : impl->engine->getDeviceManager().getMidiInDevices())   // los teclados conectados alimentan «All MIDI Ins»
        if (d != nullptr && d->getDeviceType() == te::InputDevice::physicalMidiDevice && ! d->isEnabled())
            d->setEnabled (true);
    if (! dev->isEnabled())
        dev->setEnabled (true);
    dev->mergeRecordings = false;              // cada toma, clip aparte: takeRecordedMidi la saca sin tocar el clip del patrón
    dev->replaceExistingClips = false;
    dev->setMonitorMode (te::InputDevice::MonitorMode::on);

    transport.ensureContextAllocated();
    auto* inst = impl->instanceFor (dev.get());
    if (inst == nullptr)
    {
        transport.freePlaybackContext();
        transport.ensureContextAllocated();
        inst = impl->instanceFor (dev.get());
    }
    if (inst == nullptr)
        return "La entrada MIDI no está disponible";
    auto res = inst->setTarget (slot.track->itemID, false, nullptr);
    if (! res)
        return toStd (res.error());
    inst->setRecordingEnabled (slot.track->itemID, true);
    impl->armedMidi = dev;
    impl->armedTrack = trackId;
    impl->monitor = true;
    edit.restartPlayback();
    impl->attachMasterMeter();
    return {};
}

int Engine::openMidiInputs()
{
    requireMessageThread();
    impl->closeMidiInputs();
    for (auto& d : impl->engine->getDeviceManager().getMidiInDevices())
        if (auto* p = dynamic_cast<te::PhysicalMidiInputDevice*> (d.get()))
        {
            if (! p->isEnabled())
                p->setEnabled (true);
            p->addListener (&impl->ccListener);
            impl->ccDevices.push_back (d);
        }
    return (int) impl->ccDevices.size();
}

std::vector<std::tuple<int, int, int>> Engine::pollMidiCc()
{
    std::vector<std::tuple<int, int, int>> r;
    const std::scoped_lock l (impl->ccListener.lock);
    r.swap (impl->ccListener.queue);
    return r;
}

void Engine::injectMidiCc (int channel, int control, int value)
{
    impl->ccListener.push (juce::jlimit (1, 16, channel), juce::jlimit (0, 127, control), juce::jlimit (0, 127, value));
}

std::vector<std::string> Engine::waveOutputs()
{
    requireMessageThread();
    std::vector<std::string> r;
    auto& dm = impl->engine->getDeviceManager();
    for (auto* d : dm.getWaveOutputDevices())
        if (d != nullptr && d->isEnabled() && d != dm.getDefaultWaveOutDevice())
            r.push_back (toStd (d->getName()));
    return r;
}

bool Engine::setTrackOutput (int trackId, const std::string& output)
{
    requireMessageThread();
    impl->slot (trackId);                        // pista inexistente: excepción
    impl->wantedOut[trackId] = juce::String::fromUTF8 (output.c_str());
    if (impl->routeOutputs())
    {
        impl->edit->restartPlayback();
        impl->attachMasterMeter();
    }
    return output == trackOutput (trackId);
}

std::string Engine::trackOutput (int trackId)
{
    requireMessageThread();
    auto& t = *impl->slot (trackId).track;
    if (impl->toMaster (t))
        return {};
    auto* d = t.getOutput().getOutputDevice (false);
    return d != nullptr ? toStd (d->getName()) : std::string();
}

std::vector<int> Engine::directOutTracks()
{
    requireMessageThread();
    std::vector<int> r;
    for (auto& [id, s] : impl->slots)
        if (! impl->toMaster (*s->track))
            r.push_back (id);
    return r;
}

bool Engine::midiArmed() const { return impl->armedMidi != nullptr; }

bool Engine::midiNote (int note, int velocity)
{
    requireMessageThread();
    if (impl->armedMidi == nullptr)
        return false;
    const int n = juce::jlimit (0, 127, note);
    auto m = velocity > 0 ? juce::MidiMessage::noteOn (1, n, (juce::uint8) juce::jlimit (1, 127, velocity))
                          : juce::MidiMessage::noteOff (1, n);
    m.setTimeStamp (juce::Time::getMillisecondCounterHiRes() * 0.001);
    impl->armedMidi->handleIncomingMidiMessage (m, impl->armedMidi->getMPESourceID());
    return true;
}

std::vector<std::tuple<double, double, int, int>> Engine::takeRecordedMidi()
{
    requireMessageThread();
    std::vector<std::tuple<double, double, int, int>> notes;
    if (impl->armedTrack == 0)
        return notes;
    auto& slot = impl->slot (impl->armedTrack);
    auto& ts = impl->edit->tempoSequence;
    juce::Array<te::Clip*> taken;
    for (auto* c : slot.track->getClips())
        if (std::find (impl->clipsBeforeRec.begin(), impl->clipsBeforeRec.end(), c->itemID) == impl->clipsBeforeRec.end())
            if (auto* mc = dynamic_cast<te::MidiClip*> (c))
            {
                for (auto* n : mc->getSequence().getNotes())
                {
                    const double a = ts.toBeats (mc->getTimeOfContentBeat (n->getStartBeat())).inBeats();
                    const double b = ts.toBeats (mc->getTimeOfContentBeat (n->getStartBeat() + n->getLengthBeats())).inBeats();
                    notes.emplace_back (a, std::max (1.0 / 64.0, b - a), n->getNoteNumber(), n->getVelocity());
                }
                taken.add (c);
            }
    for (auto* c : taken)
        c->removeFromParent();
    impl->clipsBeforeRec.clear();
    std::sort (notes.begin(), notes.end());
    return notes;
}

// G3 ---------------------------------------------------------------------------
void Engine::unarmTrack (int trackId)
{
    requireMessageThread();
    auto& edit = *impl->edit;
    if (edit.getTransport().isRecording())
        return;
    auto& slot = impl->slot (trackId);
    for (auto* inst : edit.getAllInputDevices())
        for (auto id : inst->getTargets())
            if (id == slot.track->itemID)
            {
                inst->setRecordingEnabled (id, false);
                [[maybe_unused]] auto r = inst->removeTarget (id, nullptr);
            }
    impl->armedSet.erase (trackId);
    if (impl->armedTrack == trackId)
    {
        if (impl->armedInput != nullptr)
            impl->armedInput->levelMeasurer.removeClient (impl->inputClient);
        impl->armedInput = nullptr;
        impl->armedTrack = 0;
        if (! impl->armedSet.empty())          // otra pista armada pasa a ser la principal
        {
            impl->armedTrack = impl->armedSet.begin()->first;
            impl->armedInput = impl->armedSet.begin()->second;
            if (impl->armedInput != nullptr)
                impl->armedInput->levelMeasurer.addClient (impl->inputClient);
        }
    }
}

std::vector<int> Engine::armedTracks() const
{
    std::vector<int> r;
    for (auto& [id, dev] : impl->armedSet)
        r.push_back (id);
    return r;
}

void Engine::setPunch (bool on)
{
    requireMessageThread();
    impl->edit->recordingPunchInOut = on;
}

bool Engine::punch() const { return impl->edit->recordingPunchInOut; }

// G3: la toma entera de una pista que ya tenía audio: lo de antes fuera del tramo grabado y la grabación
// dentro (con 10 ms de fundido en cada borde). Cada toma es un archivo, como las de «Rehacer con IA»; los
// clips que devuelve son los de antes, alargados o con uno nuevo si la grabación cae fuera de ellos.
static std::vector<ClipInfo> composeTake (const juce::File& base, std::vector<ClipInfo> cl, const juce::File& rec,
                                          double recOffset, double start, double len, const juce::File& out)
{
    juce::AudioFormatManager fm;
    fm.registerBasicFormats();
    std::unique_ptr<juce::AudioFormatReader> rb (fm.createReaderFor (base)), rr (fm.createReaderFor (rec));
    if (rb == nullptr || rr == nullptr || rb->sampleRate <= 0 || rr->sampleRate <= 0)
        throw std::runtime_error ("afo_audio: no se pueden leer las tomas para unirlas");
    std::sort (cl.begin(), cl.end(), [] (auto& x, auto& y) { return x.start < y.start; });
    const ClipInfo* ref = &cl.front();          // el clip que suena donde empieza la grabación (o el primero)
    for (auto& c : cl)
        if (c.start <= start + 1e-6)
            ref = &c;
    double fileStart = start - ref->start + ref->offset;
    const double pad = std::max (0.0, -fileStart);   // grabado antes del principio del archivo: se alarga por delante
    fileStart += pad;
    const double sr = rb->sampleRate;
    const int ch = (int) rb->numChannels;
    const auto nb = (int) rb->lengthInSamples;
    const int padS = (int) std::lround (pad * sr), s0 = (int) std::lround (fileStart * sr), n = (int) std::lround (len * sr);
    if (n <= 0)
        throw std::runtime_error ("afo_audio: la toma está vacía");
    juce::AudioBuffer<float> buf (ch, std::max (padS + nb, s0 + n));
    buf.clear();
    rb->read (&buf, padS, nb, 0, true, true);
    // La grabación, en la frecuencia del archivo de antes
    const double ratio = rr->sampleRate / sr;
    const int nr = (int) std::lround (n * ratio) + 8;
    juce::AudioBuffer<float> raw ((int) rr->numChannels, nr);
    raw.clear();
    rr->read (&raw, 0, nr, (juce::int64) std::lround (recOffset * rr->sampleRate), true, true);
    juce::AudioBuffer<float> rs (raw.getNumChannels(), n);
    for (int c = 0; c < raw.getNumChannels(); ++c)
    {
        if (std::abs (ratio - 1.0) < 1e-9)
            rs.copyFrom (c, 0, raw, c, 0, n);
        else
        {
            juce::LagrangeInterpolator li;
            li.process (ratio, raw.getReadPointer (c), rs.getWritePointer (c), n, nr, 0);
        }
    }
    const int f = std::max (1, std::min ((int) (0.01 * sr), n / 4));
    for (int c = 0; c < ch; ++c)
    {
        auto* d = buf.getWritePointer (c, s0);
        auto* r = rs.getReadPointer (std::min (c, rs.getNumChannels() - 1));
        for (int i = 0; i < n; ++i)
        {
            const float w = i < f ? (float) i / (float) f : i >= n - f ? (float) (n - i) / (float) f : 1.0f;
            d[i] = d[i] * (1.0f - w) + r[i] * w;
        }
    }
    out.deleteFile();
    std::unique_ptr<juce::OutputStream> os (out.createOutputStream());
    juce::WavAudioFormat wav;
    std::unique_ptr<juce::AudioFormatWriter> w (os != nullptr ? wav.createWriterFor (os.get(), sr, (unsigned) ch, 24, {}, 0) : nullptr);
    if (w == nullptr)
        throw std::runtime_error ("afo_audio: no se puede escribir " + toStd (out.getFullPathName()));
    os.release();
    if (! w->writeFromAudioSampleBuffer (buf, 0, buf.getNumSamples()))
        throw std::runtime_error ("afo_audio: no se pudo escribir la toma");
    w.reset();
    // Clips: los de antes (desplazados si el archivo creció por delante) y que la grabación suene entera
    for (auto& c : cl)
        c.offset += pad;
    bool covered = false;
    for (auto& c : cl)
        if (c.start <= start + 1e-6 && start < c.start + c.length)
        {
            c.length = std::max (c.length, start + len - c.start);
            covered = true;
        }
    if (! covered)
    {
        ClipInfo c;
        c.start = start; c.length = len; c.offset = fileStart;
        cl.push_back (c);
    }
    return cl;
}

std::vector<TrackInfo> Engine::stopRecordingAll (bool discard)
{
    requireMessageThread();
    auto& edit = *impl->edit;
    auto& t = edit.getTransport();
    std::map<int, juce::File> recFile;         // el WAV que escribe cada pista (antes de parar: luego ya no se sabe)
    for (auto& [id, dev] : impl->armedSet)
        if (dev != nullptr)
            if (auto* inst = impl->instanceFor (dev))
                recFile[id] = inst->getRecordingFile (impl->slot (id).track->itemID);
    if (t.isRecording() || t.isPlaying())
        t.stop (discard, false);

    std::vector<TrackInfo> out;
    impl->takesOf.clear();
    for (auto& [id, dev] : impl->armedSet)
    {
        auto& slot = impl->slot (id);
        auto& before = impl->clipsBefore[id];
        // El clip de esta pasada: el que suena el archivo grabado (con punch, Tracktion también parte el clip
        // de antes y su trozo de después es «nuevo»; por eso no basta con «el más reciente»)
        te::WaveAudioClip* take = nullptr;
        const auto rf = recFile[id];
        for (auto* c : slot.track->getClips())
            if (std::find (before.begin(), before.end(), c->itemID) == before.end())
                if (auto* w = dynamic_cast<te::WaveAudioClip*> (c))
                {
                    const bool mine = rf != juce::File() && w->getOriginalFile() == rf;
                    const bool takeMine = take != nullptr && rf != juce::File() && take->getOriginalFile() == rf;
                    if (take == nullptr || (mine && ! takeMine)
                        || (mine == takeMine && w->getPosition().getStart() >= take->getPosition().getStart()))
                        take = w;
                }
        if (take == nullptr || discard)
        {
            out.push_back (slot.info);
            continue;
        }
        // Tomas: cada pasada del bucle es un archivo; suena la última
        std::vector<std::string> files;
        // Tracktion parte la grabación de un bucle en el archivo original (1.ª vuelta) y «<nombre>_take_N»
        // (las siguientes); el árbol de tomas guarda rutas relativas a un Edit sin carpeta, así que se
        // buscan por su nombre, que es único para esta grabación.
        const auto orig = take->getOriginalFile();
        files.push_back (toStd (orig.getFullPathName()));
        std::vector<std::pair<int, juce::File>> more;
        for (auto& f : orig.getParentDirectory().findChildFiles (juce::File::findFiles, false, orig.getFileNameWithoutExtension() + "_take_*" + orig.getFileExtension()))
        {
            const int n = f.getFileNameWithoutExtension().fromLastOccurrenceOf ("_take_", false, false).getIntValue();
            if (n > 1)
                more.emplace_back (n, f);
        }
        std::sort (more.begin(), more.end(), [] (auto& x, auto& y) { return x.first < y.first; });
        for (auto& [n, f] : more)
            files.push_back (toStd (f.getFullPathName()));
        const auto pos = take->getPosition();
        const double start = pos.getStart().inSeconds(), len = pos.getLength().inSeconds(), off = pos.offset.inSeconds();
        take->clearTakes();
        // Cada pasada es una toma entera de la pista (un archivo, como las tomas de F4): sobre el audio de
        // antes si lo había, para que fuera del tramo siga sonando lo mismo (punch); si no, la grabación sola
        std::vector<std::string> takes;
        std::vector<ClipInfo> cl;
        auto base = impl->baseOf.find (id);
        for (auto& p : files)
        {
            if (base != impl->baseOf.end())
            {
                const auto src = toFile (p);
                const auto dst = src.getSiblingFile (src.getFileNameWithoutExtension() + "_toma.wav");
                cl = composeTake (toFile (base->second.first), base->second.second, src, off, start, len, dst);
                takes.push_back (toStd (dst.getFullPathName()));
            }
            else
            {
                ClipInfo c;
                c.start = start; c.length = len; c.offset = off;
                cl = { c };
                takes.push_back (p);
            }
        }
        impl->takesOf[id] = takes;
        for (auto* c : juce::Array<te::Clip*> (slot.track->getClips()))  // lo que Tracktion dejó (clip partido, tomas) sale: suena la última toma
            c->removeFromParent();
        te::AudioFile af (*impl->engine, toFile (takes.back()));
        slot.info.sourcePath = takes.back();
        slot.info.sampleRate = af.getSampleRate();
        slot.info.numChannels = af.getNumChannels();
        setClips (id, cl);
        out.push_back (slot.info);
    }
    impl->clipsBefore.clear();
    impl->baseOf.clear();
    return out;
}

std::vector<std::string> Engine::lastTakes (int trackId) const
{
    auto it = impl->takesOf.find (trackId);
    return it == impl->takesOf.end() ? std::vector<std::string>{} : it->second;
}

RecordState Engine::recordState()
{
    RecordState s;
    auto& t = impl->edit->getTransport();
    s.recording = t.isRecording();
    s.armedTrack = impl->armedTrack;
    s.monitor = impl->monitor;
    if (impl->armedMidi != nullptr)
        s.input = "MIDI";
    if (impl->armedInput != nullptr)
    {
        s.input = toStd (impl->armedInput->getName());
        s.inputDb = juce::jmax (impl->inputClient.getAndClearAudioLevel (0).dB, impl->inputClient.getAndClearAudioLevel (1).dB);
        if (s.recording && impl->armedTrack != 0)
            if (auto* inst = impl->instanceFor (impl->armedInput))
                s.file = toStd (inst->getRecordingFile (impl->slot (impl->armedTrack).track->itemID).getFullPathName());
    }
    if (s.recording)
        s.seconds = juce::jmax (0.0, t.getPosition().inSeconds() - impl->recordStart);
    return s;
}

//==============================================================================
// Efectos nativos
std::vector<EffectTypeInfo> Engine::effectCatalog()
{
    std::vector<EffectTypeInfo> r;
    for (auto& t : fx::fxTypes())
    {
        auto& d = t.desc();
        EffectTypeInfo e { d.key, d.af, d.name, d.family, d.summary, {}, {} };
        for (auto& p : d.params)
        {
            EffectParamInfo pi;
            pi.id = p.id; pi.name = p.name; pi.unit = p.unit; pi.help = p.help;
            pi.min = p.min; pi.max = p.max; pi.def = p.def; pi.centre = p.centre;
            if (p.choices != nullptr)
                for (auto& c : juce::StringArray::fromTokens (juce::String::fromUTF8 (p.choices), "|", {}))
                    pi.choices.push_back (toStd (c));
            e.params.push_back (pi);
        }
        for (auto& m : juce::StringArray::fromTokens (juce::String::fromUTF8 (d.meters), "|", {}))
            if (m.isNotEmpty()) e.meters.push_back (toStd (m));
        r.push_back (e);
    }
    return r;
}

EffectInfo Engine::addEffect (int trackId, const std::string& key, int index)
{
    requireMessageThread();
    impl->unfrozen (trackId);
    auto* xml = fx::xmlTypeFor (key);
    if (xml == nullptr)
        throw std::invalid_argument ("afo_audio: efecto desconocido " + key);
    auto& list = impl->pluginList (trackId);
    auto plugin = impl->edit->getPluginCache().createNewPlugin (xml, {});
    auto* f = dynamic_cast<fx::FxBase*> (plugin.get());
    if (f == nullptr)
        throw std::runtime_error ("afo_audio: no se pudo crear el efecto " + key);
    f->bpm = (float) tempo();
    auto c = impl->chain (trackId);
    int at = list.indexOf (impl->anchor (trackId));
    if (index >= 0 && index < (int) c.size())
        at = list.indexOf (c[(size_t) index]->plugin.get());
    list.insertPlugin (plugin, juce::jmax (0, at), nullptr);
    if (list.indexOf (plugin.get()) < 0)
        throw std::runtime_error ("afo_audio: Tracktion no aceptó el efecto " + key);
    Impl::FxSlot s { impl->nextFxId++, trackId, plugin, f };
    impl->fxSlots[s.id] = s;
    impl->relinkLabs (trackId);
    impl->edit->getTransport().ensureContextAllocated();
    return impl->describe (impl->fxSlots[s.id]);
}

bool Engine::removeEffect (int effectId)
{
    requireMessageThread();
    impl->unfrozenFx (effectId);
    auto it = impl->fxSlots.find (effectId);
    if (it == impl->fxSlots.end())
        return false;
    impl->closeEditor (it->second.plugin.get());
    const int trackId = it->second.trackId;
    if (auto* part = dynamic_cast<fx::FxLabPart*> (it->second.fx)) part->bus.store (nullptr);
    if (it->second.fx != nullptr) it->second.fx->clearModulations();
    it->second.plugin->deleteFromParent();
    impl->fxSlots.erase (it);
    impl->labAssigns.erase (std::remove_if (impl->labAssigns.begin(), impl->labAssigns.end(),
                                            [&] (auto& a) { return a.labId == effectId || a.a.effectId == effectId; }),
                            impl->labAssigns.end());
    impl->relinkLabs (trackId);
    return true;
}

bool Engine::moveEffect (int effectId, int newIndex)
{
    requireMessageThread();
    impl->unfrozenFx (effectId);
    auto& f = impl->fxSlot (effectId);
    auto c = impl->chain (f.trackId);
    const int from = (int) (std::find (c.begin(), c.end(), &f) - c.begin());
    newIndex = juce::jlimit (0, (int) c.size() - 1, newIndex);
    if (from == newIndex || from >= (int) c.size())
        return false;
    // Se mueve el nodo del plugin dentro del árbol de la pista; Tracktion reordena la cadena
    auto parent = f.plugin->state.getParent();
    parent.moveChild (parent.indexOf (f.plugin->state), parent.indexOf (c[(size_t) newIndex]->plugin->state), nullptr);
    impl->relinkLabs (f.trackId);
    return true;
}

bool Engine::setEffectParam (int effectId, const std::string& paramId, float value)
{
    requireMessageThread();
    impl->unfrozenFx (effectId);
    auto& f = impl->fxSlot (effectId);
    const bool ok = f.fx != nullptr && f.fx->setValue (juce::String::fromUTF8 (paramId.c_str()), value);
    if (ok) impl->relinkLabs (f.trackId);       // la latencia de un efecto puede depender de sus parámetros
    return ok;
}

void Engine::setEffectEnabled (int effectId, bool enabled)
{
    requireMessageThread();
    impl->unfrozenFx (effectId);
    auto& f = impl->fxSlot (effectId);
    f.plugin->setEnabled (enabled);
    impl->relinkLabs (f.trackId);
}

std::vector<EffectInfo> Engine::effects (int trackId) const
{
    std::vector<EffectInfo> r;
    for (auto* f : impl->chain (trackId))
        r.push_back (impl->describe (*f));
    return r;
}

std::string Engine::setSidechain (int effectId, int sourceTrackId)
{
    requireMessageThread();
    impl->unfrozenFx (effectId);
    auto& f = impl->fxSlot (effectId);
    auto& p = *f.plugin;
    if (sourceTrackId != 0)
    {
        if (! p.canSidechain())
            return "Este efecto no escucha otras pistas: la cadena lateral la tienen el compresor y la puerta";
        if (sourceTrackId == f.trackId)
            return "Elige otra pista: escucharse a sí misma es lo normal (sin cadena lateral)";
        auto it = impl->slots.find (sourceTrackId);
        if (it == impl->slots.end() || it->second->track == nullptr)
            return "Esa pista ya no existe";
    }
    while (p.getNumWires() > 0)                // los cables de antes fuera; luego los que pide Tracktion
        if (auto* w = p.getWire (0))
            p.breakConnection (w->sourceChannelIndex, w->destChannelIndex);
        else
            break;
    if (sourceTrackId == 0)
        p.setSidechainSourceID ({});
    else
    {
        p.setSidechainSourceID (impl->slots.at (sourceTrackId)->track->itemID);
        p.guessSidechainRouting();
    }
    impl->edit->restartPlayback();               // el grafo se rehace con la fuente nueva
    return {};
}

void Engine::setEffectFile (int effectId, const std::string& path)
{
    requireMessageThread();
    impl->unfrozenFx (effectId);
    auto& f = impl->fxSlot (effectId);
    if (f.fx == nullptr || f.fx->fileSeconds() <= 0.0)
        throw std::invalid_argument ("afo_audio: este efecto no usa archivos");
    if (path.empty())
    {
        f.fx->fileLoaded (nullptr);
        f.fx->filePath.clear();
        return;
    }
    std::unique_ptr<juce::AudioFormatReader> reader (impl->preview.formats.createReaderFor (toFile (path)));
    if (reader == nullptr || reader->lengthInSamples <= 1 || reader->sampleRate <= 0)
        throw std::runtime_error ("afo_audio: no se pudo leer el archivo " + path);
    const int n = (int) juce::jmin<juce::int64> (reader->lengthInSamples, (juce::int64) (f.fx->fileSeconds() * reader->sampleRate));
    juce::AudioBuffer<float> buf (2, n);
    reader->read (&buf, 0, n, 0, true, true);               // un archivo mono llega a los dos canales
    auto a = std::make_shared<fx::FxAudio>();
    a->sampleRate = reader->sampleRate;
    a->l.assign (buf.getReadPointer (0), buf.getReadPointer (0) + n);
    a->r.assign (buf.getReadPointer (1), buf.getReadPointer (1) + n);
    if (reader->numChannels < 2) a->r = a->l;
    f.fx->fileLoaded (std::move (a));
    f.fx->filePath = path;
}

void Engine::setEffectLearned (int effectId, const std::vector<float>& values)
{
    requireMessageThread();
    auto& f = impl->fxSlot (effectId);
    if (f.fx != nullptr) f.fx->setLearned (values);
}

float Engine::sidechainPeakDb (int effectId)
{
    requireMessageThread();
    auto& f = impl->fxSlot (effectId);
    return f.fx != nullptr ? f.fx->readKeyPeak() : -100.0f;
}

EffectInfo Engine::effectInfo (int effectId) const
{
    auto it = impl->fxSlots.find (effectId);
    if (it == impl->fxSlots.end())
        throw std::out_of_range ("afo_audio: efecto inexistente " + std::to_string (effectId));
    return impl->describe (it->second);
}

bool Engine::setEffectAutomation (int effectId, const std::string& paramId, const std::vector<std::pair<double, float>>& points)
{
    requireMessageThread();
    impl->unfrozenFx (effectId);
    auto& f = impl->fxSlot (effectId);
    auto* ap = f.fx != nullptr ? f.fx->parameter (juce::String::fromUTF8 (paramId.c_str())) : nullptr;
    if (ap == nullptr)
        return false;
    const auto range = ap->getValueRange();
    auto& curve = ap->getCurve();
    curve.clear();
    for (auto& [t, v] : points)
        curve.addPoint (te::TimePosition::fromSeconds (std::max (0.0, t)), range.clipValue (v), 0.0f);
    // Tracktion recalcula la curva con un temporizador de 10 ms: se fuerza ya para que el
    // siguiente render o bloque de reproducción use la curva nueva
    ap->updateStream();
    if (points.empty())                         // sin curva: vuelve a su valor fijo
        ap->setParameter (f.fx->storedValue (juce::String::fromUTF8 (paramId.c_str())), juce::sendNotification);
    else
        ap->updateToFollowCurve (impl->edit->getTransport().getPosition());
    return true;
}

std::vector<std::pair<double, float>> Engine::effectAutomation (int effectId, const std::string& paramId) const
{
    std::vector<std::pair<double, float>> r;
    auto it = impl->fxSlots.find (effectId);
    if (it == impl->fxSlots.end())
        throw std::out_of_range ("afo_audio: efecto inexistente " + std::to_string (effectId));
    if (auto* ap = it->second.fx != nullptr ? it->second.fx->parameter (juce::String::fromUTF8 (paramId.c_str())) : nullptr)
    {
        auto& curve = ap->getCurve();
        for (int i = 0; i < curve.getNumPoints(); ++i)
            r.emplace_back (curve.getPointTime (i).inSeconds(), curve.getPointValue (i));
    }
    return r;
}

std::vector<float> Engine::effectMeters (int effectId)
{
    auto& f = impl->fxSlot (effectId);
    return f.fx != nullptr ? f.fx->readMeters() : std::vector<float>();
}
std::vector<float> Engine::effectSpectrum (int effectId, int bands)
{
    auto& f = impl->fxSlot (effectId);
    return f.fx != nullptr ? f.fx->spectrum (bands) : std::vector<float>();
}

//==============================================================================
// FX Lab (AF-62)
bool Engine::setEffectMacro (int labId, int macro, int effectId, const std::string& paramId, float amount)
{
    requireMessageThread();
    impl->unfrozenFx (labId);
    auto& lab = impl->fxSlot (labId);
    auto& tgt = impl->fxSlot (effectId);
    if (dynamic_cast<fx::FxLabFx*> (lab.fx) == nullptr || tgt.fx == nullptr || dynamic_cast<fx::FxLabPart*> (tgt.fx) != nullptr
        || tgt.trackId != lab.trackId || macro < 1 || macro > 4
        || tgt.fx->parameter (juce::String::fromUTF8 (paramId.c_str())) == nullptr)
        return false;
    auto& v = impl->labAssigns;
    v.erase (std::remove_if (v.begin(), v.end(), [&] (auto& a) { return a.a.effectId == effectId && a.a.paramId == paramId; }), v.end());
    if (amount != 0.0f)
        v.push_back ({ labId, { effectId, paramId, macro, juce::jlimit (-1.0f, 1.0f, amount) } });
    impl->relinkLabs (lab.trackId);
    return true;
}

std::vector<MacroAssign> Engine::effectMacros (int labId) const
{
    std::vector<MacroAssign> r;
    for (auto& a : impl->labAssigns)
        if (a.labId == labId) r.push_back (a.a);
    return r;
}

FxLabInfo Engine::fxLabInfo (int labId) const
{
    FxLabInfo r;
    auto it = impl->fxSlots.find (labId);
    if (it == impl->fxSlots.end() || dynamic_cast<fx::FxLabFx*> (it->second.fx) == nullptr)
        throw std::out_of_range ("afo_audio: no es un FX Lab " + std::to_string (labId));
    auto c = impl->chain (it->second.trackId);
    size_t i = 0;
    while (i < c.size() && c[i]->id != labId) ++i;
    int stage = 0;
    for (size_t j = i + 1; j < c.size(); ++j)
    {
        auto* f = c[j]->fx;
        if (dynamic_cast<fx::FxLabFx*> (f) != nullptr) break;
        if (dynamic_cast<fx::FxLabSplitFx*> (f) != nullptr) { if (stage != 0) break; stage = 1; r.splitId = c[j]->id; continue; }
        if (dynamic_cast<fx::FxLabEndFx*> (f) != nullptr) { if (stage == 1) r.endId = c[j]->id; break; }
        (stage == 0 ? r.branchA : r.branchB).push_back (c[j]->id);
    }
    auto b = impl->labBuses.find (labId);
    r.linked = b != impl->labBuses.end() && b->second->linked.load();
    const double sr = impl->engine->getDeviceManager().getSampleRate() > 0 ? impl->engine->getDeviceManager().getSampleRate() : 48000.0;
    if (r.linked) { r.latencyA = b->second->latA.load() / sr; r.latencyB = b->second->latB.load() / sr; }
    return r;
}

Engine::ChainScope Engine::chainScope (int trackId, int bands)
{
    ChainScope r;
    std::vector<fx::FxBase*> on;
    for (auto* f : impl->chain (trackId))
        if (f->plugin->isEnabled() && f->fx != nullptr) on.push_back (f->fx);
    r.active = (int) on.size();
    if (on.empty())
        return r;
    r.pre = on.front()->spectrum (bands, 0.0f, 0.6f, true);
    r.post = on.back()->spectrum (bands, 0.0f, 0.6f, false);
    r.preDb = on.front()->scopeRmsDb (true);
    r.postDb = on.back()->scopeRmsDb (false);
    return r;
}

void Engine::pumpMessages (int milliseconds)
{
   #if JUCE_MODAL_LOOPS_PERMITTED
    if (auto* mm = juce::MessageManager::getInstanceWithoutCreating())
        mm->runDispatchLoopUntil (juce::jmax (0, milliseconds));
   #else
    juce::ignoreUnused (milliseconds);
   #endif
}

//==============================================================================
std::string version()     { return AFO_VERSION; }
std::string juceVersion() { return toStd (juce::SystemStats::getJUCEVersion()); }

bool writeTestTone (const std::string& path, double frequency, double seconds, double sampleRate, float amplitudeDb)
{
    auto file = toFile (path);
    file.getParentDirectory().createDirectory();
    file.deleteFile();

    const int numSamples = (int) std::round (seconds * sampleRate);
    juce::AudioBuffer<float> buf (2, numSamples);
    const float amp = juce::Decibels::decibelsToGain (amplitudeDb);
    const int fade = juce::jmin (numSamples / 4, (int) (0.01 * sampleRate));   // 10 ms sin clics
    for (int i = 0; i < numSamples; ++i)
    {
        float env = 1.0f;
        if (i < fade) env = (float) i / (float) fade;
        else if (i > numSamples - fade) env = (float) (numSamples - i) / (float) fade;
        const float v = amp * env * (float) std::sin (juce::MathConstants<double>::twoPi * frequency * i / sampleRate);
        buf.setSample (0, i, v);
        buf.setSample (1, i, v);
    }

    juce::WavAudioFormat wav;
    auto os = file.createOutputStream();
    if (os == nullptr)
        return false;
    std::unique_ptr<juce::AudioFormatWriter> writer (wav.createWriterFor (os.get(), sampleRate, 2, 24, {}, 0));
    if (writer == nullptr)
        return false;
    os.release();   // el writer es ahora el dueño del stream
    return writer->writeFromAudioSampleBuffer (buf, 0, numSamples);
}

AlignReport alignVoiceFiles (const std::string& guidePath, double guideStart, const std::string& dubPath, double dubStart,
                             const std::string& outPath, float strength, float maxShiftMs)
{
    AlignReport rep;
    juce::AudioFormatManager fm;
    fm.registerBasicFormats();
    std::unique_ptr<juce::AudioFormatReader> gr (fm.createReaderFor (toFile (guidePath)));
    std::unique_ptr<juce::AudioFormatReader> dr (fm.createReaderFor (toFile (dubPath)));
    if (gr == nullptr || gr->lengthInSamples <= 0) { rep.error = "No se puede leer la voz guía"; return rep; }
    if (dr == nullptr || dr->lengthInSamples <= 0) { rep.error = "No se puede leer la toma"; return rep; }
    if (dr->lengthInSamples > (juce::int64) (dr->sampleRate * 1200.0)) { rep.error = "La toma pasa de 20 minutos"; return rep; }
    const double sr = dr->sampleRate, gsr = gr->sampleRate;
    const int dch = (int) juce::jlimit (1u, 2u, dr->numChannels);
    const int len = (int) dr->lengthInSamples;
    juce::AudioBuffer<float> db (dch, len);
    dr->read (&db, 0, len, 0, true, dch > 1);
    std::vector<std::vector<float>> dub ((size_t) dch, std::vector<float> ((size_t) len));
    for (int c = 0; c < dch; ++c) std::copy (db.getReadPointer (c), db.getReadPointer (c) + len, dub[(size_t) c].begin());

    // La guía, en mono, llevada al tiempo de la toma: muestra n de la toma = segundo dubStart + n/sr
    const int glen = (int) juce::jmin (gr->lengthInSamples, (juce::int64) (gsr * 1300.0));
    juce::AudioBuffer<float> gb ((int) juce::jlimit (1u, 2u, gr->numChannels), glen);
    gr->read (&gb, 0, glen, 0, true, gb.getNumChannels() > 1);
    std::vector<float> g ((size_t) glen, 0.0f);
    for (int c = 0; c < gb.getNumChannels(); ++c)
        for (int i = 0; i < glen; ++i) g[(size_t) i] += gb.getSample (c, i) / (float) gb.getNumChannels();
    std::vector<float> guide ((size_t) len, 0.0f);
    bool overlap = false;
    for (int n = 0; n < len; ++n)
    {
        const double pos = (dubStart - guideStart + n / sr) * gsr;
        const auto i = (long long) std::floor (pos);
        if (i < 0 || i + 1 >= glen) continue;
        const double a = pos - (double) i;
        guide[(size_t) n] = (float) ((1.0 - a) * g[(size_t) i] + a * g[(size_t) i + 1]);
        overlap = true;
    }
    if (! overlap) { rep.error = "La voz guía y la toma no coinciden en el tiempo"; return rep; }

    std::vector<std::vector<float>> out;
    const auto st = fx::alignTake (guide, dub, sr, juce::jlimit (0.0f, 1.0f, strength), juce::jlimit (10.0f, 500.0f, maxShiftMs), out);
    juce::AudioBuffer<float> ob (dch, len);
    for (int c = 0; c < dch; ++c) std::copy (out[(size_t) c].begin(), out[(size_t) c].end(), ob.getWritePointer (c));

    auto dst = toFile (outPath);
    dst.deleteFile();
    auto os = std::make_unique<juce::FileOutputStream> (dst);
    if (! os->openedOk()) { rep.error = "No se puede escribir " + outPath; return rep; }
    juce::WavAudioFormat wav;
    std::unique_ptr<juce::AudioFormatWriter> writer (wav.createWriterFor (os.get(), sr, (unsigned) dch, 32, {}, 0));
    if (writer == nullptr) { rep.error = "No se puede escribir el WAV"; return rep; }
    os.release();
    if (! writer->writeFromAudioSampleBuffer (ob, 0, len)) { rep.error = "No se pudo escribir el WAV"; return rep; }
    rep.ok = true; rep.meanShiftMs = st.meanShiftMs; rep.maxShiftMs = st.maxShiftMs; rep.seconds = len / sr;
    return rep;
}

namespace
{
    // Lee un archivo de audio entero (1–2 canales); "" si va bien
    std::string readAudio (const std::string& path, std::vector<std::vector<float>>& ch, double& sr, double maxSeconds = 1200.0)
    {
        juce::AudioFormatManager fm;
        fm.registerBasicFormats();
        std::unique_ptr<juce::AudioFormatReader> r (fm.createReaderFor (toFile (path)));
        if (r == nullptr || r->lengthInSamples <= 0) return "No se puede leer " + toFile (path).getFileName().toStdString();
        if (r->lengthInSamples > (juce::int64) (r->sampleRate * maxSeconds)) return "El audio pasa de 20 minutos";
        sr = r->sampleRate;
        const int n = (int) r->lengthInSamples, c = (int) juce::jlimit (1u, 2u, r->numChannels);
        juce::AudioBuffer<float> b (c, n);
        r->read (&b, 0, n, 0, true, c > 1);
        ch.assign ((size_t) c, std::vector<float> ((size_t) n));
        for (int k = 0; k < c; ++k) std::copy (b.getReadPointer (k), b.getReadPointer (k) + n, ch[(size_t) k].begin());
        return {};
    }

    std::string writeFloatWav (const std::string& path, const std::vector<std::vector<float>>& ch, double sr)
    {
        const int c = (int) ch.size(), n = c ? (int) ch[0].size() : 0;
        juce::AudioBuffer<float> b (juce::jmax (1, c), n);
        for (int k = 0; k < c; ++k) std::copy (ch[(size_t) k].begin(), ch[(size_t) k].end(), b.getWritePointer (k));
        auto dst = toFile (path);
        dst.deleteFile();
        auto os = std::make_unique<juce::FileOutputStream> (dst);
        if (! os->openedOk()) return "No se puede escribir " + path;
        juce::WavAudioFormat wav;
        std::unique_ptr<juce::AudioFormatWriter> w (wav.createWriterFor (os.get(), sr, (unsigned) juce::jmax (1, c), 32, {}, 0));
        if (w == nullptr) return "No se puede escribir el WAV";
        os.release();
        return w->writeFromAudioSampleBuffer (b, 0, n) ? std::string() : std::string ("No se pudo escribir el WAV");
    }

    std::vector<float> monoOf (const std::vector<std::vector<float>>& ch)
    {
        std::vector<float> m (ch.empty() ? 0 : ch[0].size(), 0.0f);
        for (auto& c : ch)
            for (size_t i = 0; i < m.size(); ++i) m[i] += c[i] / (float) ch.size();
        return m;
    }
}

PitchAnalysis analyzePitchFile (const std::string& path)
{
    PitchAnalysis a;
    std::vector<std::vector<float>> ch; double sr = 0.0;
    a.error = readAudio (path, ch, sr);
    if (! a.error.empty()) return a;
    const auto pc = fx::analyzePitch (monoOf (ch), sr);
    a.hop = pc.hop; a.curve = pc.midi; a.seconds = ch[0].size() / sr;
    for (const auto& n : fx::segmentNotes (pc)) a.notes.push_back ({ n.start, n.end, n.midi, 0.0f, 0.0f });
    a.ok = true;
    return a;
}

std::string pitchEditFile (const std::string& path, const std::string& outPath, const std::vector<PitchNoteInfo>& notes)
{
    std::vector<std::vector<float>> ch; double sr = 0.0;
    auto err = readAudio (path, ch, sr);
    if (! err.empty()) return err;
    const auto pc = fx::analyzePitch (monoOf (ch), sr);
    std::vector<fx::PitchNote> edits;
    for (const auto& n : notes)
        edits.push_back ({ n.start, n.end, n.midi, juce::jlimit (-24.0f, 24.0f, n.shift), juce::jlimit (0.0f, 1.0f, n.flatten) });
    std::vector<std::vector<float>> out;
    fx::applyPitchEdits (ch, sr, pc, edits, out);
    return writeFloatWav (outPath, out, sr);
}

std::pair<float, float> measureFile (const std::string& path)
{
    juce::AudioFormatManager fm;
    fm.registerBasicFormats();
    std::unique_ptr<juce::AudioFormatReader> reader (fm.createReaderFor (toFile (path)));
    if (reader == nullptr || reader->lengthInSamples <= 0)
        throw std::runtime_error ("afo_audio: no se puede leer " + path);

    const int chans = (int) reader->numChannels;
    const int block = 65536;
    juce::AudioBuffer<float> buf (chans, block);
    double sumSq = 0.0; float peak = 0.0f; juce::int64 count = 0;
    for (juce::int64 pos = 0; pos < reader->lengthInSamples; pos += block)
    {
        const int n = (int) juce::jmin ((juce::int64) block, reader->lengthInSamples - pos);
        reader->read (&buf, 0, n, pos, true, true);
        for (int c = 0; c < chans; ++c)
        {
            auto* d = buf.getReadPointer (c);
            for (int i = 0; i < n; ++i) { peak = juce::jmax (peak, std::abs (d[i])); sumSq += (double) d[i] * d[i]; }
        }
        count += (juce::int64) n * chans;
    }
    const float rms = count > 0 ? (float) std::sqrt (sumSq / (double) count) : 0.0f;
    return { juce::Decibels::gainToDecibels (peak, -100.0f), juce::Decibels::gainToDecibels (rms, -100.0f) };
}

} // namespace afo
