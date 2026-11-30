"""ALFA-16: el informe de fallo no lleva nada privado y la versión solo se mira al pedirlo, contra un servidor local."""
import getpass
import http.server
import json
import socket
import threading
import zipfile
from pathlib import Path

from allforone import __version__, paths, support


def test_el_informe_no_lleva_nada_privado(tmp_path, monkeypatch):
    monkeypatch.setenv("AFO_DATA_DIR", str(tmp_path / "datos"))
    user, host, home = getpass.getuser(), socket.gethostname(), str(Path.home())
    (paths.logs_dir() / "allforone.log").write_text(
        f"""2026-11-30 INFO allforone: Importado {home}\\Music\\PPPP\\Mi tema secreto.wav y C:/Users/{user}/Desktop/voz final.mp3
ERROR file:///{home.replace(chr(92), '/')}/proyecto/app/allforone/qml/Main.qml:120: TypeError
INFO allforone: proyecto «Amor a medianoche» guardado por alguien@correo.com en {host}
INFO allforone: abierto Otra canción mía.afo
Traceback: File "E:\\AFO\\app\\allforone\\bridge.py", line 33, in x
RuntimeError: dispositivo no disponible
""", encoding="utf-8")
    (paths.logs_dir() / "cierre.log").write_text("Windows fatal exception: access violation\n", encoding="utf-8")
    p = support.report(str(tmp_path / "informe"), {"dispositivo": "Realtek", "búfer": 480})
    with zipfile.ZipFile(p) as z:
        names = z.namelist()
        text = "\n".join(z.read(n).decode("utf-8") for n in names)
    print(text)
    assert {"equipo.json", "registros/allforone.log", "registros/cierre.log", "LEEME.txt"} <= set(names)
    for secret in ("secreto", "voz final", "medianoche", "alguien@", "canción mía", "PPPP", "Desktop", user, host):
        assert secret.lower() not in text.replace(support.ISSUES, "").lower(), secret
    for useful in ("Main.qml:120", "bridge.py", "line 33", "dispositivo no disponible", "access violation", __version__, "Realtek"):
        assert useful in text, useful


def serve(code, body):
    seen = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append((self.path, dict(self.headers)))
            self.send_response(code)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    s = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f"http://127.0.0.1:{s.server_port}/latest", seen


def test_version_nueva_y_que_se_envia():
    s, url, seen = serve(200, json.dumps({"tag_name": "v9.1.0"}).encode())
    r = support.check(url)
    s.shutdown()
    assert r["new"] and "9.1.0" in r["text"]
    path, head = seen[0]
    assert path == "/latest" and set(k.lower() for k in head) <= {"user-agent", "accept", "host", "connection", "accept-encoding"}
    assert head["User-Agent"] == "AllForOne" and getpass.getuser().lower() not in json.dumps(head).lower()


def test_ya_es_la_ultima_sin_publicar_y_sin_red():
    s, url, _ = serve(200, json.dumps({"tag_name": "v" + __version__}).encode())
    assert support.check(url)["new"] is False
    s.shutdown()
    s, url, _ = serve(404, b"{}")
    assert support.check(url) == {"ok": True, "new": False, "version": "", "text": "Todavía no hay versiones publicadas"}
    s.shutdown()
    assert support.check("http://127.0.0.1:9/nada", 1.0)["ok"] is False
    assert support.number("v1.10.0") > support.number("1.9.9")
