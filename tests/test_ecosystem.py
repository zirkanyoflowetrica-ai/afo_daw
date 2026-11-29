import hashlib
import json
import pytest
from afcore.music import frequency, note_color
from afcore.progress import Progress
from training_m.curriculum import EXERCISES, color_exercise, grade
from af_hub.packages import PackageStore

def package(tmp_path, version="1", content=b"resource"):
    source = tmp_path / f"source-{version}"
    source.mkdir(exist_ok=True)
    (source / "sample.txt").write_bytes(content)
    manifest = dict(schema=1, id="shared", version=version, files={"sample.txt": hashlib.sha256(content).hexdigest()})
    (source / "package.json").write_text(json.dumps(manifest))
    return source

def test_learning_progress_survives_restart(tmp_path):
    db = tmp_path / "progress.sqlite3"
    e = color_exercise(69)
    assert frequency(69) == 440
    assert note_color(60) == note_color(72)
    assert len({e.academy for e in EXERCISES}) == 9
    Progress(db).record(e.id, grade(e, 9))
    Progress(db).record(e.id, grade(e, 0))
    assert Progress(db).summary() == [dict(exercise=e.id, attempts=2, correct=1)]

def test_install_update_repair_preserves_old_versions(tmp_path):
    store = PackageStore(tmp_path / "store")
    first = store.install(package(tmp_path))
    second = store.install(package(tmp_path, "2", b"new"))
    assert (first / "sample.txt").read_bytes() == b"resource"
    assert store.verify("shared") == []
    (second / "sample.txt").write_bytes(b"damaged")
    assert store.verify("shared") == ["sample.txt"]
    store.install(tmp_path / "source-2")
    assert store.verify("shared") == []
    assert (second / "sample.txt").read_bytes() == b"damaged"

def test_corruption_keeps_active_registry(tmp_path):
    store = PackageStore(tmp_path / "store")
    store.install(package(tmp_path))
    before = store.registry()
    source = package(tmp_path, "2")
    (source / "sample.txt").write_bytes(b"tampered")
    with pytest.raises(ValueError, match="SHA-256"):
        store.install(source)
    assert store.registry() == before
    assert not list(store.root.glob("staging-*"))

@pytest.mark.parametrize("name", ["../escape", "/absolute", "C:/escape", "a\\b", "a/../b", "CON", "x."])
def test_rejects_unsafe_paths(tmp_path, name):
    source = package(tmp_path)
    path = source / "package.json"
    manifest = json.loads(path.read_text())
    manifest["files"] = {name: "0" * 64}
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        PackageStore(tmp_path / "store").install(source)

def test_lock_and_atomic_activation_failure(tmp_path, monkeypatch):
    store = PackageStore(tmp_path / "store")
    source = package(tmp_path)
    with store.locked(), pytest.raises(FileExistsError):
        store.install(source)
    store.install(source)
    before = store.registry()
    def fail(_):
        raise OSError("simulated disk failure")
    monkeypatch.setattr(store, "_save", fail)
    with pytest.raises(OSError):
        store.install(package(tmp_path, "2"))
    assert store.registry() == before

def test_training_audio_uses_native_engine(tmp_path):
    from allforone.engine_host import afo_audio
    if afo_audio is None:
        pytest.skip("Motor nativo ausente")
    from training_m.__main__ import Trainer
    import numpy as np
    import soundfile as sf
    trainer = Trainer(tmp_path)
    assert "Reproduciendo" in trainer.listen(len(EXERCISES) + 9)
    trainer.host.engine.stop()
    wav = tmp_path / "la.wav"
    assert trainer.host.engine.render_to_wav(str(wav))
    samples, rate = sf.read(wav)
    x = samples[int(.05 * rate):int(.25 * rate), 0]
    frequencies = np.fft.rfftfreq(len(x), 1 / rate)
    peak = frequencies[np.abs(np.fft.rfft(x * np.hanning(len(x)))).argmax()]
    assert peak == pytest.approx(440, abs=6)
    trainer.host.engine = None
