import numpy as np
import pytest

from training_m.vocal import PHRASES, VocalSession, detect_pitch


def voice(midi, rate=48000):
    time = np.arange(int(.08 * rate)) / rate
    phase = 2 * np.pi * 440 * 2 ** ((midi-69)/12) * time
    return .06*np.sin(phase) + .20*np.sin(2*phase) + .12*np.sin(3*phase)


@pytest.mark.parametrize("midi", [45, 52, 57, 60, 64, 69, 76, 79])
def test_detects_fundamental_with_stronger_harmonics(midi):
    pitch, level = detect_pitch(voice(midi), 48000)
    assert level > 0
    assert pitch == pytest.approx(midi, abs=.15)


def test_rejects_silence_and_noise():
    assert detect_pitch(np.zeros(3840), 48000)[0] is None
    assert detect_pitch(np.random.default_rng(44).normal(0, .1, 3840), 48000)[0] is None


@pytest.mark.parametrize("phrase,offsets", PHRASES)
def test_requires_each_note_in_order(phrase, offsets):
    targets = [57 + n for n in offsets]
    session = VocalSession(targets)
    for _ in range(20):
        session.feed(69, .04)
    assert session.index == 0
    for index, note in enumerate(targets):
        for _ in range(12):
            session.feed(detect_pitch(voice(note),48000)[0], .04)
        assert session.index == index + 1
    assert session.index == len(targets)


def test_lost_pitch_resets_hold_and_repeat_needs_new_attack():
    session = VocalSession([60, 60])
    session.feed(60, .3)
    session.feed(None, .04)
    session.feed(60, .3)
    assert session.index == 0
    session.feed(60, .2)
    session.feed(60, .6)
    assert session.index == 1
    session.feed(None, .04)
    session.feed(60, .5)
    assert session.index == 2

def test_pcm_stream_updates_visual_feedback_and_saves(tmp_path):
    from PySide6.QtCore import QBuffer, QCoreApplication, QIODevice
    from afcore.progress import Progress
    from training_m.vocal import VocalTrainer

    app = QCoreApplication.instance() or QCoreApplication([])

    class SilentReference:
        def stop(self):
            pass

    class Capture:
        def stop(self):
            pass
        def deleteLater(self):
            pass

    trainer = VocalTrainer(SilentReference(), Progress(tmp_path/"progress.sqlite3"))
    trainer.rate, trainer.channels = 48000, 2
    trainer.dtype, trainer.scale, trainer.bias = "<f4", 1, 0
    trainer.session = VocalSession(trainer.targets())
    trainer.mode = "sing"
    trainer.source = Capture()

    def send(note, windows):
        frames = np.tile(voice(note), windows)
        pcm = np.column_stack((np.zeros_like(frames), frames)).astype("<f4")
        stream = QBuffer()
        stream.setData(pcm.tobytes())
        assert stream.open(QIODevice.OpenModeFlag.ReadOnly)
        trainer.stream = stream
        trainer.read()

    send(69, 3)
    assert trainer.state["cents"] > 1000 and trainer.state["index"] == 0
    for note in trainer.targets():
        send(note, 8)
    assert trainer.state["mode"] == "done"
    assert trainer.state["index"] == len(trainer.targets())
    assert trainer.progress.summary() == [dict(exercise="vocal-frase-1", attempts=1, correct=1)]
