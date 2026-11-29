#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <juce_audio_utils/juce_audio_utils.h>
#include <juce_dsp/juce_dsp.h>
#include <atomic>
#include <cmath>
#include <numeric>
#include <vector>
#include <fstream>
#include <cstring>
#include <cstdint>
namespace py = pybind11;
constexpr double pi = 3.14159265358979323846;

py::dict analyze(const std::vector<float>& x, double rate) {
    if (rate < 8000 || rate > 192000 || x.size() < 64 || x.size() > 32768)
        throw std::invalid_argument("Ventana o frecuencia de muestreo fuera de rango");
    for(auto v:x) if(!std::isfinite(v)) throw std::invalid_argument("Audio no finito");
    py::gil_scoped_release release;
    double mean=std::accumulate(x.begin(),x.end(),0.0)/x.size(), sum=0, peak=0;
    std::vector<double> s(x.size());
    for(size_t i=0;i<x.size();++i){s[i]=x[i]-mean;sum+=s[i]*s[i];peak=std::max(peak,std::abs(double(x[i])));}
    double rms=std::sqrt(sum/x.size()), hz=0, confidence=0;
    int maxLag=std::min(int(x.size()/2)-1,int(rate/55)), minLag=std::max(2,int(rate/1200));
    std::vector<double> diff(maxLag+1,1); double running=0;
    if(rms>.002){
        for(int lag=1;lag<=maxLag;++lag){double d=0;for(size_t i=0;i<x.size()-maxLag;++i){double v=s[i]-s[i+lag];d+=v*v;}running+=d;diff[lag]=running>1e-20?d*lag/running:1;}
        for(int lag=minLag;lag<maxLag-1;++lag) if(diff[lag]<.15){
            while(lag<maxLag-1 && diff[lag+1]<diff[lag])++lag;
            double den=diff[lag-1]-2*diff[lag]+diff[lag+1];
            double offset=std::abs(den)>1e-15?.5*(diff[lag-1]-diff[lag+1])/den:0;
            hz=rate/(lag+offset);confidence=1-diff[lag];break;
        }
    }
    int order=0;while((1<<order)<int(x.size()))++order;
    juce::dsp::FFT fft(order); int n=1<<order; std::vector<float> spectrum(2*n,0);
    for(size_t i=0;i<x.size();++i)spectrum[i]=float(s[i]*(.5-.5*std::cos(2*pi*i/(x.size()-1))));
    fft.performFrequencyOnlyForwardTransform(spectrum.data());
    std::vector<double> bands;for(int b=0;b<64;++b){int lo=b*(n/2)/64,hi=(b+1)*(n/2)/64;double power=0;for(int k=lo;k<hi;++k)power+=spectrum[k]*spectrum[k];bands.push_back(10*std::log10(power/(n*n)+1e-12));}
    py::gil_scoped_acquire acquire;
    py::dict d;d["hz"]=hz;d["midi"]=hz>0?69+12*std::log2(hz/440):-1;
    d["confidence"]=confidence;d["rms"]=rms;d["db"]=20*std::log10(rms+1e-12);d["peak"]=peak;d["spectrum"]=bands;return d;
}

