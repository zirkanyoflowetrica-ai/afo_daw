"""Escribe un proyecto de Ableton Live (.als) a partir de uno de AllForOne, con sus audios al lado.

Formato de Live 11 (Live 11 y 12 lo abren). Se crea una carpeta «Nombre Project» con el .als y `Samples/Imported`. Los
efectos con equivalente en Live (ver `ableton_fx`) salen como dispositivos editables; una pista que lleve alguno sin
equivalente sale grabada con su sonido y, al lado y en silencio, su versión editable. Los instrumentos de AFO salen
grabados y con sus notas en una pista MIDI en silencio.
"""
from __future__ import annotations

import gzip
import math
import os
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

from . import ableton_fx as fxm
from . import midi_edit

SCENES = 8
FIRST = -63072000                                    # negra del valor inicial de toda automatización
# Valores de fábrica de los dispositivos: (elemento, valor, mínimo, máximo); sin rango, es un interruptor o una lista
FACTORY = {
    "Reverb": [("PreDelay", 2.5, .5, 250), ("BandHighOn", False), ("BandLowOn", True), ("BandFreq", 830, 50, 18000),
               ("BandWidth", 5.85, .5, 9), ("SpinOn", True), ("EarlyReflectModFreq", .2977, .074, 1.3),
               ("EarlyReflectModDepth", 17.5, 2, 55), ("DiffuseDelay", .5, 0, 1), ("ShelfHighOn", True), ("HighFilterType", 0),
               ("ShelfHiFreq", 4500, 20, 16000), ("ShelfHiGain", .7, .2, 1), ("ShelfLowOn", False), ("ShelfLoFreq", 90, 20, 15000),
               ("ShelfLoGain", .75, .2, 1), ("ChorusOn", True), ("SizeModFreq", .02, .01, 8), ("SizeModDepth", .02, .01, 4),
               ("DecayTime", 1200, 200, 60000), ("AllPassGain", .6, .001, .96), ("AllPassSize", .4, .05, 1), ("FreezeOn", False),
               ("FlatOn", True), ("CutOn", True), ("RoomSize", 100, .222, 500), ("SizeSmoothing", 2), ("StereoSeparation", 100, 0, 120),
               ("RoomType", 0), ("MixReflect", 1, .03, 1.9953), ("MixDiffuse", 1, .03, 1.9953), ("MixDirect", .5, 0, 1)],
    "Delay": [("DelayLine_SmoothingMode", 0), ("DelayLine_Link", True), ("DelayLine_PingPong", False), ("DelayLine_SyncL", True),
              ("DelayLine_SyncR", True), ("DelayLine_TimeL", .375, .001, 5), ("DelayLine_TimeR", .375, .001, 5),
              ("DelayLine_SimpleDelayTimeL", 100, 1, 300), ("DelayLine_SimpleDelayTimeR", 100, 1, 300),
              ("DelayLine_PingPongDelayTimeL", 1, 1, 999), ("DelayLine_PingPongDelayTimeR", 1, 1, 999),
              ("DelayLine_SyncedSixteenthL", 2), ("DelayLine_SyncedSixteenthR", 3), ("DelayLine_OffsetL", 0, -.333, .333),
              ("DelayLine_OffsetR", 0, -.333, .333), ("Feedback", .5, 0, .95), ("Freeze", False), ("Filter_On", True),
              ("Filter_Frequency", 1000, 50, 18000), ("Filter_Bandwidth", 8, .5, 9), ("Modulation_Frequency", .5, .01, 40),
              ("Modulation_AmountTime", 0, 0, 1), ("Modulation_AmountFilter", 0, 0, 1), ("DryWet", .5, 0, 1)],
    "Compressor2": [("Threshold", 1, .0003162277571, 1.99526238), ("Ratio", 4, 1, 340282326356119256160033759537265639424),
                    ("ExpansionRatio", 1.15, 1, 2), ("Attack", 1, .01, 1000), ("Release", 30, 1, 3000),
                    ("AutoReleaseControlOnOff", False), ("Gain", 0, -36, 36), ("GainCompensation", False), ("DryWet", 1, 0, 1),
                    ("Model", 1), ("LegacyModel", 1), ("LogEnvelope", True), ("LegacyEnvFollowerMode", 0), ("Knee", 6, 0, 18),
                    ("LookAhead", 0), ("SideListen", False)],
    "GlueCompressor": [("Threshold", 0, -40, 0), ("Range", -70, -70, 0), ("Makeup", 0, 0, 20), ("Attack", 2), ("Ratio", 0),
                       ("Release", 1), ("DryWet", 1, 0, 1), ("PeakClipIn", False)],
    "Limiter": [("Gain", 0, -24, 24), ("Ceiling", -.3, -24, 0), ("Release", 300, .01, 3000), ("AutoRelease", False),
                ("LinkChannels", True), ("Lookahead", 1)],
    "Gate": [("Threshold", .1, .0003162277571, 1.99526238), ("Attack", 1.5, .02, 1000), ("Hold", 10, 1, 1000), ("Release", 30, .1, 2000),
             ("Return", 3, 0, 24), ("Gain", -40, -100, 0), ("SideListen", False), ("FlipMode", False), ("LookAhead", 1)],
    "Saturator": [("PreDrive", 0, -36, 36), ("Type", 0), ("ColorOn", False), ("PostClip", 0), ("PostDrive", 0, -36, 0), ("DryWet", 1, 0, 1)],
    "StereoGain": [("PhaseInvertL", False), ("PhaseInvertR", False), ("ChannelMode", 1), ("StereoWidth", 1, 0, 4), ("Mono", False),
                   ("BassMono", False), ("BassMonoFrequency", 120, 50, 500), ("Balance", 0, -1, 1), ("Gain", 0, -100, 35),
                   ("Mute", False), ("DcFilter", False)],
}


