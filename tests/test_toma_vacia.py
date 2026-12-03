"""REV-10: si el driver no entrega audio de la entrada (ASIO4ALL con un mando como entrada, a 8000 Hz), la toma
queda vacía y el aviso dice de qué dispositivo no llegó audio y dónde revisarlo, en vez de «La toma quedó vacía»."""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
pytest.importorskip("PySide6")

from allforone.bridge import Bridge  # noqa: E402


def _stub(info):
    return SimpleNamespace(host=SimpleNamespace(engine=SimpleNamespace(device_info=lambda: info)))


def test_sin_toma_dice_de_que_dispositivo():
    me = _stub({"type": "ASIO", "input": "ASIO4ALL v2", "output": "ASIO4ALL v2", "sample_rate": 8000.0})
    why = Bridge._empty_take_reason(me, [{"id": 1, "source_path": "", "takes": []}])
    assert why == "Sin audio de ASIO4ALL v2: revisa la entrada en Audio"
    assert len(why) <= 64


def test_nombre_largo_no_pasa_de_64():
    me = _stub({"type": "Windows Audio", "input": "Micrófono (Realtek High Definition Audio)", "output": ""})
    assert len(Bridge._empty_take_reason(me, [{"id": 1, "source_path": ""}])) <= 64


def test_con_toma_no_hay_aviso():
    me = _stub({})
    assert Bridge._empty_take_reason(me, [{"id": 1, "source_path": "a.wav", "takes": ["a.wav"]}]) == ""
