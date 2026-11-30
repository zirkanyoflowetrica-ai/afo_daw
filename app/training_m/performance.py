"""Evalúa entradas reales; la reproducción no genera aciertos."""
import time

class Performance:
    def __init__(self, notes, bpm=80, clock=time.monotonic, tolerance=.25):
        self.clock, self.started, self.tolerance = clock, clock(), tolerance
        self.notes = [dict(time=2 + beat * 60 / bpm, midi=midi, state="pending") for beat, midi in notes]
        self.extra, self.finished = 0, False

    def elapsed(self):
        return self.clock() - self.started

    def tick(self):
        for n in self.notes:
            if n["state"] == "pending" and self.elapsed() > n["time"] + self.tolerance:
                n["state"] = "miss"
        self.finished = not self.notes or self.elapsed() > self.notes[-1]["time"] + .75

    def hit(self, midi):
        self.tick()
        candidates = [n for n in self.notes if n["state"] == "pending" and abs(n["time"]-self.elapsed()) <= self.tolerance]
        if not candidates:
            self.extra += 1
            return "Fuera de tiempo"
        target = min(candidates, key=lambda n: abs(n["time"]-self.elapsed()))
        if target["midi"] != midi:
            self.extra += 1
            return "Otra nota · inténtalo de nuevo"
        target["state"] = "hit"
        return f"Bien · {(self.elapsed()-target['time'])*1000:+.0f} ms"

    def score(self):
        return round(100 * sum(n["state"] == "hit" for n in self.notes) / max(1, len(self.notes) + self.extra))

    def snapshot(self):
        self.tick()
        return dict(elapsed=self.elapsed(), finished=self.finished, score=self.score(), extra=self.extra, notes=[dict(n) for n in self.notes])