def _num(x):
    if isinstance(x, bool):
        return "true" if x else "false"
    return f"{x:.10g}" if isinstance(x, float) else str(x)


class Writer:
    def __init__(self, bpm, meter):
        self.bpm, self.meter = float(bpm), int(meter)
        self.n = 1000
        self.notes: list[str] = []
        self.live, self.kept = {}, {}

    def id(self):
        self.n += 1
        return str(self.n)

    @staticmethod
    def e(p, tag, **a):
        return ET.SubElement(p, tag, {k: _num(v) for k, v in a.items()})

    def v(self, p, tag, val):
        return self.e(p, tag, Value=val)

    def vs(self, p, **kv):
        for k, x in kv.items():
            self.v(p, k, x)

    def par(self, p, tag, val, lo=None, hi=None, mod=True):
        """Parámetro automatizable; devuelve el id con el que se le señala."""
        x = self.e(p, tag)
        self.v(x, "LomId", 0)
        self.v(x, "Manual", val)
        if lo is not None:
            r = self.e(x, "MidiControllerRange")
            self.v(r, "Min", lo)
            self.v(r, "Max", hi)
        tid = self.id()
        self.v(self.e(x, "AutomationTarget", Id=tid), "LockEnvelope", 0)
        if isinstance(val, bool):
            r = self.e(x, "MidiCCOnOffThresholds")
            self.v(r, "Min", 64)
            self.v(r, "Max", 127)
        elif lo is not None and mod:
            self.v(self.e(x, "ModulationTarget", Id=self.id()), "LockEnvelope", 0)
        return tid

    def head(self, p, on=True):
        self.vs(p, LomId=0, LomIdView=0, IsExpanded=True)
        self.par(p, "On", bool(on))
        self.v(p, "ModulationSourceCount", 0)
        self.e(p, "ParametersListWrapper", LomId=0)
        self.e(p, "Pointee", Id=self.id())
        self.vs(p, LastSelectedTimeableIndex=0, LastSelectedClipEnvelopeIndex=0)
        self.e(self.e(p, "LastPresetRef"), "Value")
        self.e(p, "LockedScripts")
        self.vs(p, IsFolded=False, ShouldShowPresetName=False, UserName="", Annotation="")
        self.e(self.e(p, "SourceContext"), "Value")

    # ------------------------------------------------------------ automatización
    def envelope(self, box, tid, pts, first):
        """`pts`: [(segundo, valor)]."""
        if not pts:
            return
        a = self.e(box, "AutomationEnvelope", Id=len(box))
        self.v(self.e(a, "EnvelopeTarget"), "PointeeId", tid)
        au = self.e(a, "Automation")
        ev = self.e(au, "Events")
        for i, (t, val) in enumerate([(None, first)] + list(pts)):
            self.e(ev, "FloatEvent", Id=i, Time=FIRST if t is None else float(t) * self.bpm / 60, Value=float(val))
        s = self.e(au, "AutomationTransformViewState")
        self.v(s, "IsTransformPending", False)
        self.e(s, "TimeAndValueTransforms")

    # ------------------------------------------------------------ dispositivos
    def device(self, devs, env, fx):
        """Un efecto de AFO como dispositivo de Live. False: no lo hay."""
        r = fxm.to_live(fx, self.bpm)
        if r is None:
            return False
        tag, rows = r
        auto = fx.get("automation") or {}
        d = self.e(devs, tag, Id=len(devs))
        self.head(d, fx.get("enabled", True))
        if tag == "Eq8":
            self.eq8(d, env, fx, rows, auto)
        else:
            got = {n: (val, pid, conv) for n, val, pid, conv in rows}
            for n, val, *rng in FACTORY[tag]:
                pid, conv = "", None
                if n in got:
                    val, pid, conv = got[n]
                    if isinstance(val, float) and rng:
                        val = min(max(val, rng[0]), rng[1])
                    elif not rng and not isinstance(val, bool):
                        val = int(round(val))
                tid = self.par(d, n, val, *rng)
                if pid and auto.get(pid) and rng:
                    self.envelope(env, tid, [(t, min(max(conv(x), rng[0]), rng[1])) for t, x in auto[pid]], val)
            if tag == "Delay":
                self.vs(d, DelayLine_CompatibilityMode=0, DryWetMode=1, EcoProcessing=True)
        self.live[tag] = self.live.get(tag, 0) + 1
        return True

    def eq8(self, d, env, fx, bands, auto):
        self.vs(d, Precision=0, Mode=0, EditMode=False, SelectedBand=0)
        self.par(d, "GlobalGain", float(fx["values"].get("output", 0.0)), -12, 12)
        self.par(d, "Scale", 1.0, -2, 2)
        blank = {"mode": 3, "Freq": 1000.0, "Gain": 0.0, "Q": .7071, "src": {}}
        for i in range(8):
            on = i < len(bands)
            b = bands[i] if on else blank
            box = self.e(d, f"Bands.{i}")
            for side in ("ParameterA", "ParameterB"):
                p = self.e(box, side)
                self.par(p, "IsOn", on)
                self.par(p, "Mode", b["mode"])
                for n, lo, hi in (("Freq", 10, 22000), ("Gain", -15, 15), ("Q", .1, 18)):
                    v = min(max(float(b[n]), lo), hi)
                    if v != float(b[n]):
                        self.notes.append(f"Eq Eight llega a ±15 dB: un valor de {b[n]:.1f} quedó en {v:.1f}")
                    tid = self.par(p, n, v, lo, hi)
                    pid = b["src"].get(n)
                    if side == "ParameterA" and pid and auto.get(pid):
                        self.envelope(env, tid, [(t, min(max(float(x), lo), hi)) for t, x in auto[pid]], v)

    # ------------------------------------------------------------ mezclador y cadena
    def mixer(self, p, env, vol, pan, mute, sends, tauto, returns, master=False):
        m = self.e(p, "Mixer")
        self.head(m)
        s = self.e(m, "Sends")
        for i, r in enumerate(returns):
            h = self.e(s, "TrackSendHolder", Id=i)
            db = sends.get(r, -100)
            self.par(h, "Send", fxm.db_lin(min(db, 0)) if db > -69.5 else .0003162277571, .0003162277571, 1)
            if db > 0.01:
                self.notes.append("Un envío por encima de 0 dB quedó en 0 dB (el máximo de Live)")
            self.v(h, "Active", True)
        self.par(m, "Speaker", not mute)
        self.vs(m, SoloSink=False, PanMode=0)
        tp = self.par(m, "Pan", pan, -1, 1)
        self.par(m, "SplitStereoPanL", -1, -1, 1)
        self.par(m, "SplitStereoPanR", 1, -1, 1)
        top = 1.99526238
        tv = self.par(m, "Volume", min(max(vol, .0003162277571), top), .0003162277571, top)
        self.v(m, "ViewStateSesstionTrackWidth", 93)
        self.par(m, "CrossFadeState", 1)
        self.e(m, "SendsListWrapper", LomId=0)
        if tauto.get("volume"):
            self.envelope(env, tv, [(t, min(max(fxm.db_lin(x), .0003162277571), top)) for t, x in tauto["volume"]], vol)
        if tauto.get("pan"):
            self.envelope(env, tp, [(t, min(max(float(x), -1), 1)) for t, x in tauto["pan"]], pan)
        if master:
            self.par(m, "Tempo", self.bpm, 60, 200)
            ts = self.par(m, "TimeSignature", self.meter - 1 + 99 * 2, 0, 494)
            self.par(m, "GlobalGrooveAmount", 100, 0, 131.25)
            self.par(m, "CrossFade", 0, -1, 1)
            self.vs(m, TempoAutomationViewBottom=60, TempoAutomationViewTop=200)
            a = self.e(env, "AutomationEnvelope", Id=len(env))
            self.v(self.e(a, "EnvelopeTarget"), "PointeeId", ts)
            self.e(self.e(self.e(a, "Automation"), "Events"), "EnumEvent", Id=0, Time=FIRST, Value=self.meter - 1 + 99 * 2)

    def routing(self, p, tag, target, upper, lower=""):
        r = self.e(p, tag)
        self.vs(r, Target=target, UpperDisplayString=upper, LowerDisplayString=lower)
        mpe = self.e(r, "MpeSettings")
        self.vs(mpe, ZoneType=0, FirstNoteChannel=1, LastNoteChannel=15)

    def sequencer(self, p, tag, kind, clips=()):
        s = self.e(p, tag)
        self.head(s)
        lst = self.e(s, "ClipSlotList")
        for i in range(SCENES):
            c = self.e(lst, "ClipSlot", Id=i)
            self.v(c, "LomId", 0)
            self.e(self.e(c, "ClipSlot"), "Value")
            self.vs(c, HasStop=True, NeedRefreeze=True)
        self.v(s, "MonitoringEnum", 1)
        ev = None
        if kind == "audio":
            ev = self.e(self.e(self.e(s, "Sample"), "ArrangerAutomation"), "Events")
            for n, x, lo, hi in (("VolumeModulationTarget", 0, 0, 0), ("TranspositionModulationTarget", 0, 0, 0)):
                self.v(self.e(s, n, Id=self.id()), "LockEnvelope", 0)
        elif kind == "midi":
            ev = self.e(self.e(self.e(s, "ClipTimeable"), "ArrangerAutomation"), "Events")
        if ev is not None:
            for i, f in enumerate(clips):
                f(ev, i)

    def track(self, parent, tag, name, kind, vol, pan=0.0, mute=False, sends=None, tauto=None, fx=(), clips=(), returns=(), outs="AudioOut/Master"):
        t = self.e(parent, tag, Id=self.id()) if tag not in ("MasterTrack", "PreHearTrack") else self.e(parent, tag)
        self.vs(t, LomId=0, LomIdView=0, IsContentSelectedInDocument=False, PreferredContentViewMode=0)
        self.vs(self.e(t, "TrackDelay"), Value=0, IsValueSampleBased=False)
        self.vs(self.e(t, "Name"), EffectiveName=name, UserName=name, Annotation="", MemorizedFirstClipName="")
        self.v(t, "Color", -1)
        env = self.e(self.e(t, "AutomationEnvelopes"), "Envelopes")
        self.vs(t, TrackGroupId=-1, TrackUnfolded=True)
        self.e(t, "DevicesListWrapper", LomId=0)
        self.e(t, "ClipSlotsListWrapper", LomId=0)
        self.v(t, "ViewData", "{}")
        tl = self.e(t, "TakeLanes")
        self.e(tl, "TakeLanes")
        self.v(tl, "AreTakeLanesFolded", True)
        self.v(t, "LinkedTrackGroupId", -1)
        if kind in ("audio", "midi"):
            self.vs(t, SavedPlayingSlot=-1, SavedPlayingOffset=0, Freeze=False, VelocityDetail=0, NeedArrangerRefreeze=True,
                    PostProcessFreezeClips=0)
        dc = self.e(t, "DeviceChain")
        al = self.e(dc, "AutomationLanes")
        lane = self.e(self.e(al, "AutomationLanes"), "AutomationLane", Id=0)
        self.vs(lane, SelectedDevice=0, SelectedEnvelope=0, IsContentSelectedInDocument=False, LaneHeight=68)
        self.v(al, "AreAdditionalAutomationLanesFolded", True)
        self.vs(self.e(dc, "ClipEnvelopeChooserViewState"), SelectedDevice=0, SelectedEnvelope=0, PreferModulationVisible=False)
        self.routing(dc, "AudioInputRouting", "AudioIn/External/S0", "Ext. In", "1/2")
        self.routing(dc, "MidiInputRouting", "MidiIn/External.All/-1", "Ext: All Ins")
        self.routing(dc, "AudioOutputRouting", outs, "Master" if outs.endswith("Master") else "Ext. Out")
        self.routing(dc, "MidiOutputRouting", "MidiOut/None", "None")
        self.mixer(dc, env, vol, pan, mute, sends or {}, tauto or {}, returns, tag == "MasterTrack")
        if kind in ("audio", "midi"):
            self.sequencer(dc, "MainSequencer", kind, clips)
            self.sequencer(dc, "FreezeSequencer", "audio")
        else:
            fs = self.e(dc, "FreezeSequencer")
            if kind == "return":
                self.head(fs)
                self.e(fs, "ClipSlotList")
        inner = self.e(dc, "DeviceChain")
        devs = self.e(inner, "Devices")
        for f in fx:
            self.device(devs, env, f)
        self.e(inner, "SignalModulations")
        if kind in ("audio", "midi"):
            self.vs(t, ReWireDeviceMidiTargetId=0, PitchbendRange=96)
        return t

    # ------------------------------------------------------------ clips
    def clip_head(self, c, a, b, ls, le, loop=False, name=""):
        self.vs(c, CurrentStart=a, CurrentEnd=b)
        lp = self.e(c, "Loop")
        self.vs(lp, LoopStart=ls, LoopEnd=le, StartRelative=0, LoopOn=loop, OutMarker=le, HiddenLoopStart=ls, HiddenLoopEnd=le)
        self.vs(c, Name=name, Annotation="", Color=-1, LaunchMode=0, LaunchQuantisation=0)
        ts = self.e(self.e(self.e(c, "TimeSignature"), "TimeSignatures"), "RemoteableTimeSignature", Id=0)
        self.vs(ts, Numerator=self.meter, Denominator=4, Time=0)
        self.e(self.e(c, "Envelopes"), "Envelopes")
        self.vs(self.e(c, "ScrollerTimePreserver"), LeftTime=0, RightTime=max(b - a, 1))
        self.vs(self.e(c, "TimeSelection"), AnchorTime=0, OtherTime=0)
        self.vs(c, Legato=False, Ram=False)
        self.v(self.e(c, "GrooveSettings"), "GrooveId", -1)
        self.vs(c, Disabled=False, VelocityAmount=0)
        self.vs(self.e(c, "FollowAction"), FollowTime=4, IsLinked=True, LoopIterations=1, FollowActionA=4, FollowActionB=0,
                FollowChanceA=100, FollowChanceB=0, JumpIndexA=1, JumpIndexB=1, FollowActionEnabled=False)
        self.vs(self.e(c, "Grid"), FixedNumerator=1, FixedDenominator=16, GridIntervalPixel=20, Ntoles=2, SnapToGrid=True, Fixed=False)
        self.vs(c, FreezeStart=0, FreezeEnd=0, IsWarped=False)

    def audio_clip(self, name, sample, x):
        """Clip de audio; `x` es un clip de AFO, `sample` = (ruta relativa, absoluta, bytes, fotogramas, frecuencia)."""
        def make(ev, i):
            k = self.bpm / 60
            a, b = x["start"] * k, (x["start"] + x["length"]) * k
            sp, st = float(x.get("speed", 1) or 1), float(x.get("semitones", 0) or 0)
            warped = abs(sp - 1) > 1e-6 or abs(st) > 1e-6
            src = x["offset"] * sp                   # segundo del archivo
            c = self.e(ev, "AudioClip", Id=i, Time=a)
            self.vs(c, LomId=0, LomIdView=0)
            rel, absolute, size, frames, sr = sample
            wm = self.e(c, "WarpMarkers")
            dur = frames / sr
            self.e(wm, "WarpMarker", Id=0, SecTime=0, BeatTime=0)
            self.e(wm, "WarpMarker", Id=1, SecTime=dur, BeatTime=dur / sp * k)
            self.e(c, "SavedWarpMarkersForStretched")
            self.vs(c, MarkersGenerated=True, IsSongTempoMaster=False)
            if warped:
                self.clip_head(c, a, b, src / sp * k, src / sp * k + (b - a), name=name)
            else:
                self.clip_head(c, a, b, src, src + x["length"], name=name)
            c.find("IsWarped").set("Value", _num(warped))
            self.v(c, "TakeId", i + 1)
            sref = self.e(c, "SampleRef")
            self.vs(self.e(sref, "FileRef"), RelativePathType=3, RelativePath=rel, Path=absolute, Type=1, LivePackName="", LivePackId="",
                    OriginalFileSize=size, OriginalCrc=0)
            self.v(sref, "LastModDate", int(os.path.getmtime(absolute)))
            self.e(sref, "SourceContext")
            self.vs(sref, SampleUsageHint=0, DefaultDuration=frames, DefaultSampleRate=sr)
            on = self.e(c, "Onsets")
            self.e(on, "UserOnsets")
            self.v(on, "HasUserOnsets", False)
            semi = round(st)
            self.vs(c, WarpMode=6, GranularityTones=30, GranularityTexture=65, FluctuationTexture=25, TransientResolution=6,
                    TransientLoopMode=2, TransientEnvelope=100, ComplexProFormants=100, ComplexProEnvelope=128, Sync=True, HiQ=True, Fade=True)
            fi, fo = float(x.get("fade_in", 0)) * k, float(x.get("fade_out", 0)) * k
            self.vs(self.e(c, "Fades"), FadeInLength=fi, FadeOutLength=fo, ClipFadesAreInitialized=True, CrossfadeInState=0,
                    FadeInCurveSkew=0, FadeInCurveSlope=0, FadeOutCurveSkew=0, FadeOutCurveSlope=0, IsDefaultFadeIn=fi <= 0,
                    IsDefaultFadeOut=fo <= 0)
            self.vs(c, PitchCoarse=semi, PitchFine=round((st - semi) * 100, 3), SampleVolume=fxm.db_lin(x.get("gain_db", 0)))
            self.e(c, "WarpMarkersForStretched")
        return make

    def midi_clip(self, name, notes):
        def make(ev, i):
            end = math.ceil(max(n[0] + n[1] for n in notes) / self.meter - 1e-9) * self.meter
            c = self.e(ev, "MidiClip", Id=i, Time=0)
            self.vs(c, LomId=0, LomIdView=0)
            self.clip_head(c, 0, end, 0, end, name=name)
            c.find("IsWarped").set("Value", "true")
            self.v(c, "TakeId", i + 1)
            box = self.e(c, "Notes")
            keys = self.e(box, "KeyTracks")
            by: dict[int, list] = {}
            for n in notes:
                by.setdefault(int(n[2]), []).append(n)
            nid = 1
            for j, key in enumerate(sorted(by)):
                kt = self.e(keys, "KeyTrack", Id=j)
                lst = self.e(kt, "Notes")
                for s, d, _, vel in sorted(by[key]):
                    self.e(lst, "MidiNoteEvent", Time=float(s), Duration=float(d), Velocity=float(vel), OffVelocity=64, NoteId=nid)
                    nid += 1
                self.v(kt, "MidiKey", key)
            self.e(self.e(box, "PerNoteEventStore"), "EventLists")
            self.v(self.e(box, "NoteIdGenerator"), "NextId", nid)
            self.vs(c, BankSelectCoarse=-1, BankSelectFine=-1, ProgramChange=-1, NoteEditorFoldInZoom=-1, NoteEditorFoldInScroll=0,
                    NoteEditorFoldOutZoom=128, NoteEditorFoldOutScroll=0, NoteEditorFoldScaleZoom=-1, NoteEditorFoldScaleScroll=0)
        return make