class Audio : public juce::AudioIODeviceCallback {
    juce::ScopedJuceInitialiser_GUI gui;
    juce::AudioDeviceManager manager;
    static constexpr unsigned capacity=1<<19;
    std::vector<float> ring=std::vector<float>(capacity), take;
    std::atomic<unsigned> readIndex{0},writeIndex{0},lost{0};
    std::atomic<int> channel{0}; std::atomic<double> toneHz{0};
    double sampleRate=48000,phase=0,amplitude=0; bool recording=false;
public:
    Audio(){manager.initialise(0,2,nullptr,false);manager.addAudioCallback(this);}
    ~Audio(){manager.removeAudioCallback(this);manager.closeAudioDevice();}
    py::list devices(){py::list result;for(auto* type:manager.getAvailableDeviceTypes()){
        type->scanForDevices();py::dict d;d["driver"]=type->getTypeName().toStdString();std::vector<std::string> ins,outs;for(auto s:type->getDeviceNames(true))ins.push_back(s.toStdString());for(auto s:type->getDeviceNames(false))outs.push_back(s.toStdString());d["inputs"]=ins;d["outputs"]=outs;result.append(d);}return result;}
    std::string open(std::string driver,std::string input,std::string output,int ch){
        if(ch<0 || ch>=64)throw std::invalid_argument("Canal de entrada fuera de rango");
        toneHz=0;manager.closeAudioDevice();manager.setCurrentAudioDeviceType(driver,false);
        juce::AudioDeviceManager::AudioDeviceSetup setup;setup.inputDeviceName=input;setup.outputDeviceName=output;
        // The manager starts output-only. Defaults would inherit zero inputs,
        // even after the user selects an ASIO microphone: request them explicitly.
        setup.useDefaultInputChannels=false;
        if(!input.empty())setup.inputChannels.setRange(0,ch+1,true);
        setup.useDefaultOutputChannels=true;setup.sampleRate=48000;setup.bufferSize=512;
        channel=ch;readIndex=0;writeIndex=0;lost=0;
        auto error=manager.setAudioDeviceSetup(setup,true).toStdString();
        if(error.empty() && !input.empty()){
            auto* device=manager.getCurrentAudioDevice();
            if(!device || device->getActiveInputChannels().countNumberOfSetBits()<=ch)
                return "El controlador abrió la salida pero no ofrece el canal de entrada solicitado";
        }
        return error;
    }
    py::dict info(){py::dict d;auto* dev=manager.getCurrentAudioDevice();d["open"]=dev!=nullptr;d["rate"]=sampleRate;d["lost"]=lost.load();
        if(dev){d["name"]=dev->getName().toStdString();d["buffer"]=dev->getCurrentBufferSizeSamples();d["inputs"]=dev->getActiveInputChannels().countNumberOfSetBits();d["latency_samples"]=dev->getInputLatencyInSamples();}return d;}
    void audioDeviceAboutToStart(juce::AudioIODevice* d) override {sampleRate=d->getCurrentSampleRate();phase=0;amplitude=0;}
    void audioDeviceStopped() override {}
    void audioDeviceIOCallbackWithContext(const float*const* in,int ni,float*const* out,int no,int count,const juce::AudioIODeviceCallbackContext&) override {
        unsigned w=writeIndex.load(std::memory_order_relaxed),r=readIndex.load(std::memory_order_acquire);
        const int ch=channel.load();const double hz=toneHz.load();
        for(int i=0;i<count;++i){
            if(ch>=0&&ch<ni&&in[ch]){if(w-r<capacity)ring[(w++)&(capacity-1)]=in[ch][i];else ++lost;}
            amplitude+=((hz>0?.12:0)-amplitude)*.004;
            float v=float(std::sin(phase)*amplitude);phase+=2*pi*(hz>0?hz:440)/sampleRate;if(phase>2*pi)phase-=2*pi;
            for(int c=0;c<no;++c)if(out[c])out[c][i]=v;
        }writeIndex.store(w,std::memory_order_release);
    }
    std::vector<float> poll(){unsigned r=readIndex.load(),w=writeIndex.load(std::memory_order_acquire);std::vector<float> x; x.reserve(w-r);while(r!=w)x.push_back(ring[(r++)&(capacity-1)]);readIndex.store(r,std::memory_order_release);
        if(recording){if(take.size()+x.size()>size_t(sampleRate*600))throw std::runtime_error("Límite de grabación: 10 minutos");take.insert(take.end(),x.begin(),x.end());}return x;}
    void tone(int midi){if(midi < -1 || midi>127)throw std::invalid_argument("Nota MIDI inválida");toneHz=midi<0?0:440*std::pow(2.0,(midi-69)/12.0);}
    void begin(){take.clear();recording=true;}
    void save(std::string path){recording=false;if(take.empty())throw std::runtime_error("Sin audio capturado");writeWav(path,take,sampleRate);}
    static void writeWav(const std::string& path,const std::vector<float>& x,double rate){juce::File f=juce::File::createFileWithoutCheckingPath(path);if(f.existsAsFile())throw std::runtime_error("El archivo ya existe");auto stream=f.createOutputStream();if(!stream)throw std::runtime_error("No se puede escribir WAV");juce::WavAudioFormat wav;
        auto* writer=wav.createWriterFor(stream.get(),rate,1,24,{},0);if(!writer)throw std::runtime_error("No se pudo crear WAV");stream.release();std::unique_ptr<juce::AudioFormatWriter> owner(writer);const float* data=x.data();if(!writer->writeFromFloatArrays(&data,1,int(x.size())))throw std::runtime_error("Error escribiendo WAV");}
};
struct DoubleWave {std::vector<float> mono;double rate=0;int channels=0;};
DoubleWave readDoubleWave(const std::string& path){
    // JUCE's WAV reader does not decode IEEE float64. Keep decoding native and
    // preserve the original, including stereo files with opposite polarity.
    std::ifstream stream(juce::File::createFileWithoutCheckingPath(path).getFullPathName().toWideCharPointer(),std::ios::binary);
    if(!stream)throw std::runtime_error("No se puede abrir el audio");
    stream.seekg(0,std::ios::end);auto fileSize=std::uint64_t(stream.tellg());stream.seekg(0);
    char header[12];stream.read(header,12);
    if(!stream || std::memcmp(header,"RIFF",4) || std::memcmp(header+8,"WAVE",4))throw std::runtime_error("Formato de audio no admitido");
    std::uint64_t dataOffset=0,dataBytes=0;unsigned rate=0,channels=0,bits=0,align=0,tag=0;
    auto u16=[](const unsigned char*p){return unsigned(p[0])|(unsigned(p[1])<<8);};
    auto u32=[](const unsigned char*p){return unsigned(p[0])|(unsigned(p[1])<<8)|(unsigned(p[2])<<16)|(unsigned(p[3])<<24);};
    for(std::uint64_t offset=12;offset+8<=fileSize;){
        unsigned char chunk[8];stream.seekg(offset);stream.read(reinterpret_cast<char*>(chunk),8);if(!stream)break;
        std::uint64_t size=u32(chunk+4);if(size>fileSize-offset-8)throw std::runtime_error("WAV truncado");
        if(!std::memcmp(chunk,"fmt ",4)){
            if(size<16 || size>65536)throw std::runtime_error("Cabecera WAV inválida");
            std::vector<unsigned char>fmt(size);stream.read(reinterpret_cast<char*>(fmt.data()),size);
            tag=u16(fmt.data());channels=u16(fmt.data()+2);rate=u32(fmt.data()+4);align=u16(fmt.data()+12);bits=u16(fmt.data()+14);
            if(tag==65534 && size>=40){const unsigned char guid[16]={3,0,0,0,0,0,16,0,128,0,0,170,0,56,155,113};if(!std::memcmp(fmt.data()+24,guid,16))tag=3;}
        }else if(!std::memcmp(chunk,"data",4)){dataOffset=offset+8;dataBytes=size;}
        offset+=8+size+(size&1);
    }
    if(tag!=3 || bits!=64 || !channels || channels>64 || align!=channels*8 || rate<8000 || rate>192000 || !dataOffset || dataBytes%align)
        throw std::runtime_error("Formato WAV no admitido; usa PCM o float de 32/64 bits");
    auto frames=dataBytes/align;if(frames>std::uint64_t(rate)*600)throw std::runtime_error("Máximo 10 minutos por análisis");
    // Bound the read buffer and accumulate channel energy; don't sum stereo.
    std::vector<double> energy(channels,0);std::vector<float> selected;selected.resize(frames);
    std::vector<double> block(4096*channels);
    for(int pass=0;pass<2;++pass){stream.clear();stream.seekg(dataOffset);unsigned best=unsigned(std::max_element(energy.begin(),energy.end())-energy.begin());
        for(std::uint64_t p=0;p<frames;){auto count=std::min<std::uint64_t>(4096,frames-p);stream.read(reinterpret_cast<char*>(block.data()),count*align);if(!stream)throw std::runtime_error("WAV truncado");
            for(std::uint64_t i=0;i<count;++i)for(unsigned c=0;c<channels;++c){double v=block[i*channels+c];if(!std::isfinite(v))throw std::runtime_error("Audio no finito");if(pass==0)energy[c]+=v*v;else if(c==best)selected[p+i]=float(v);}
            p+=count;
        }
    }
    return {std::move(selected),double(rate),int(channels)};
}
py::dict analyzeFile(std::string path){juce::AudioFormatManager fm;fm.registerBasicFormats();std::unique_ptr<juce::AudioFormatReader> reader(fm.createReaderFor(juce::File::createFileWithoutCheckingPath(path)));
    if(!reader){auto wave=readDoubleWave(path);int window=int(wave.rate*.08),hop=int(wave.rate*.04);py::list frames;
        for(size_t p=0;p+window<=wave.mono.size();p+=hop){std::vector<float>x(wave.mono.begin()+p,wave.mono.begin()+p+window);auto d=analyze(x,wave.rate);d["time"]=p/wave.rate;frames.append(d);}
        py::dict result;result["rate"]=wave.rate;result["seconds"]=wave.mono.size()/wave.rate;result["frames"]=frames;result["channels"]=wave.channels;result["decoder"]="WAV IEEE float64";return result;}
    if(reader->lengthInSamples>reader->sampleRate*600)throw std::runtime_error("Máximo 10 minutos por análisis");
    int window=int(reader->sampleRate*.08),hop=int(reader->sampleRate*.04);juce::AudioBuffer<float> b(1,window);py::list frames;
    for(juce::int64 p=0;p+window<=reader->lengthInSamples;p+=hop){reader->read(&b,0,window,p,true,false);std::vector<float>x(b.getReadPointer(0),b.getReadPointer(0)+window);auto d=analyze(x,reader->sampleRate);d["time"]=p/reader->sampleRate;frames.append(d);}
    py::dict result;result["rate"]=reader->sampleRate;result["seconds"]=reader->lengthInSamples/reader->sampleRate;result["frames"]=frames;return result;
}
void render(std::string path,const std::vector<int>& notes,double bpm){if(notes.empty()||notes.size()>4096||bpm<40||bpm>220)throw std::invalid_argument("Secuencia inválida");std::vector<float>x;int count=int(48000*60/bpm);for(int midi:notes){if(midi<0||midi>127)throw std::invalid_argument("Nota inválida");double hz=440*std::pow(2.,(midi-69)/12.);for(int i=0;i<count;++i){double env=std::min({1.,i/480.,(count-i)/480.});x.push_back(float(.12*env*std::sin(2*pi*hz*i/48000)));}}Audio::writeWav(path,x,48000);}
PYBIND11_MODULE(cantoria_native,m){m.def("analyze",&analyze);m.def("analyze_file",&analyzeFile);m.def("render",&render);py::class_<Audio>(m,"Audio").def(py::init<>()).def("devices",&Audio::devices).def("open",&Audio::open).def("info",&Audio::info).def("poll",&Audio::poll).def("tone",&Audio::tone).def("begin",&Audio::begin).def("save",&Audio::save);}
