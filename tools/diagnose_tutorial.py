"""Diagnóstico de repetibilidad: renders consecutivos y reapertura, sin modificar el proyecto."""
import json
import os
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import correlate
from verify_tutorial import UiSession, OUT

os.environ['AFO_DATA_DIR'] = str(OUT / 'diagnostico')
ui = UiSession()
try:
    source = str(OUT / '03_Horizonte_master.afo')
    ui.js('studio.project.open(' + json.dumps(source) + ')')
    ui.pump()
    waves = []
    for name in ['primero', 'segundo', 'reabierto']:
        if name == 'reabierto':
            ui.js('studio.project.open(' + json.dumps(source) + ')'); ui.pump()
        path = OUT / 'verificacion' / (name + '.wav')
        assert ui.host.engine.render_to_wav(str(path))
        waves.append(sf.read(path)[0])
    for index in [1, 2]:
        a, b = waves[0], waves[index]
        c = correlate(a[:240000].mean(1), b[:240000].mean(1), method='fft')
        lag = int(c.argmax() - min(len(b),240000) + 1)
        aligned = np.corrcoef(a[max(lag,0):len(a)+min(lag,0)].ravel(), b[max(-lag,0):len(b)-max(lag,0)].ravel())[0,1]
        print(json.dumps({'comparison':index, 'lag':lag, 'raw':float(np.corrcoef(a.ravel(),b.ravel())[0,1]), 'aligned':float(aligned)}), flush=True)
finally:
    ui.close()