def needs_print(t) -> bool:
    """La pista tiene algo que Live no sabe hacer: sale grabada con su sonido."""
    return any(f.get("enabled", True) and f["key"] not in fxm.SILENT and fxm.to_live(f, 120) is None for f in t.get("fx") or [])


def plan(doc) -> dict:
    """Qué hay que grabar antes de escribir: {uid: "dry" (sin efectos) o "wet" (con ellos)}."""
    out = {}
    for t in doc.get("tracks", []):
        if t.get("type") in ("inst", "drum"):
            out[t["uid"]] = "wet" if needs_print(t) or t.get("frozen") else "dry"
        elif t.get("type") in ("audio", "voz") and t.get("path") and (needs_print(t) or t.get("frozen")):
            out[t["uid"]] = "wet"
    return out


def write(doc: dict, dest: str | Path, name: str, printed: dict | None = None, step_notes=None, names=None) -> dict:
    """Escribe la carpeta del proyecto en `dest`. `printed`: {uid: wav}. `step_notes(pista)` da las notas de una batería."""
    import soundfile as sf
    printed, modes, names = printed or {}, plan(doc), names or {}

    def called(f):
        return f.get("label") or f.get("name") or names.get(f["key"]) or f["key"]

    safe = "".join(c for c in name if c not in '<>:"/\\|?*').strip(" .") or "Proyecto"
    root, n = Path(dest) / f"{safe} Project", 2
    while root.exists():
        root, n = Path(dest) / f"{safe} {n} Project", n + 1
    samples = root / "Samples" / "Imported"
    samples.mkdir(parents=True)
    w = Writer(doc.get("bpm") or 120, doc.get("meter") or 4)
    if w.bpm < 20 or w.bpm > 999:
        raise ValueError("Live solo admite tempos de 20 a 999")
    copied: dict[str, tuple] = {}
    missing = []

    def sample(path, nice=""):
        path = str(path)
        if path in copied:
            return copied[path]
        src = Path(path)
        if not src.is_file():
            missing.append(path)
            return None
        stem = "".join(c if c not in '<>:"/\\|?*' else "_" for c in (nice or src.stem))
        out, k = samples / f"{stem}{src.suffix}", 2
        while out.exists():
            out, k = samples / f"{stem} {k}{src.suffix}", k + 1
        shutil.copy2(src, out)
        info = sf.info(str(out))
        copied[path] = (out.relative_to(root).as_posix(), str(out.resolve()), out.stat().st_size, info.frames, info.samplerate)
        return copied[path]

    tracks = doc.get("tracks", [])
    aux = [t for t in tracks if t.get("type") == "aux"]
    returns = [t["uid"] for t in aux]
    vca = {}
    for v in doc.get("vcas") or []:
        for u in v.get("members") or []:
            vca[u] = vca.get(u, 0.0) + _db(v.get("pos", 70))
    ls = ET.Element("Ableton", MajorVersion="5", MinorVersion="11.0_11300", SchemaChangeCount="3", Creator="Ableton Live 11.3.10", Revision="")
    s = w.e(ls, "LiveSet")
    w.v(s, "NextPointeeId", 0)
    w.vs(s, OverwriteProtectionNumber=2819, LomId=0, LomIdView=0)
    box = w.e(s, "Tracks")

    def common(t):
        db = _db(t.get("vol", 70)) + vca.get(t["uid"], 0.0)
        if db > 6.02:
            w.notes.append(f"«{t['name']}»: el fader de Live llega a +6 dB")
        return dict(vol=fxm.db_lin(min(db, 6.0)) if db > -90 else 0.0, pan=(float(t.get("pan", 50)) - 50) / 50,
                    sends={x["to"]: x["db"] for x in t.get("sends") or []}, tauto=t.get("trackAuto") or {}, returns=returns)

    def fx_of(t):
        return [f for f in t.get("fx") or [] if f["key"] not in fxm.SILENT]

    for t in tracks:
        kind = t.get("type")
        if kind not in ("audio", "voz", "inst", "drum"):
            continue
        muted = bool(t.get("mute"))
        mode = modes.get(t["uid"])
        wav = printed.get(t["uid"])
        base = common(t)
        if wav:
            smp = sample(wav, f"{t['name']} ({'con efectos' if mode == 'wet' else 'audio'})")
            if smp:
                full = {"start": 0.0, "length": smp[3] / smp[4], "offset": 0.0}
                w.track(box, "AudioTrack", t["name"], "audio", mute=muted, fx=[] if mode == "wet" else fx_of(t),
                        clips=[w.audio_clip(t["name"], smp, full)], **base)
                muted = True                         # suena lo grabado; la editable queda debajo en silencio
        if mode == "wet":
            for f in fx_of(t):
                if fxm.to_live(f, w.bpm) is None and f.get("enabled", True):
                    w.kept[called(f)] = w.kept.get(called(f), 0) + 1
        label = t["name"] + (" (editable)" if muted and wav else "")
        if kind in ("inst", "drum"):
            notes = midi_edit.track_notes(t) if kind == "inst" or t.get("midi") else (step_notes(t) if step_notes else [])
            if kind == "inst":
                tr = int((t.get("cfg") or {}).get("tr", 0) or 0)
                notes = [[a, d, max(0, min(127, k + tr)), v] for a, d, k, v in notes]
            w.track(box, "MidiTrack", label if wav else t["name"], "midi", mute=muted, fx=fx_of(t),
                    clips=[w.midi_clip(t["name"], notes)] if notes else [], **base)
            if not wav:
                w.notes.append(f"«{t['name']}»: en Live hay que ponerle un instrumento")
        elif t.get("path"):
            if wav and not needs_print(t):
                continue
            smp = sample(t["path"])
            if not smp:
                continue
            clips = t.get("aclips")
            if clips is None:
                clips = [{"start": float(t.get("start") or 0), "length": smp[3] / smp[4], "offset": 0.0}]
            w.track(box, "AudioTrack", label, "audio", mute=muted, fx=fx_of(t),
                    clips=[w.audio_clip(t["name"], smp, c) for c in clips], **base)
    for t in aux:
        lost = [called(f) for f in fx_of(t) if f.get("enabled", True) and fxm.to_live(f, w.bpm) is None]
        if lost:
            w.notes.append(f"Aux «{t['name']}»: sin equivalente en Live: {', '.join(lost)}")
        w.track(box, "ReturnTrack", t["name"], "return", mute=bool(t.get("mute")), fx=fx_of(t), **common(t))
    m = doc.get("master") or {}
    mfx = [f for f in (doc.get("bus_fx") or [])]
    bus = _db(doc.get("busPos", 70))
    if abs(bus) > .01:
        mfx.append({"key": "gain", "values": {"input": max(bus, -36)}, "enabled": True})
    mfx += doc.get("master_fx") or []
    if m.get("limiter", True):
        mfx = mfx + [{"key": "limiter", "values": {"input": 0.0, "ceiling": float(doc.get("master_ceiling", -1)), "release": 100.0}, "enabled": True}]
    mfx = [f for f in mfx if f["key"] not in fxm.SILENT]
    lost = [called(f) for f in mfx if f.get("enabled", True) and fxm.to_live(f, w.bpm) is None]
    if lost:
        w.notes.append("Master: sin equivalente en Live: " + ", ".join(lost))
    if float(m.get("drive") or 0) > 0 or abs(float(m.get("tone", 50)) - 50) > .5:
        w.notes.append("Master: la saturación y el tono del master no pasan a Live")
    w.track(s, "MasterTrack", "Master", "master", vol=fxm.db_lin(min(_db(m.get("pos", 70)), 6.0)), fx=mfx, outs="AudioOut/External/S0")
    w.track(s, "PreHearTrack", "Master", "pre", vol=1.0, outs="AudioOut/External/S0")
    pre = w.e(s, "SendsPre")
    for i, u in enumerate(returns):
        on = [x for t in tracks for x in t.get("sends") or [] if x["to"] == u]
        is_pre = bool(on) and all(x.get("pre") for x in on)
        if any(x.get("pre") for x in on) and not is_pre:
            w.notes.append(f"Aux «{aux[i]['name']}»: en Live un retorno es todo pre o todo post; queda post")
        w.e(pre, "SendPreBool", Id=i, Value=is_pre)
    sc = w.e(s, "Scenes")
    for i in range(SCENES):
        x = w.e(sc, "Scene", Id=i)
        w.vs(w.e(x, "FollowAction"), FollowTime=4, IsLinked=True, LoopIterations=1, FollowActionA=4, FollowActionB=0, FollowChanceA=100,
             FollowChanceB=0, JumpIndexA=1, JumpIndexB=1, FollowActionEnabled=False)
        w.vs(x, Name="", Annotation="", Color=-1, Tempo=120, IsTempoEnabled=False, TimeSignatureId=201, IsTimeSignatureEnabled=False, LomId=0)
        w.e(x, "ClipSlotsListWrapper", LomId=0)
    k = w.bpm / 60
    lp = doc.get("loop") or {}
    tr = w.e(s, "Transport")
    w.vs(tr, PhaseNudgeTempo=10, LoopOn=bool(lp.get("on")), LoopStart=float(lp.get("start") or 0) * k,
         LoopLength=max((float(lp.get("end") or 0) - float(lp.get("start") or 0)) * k, 1.0), LoopIsSongStart=False, CurrentTime=0,
         PunchIn=False, PunchOut=False, MetronomeTickDuration=0, DrawMode=False)
    w.e(s, "SongMasterValues")
    w.e(s, "SignalModulations")
    w.vs(s, GlobalQuantisation=4, AutoQuantisation=0)
    w.vs(w.e(s, "Grid"), FixedNumerator=1, FixedDenominator=16, GridIntervalPixel=20, Ntoles=2, SnapToGrid=True, Fixed=False)
    w.vs(w.e(s, "ScaleInformation"), RootNote=0, Name="Major")
    w.vs(s, InKey=False, SmpteFormat=0)
    w.vs(w.e(s, "TimeSelection"), AnchorTime=0, OtherTime=0)
    loc = w.e(w.e(s, "Locators"), "Locators")
    for i, mk in enumerate(doc.get("markers") or []):
        x = w.e(loc, "Locator", Id=i)
        w.vs(x, LomId=0, Time=float(mk["start"]) * k, Name=str(mk.get("label") or ""), Annotation="", IsSongStart=False)
    w.e(s, "DetailClipKeyMidis")
    for n in ("TracksListWrapper", "VisibleTracksListWrapper", "ReturnTracksListWrapper", "ScenesListWrapper", "CuePointsListWrapper"):
        w.e(s, n, LomId=0)
    w.vs(s, ChooserBar=0, Annotation="", SoloOrPflSavedValue=True, SoloInPlace=True, CrossfadeCurve=2, LatencyCompensation=2,
         HighlightedTrackIndex=0)
    w.e(w.e(s, "GroovePool"), "Grooves")
    w.vs(s, AutomationMode=False, SnapAutomationToGrid=True, ArrangementOverdub=False)
    s.find("NextPointeeId").set("Value", str(w.n + 1))
    ET.indent(ls, "\t")
    xml = b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(ls, encoding="utf-8")
    out = root / f"{safe}.als"
    tmp = out.with_suffix(".als.tmp")
    with gzip.open(tmp, "wb", 6) as f:
        f.write(xml)
    os.replace(tmp, out)
    (root / "Ableton Project Info").mkdir()
    return {"path": str(out), "folder": str(root), "files": len(copied), "devices": w.live, "printed": w.kept, "missing": missing,
            "notes": list(dict.fromkeys(w.notes))}


def _db(pos) -> float:
    from .engine_host import fader_to_db
    return fader_to_db(float(pos))
