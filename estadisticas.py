"""Genera estadisticas.json (usado por portada.py) a partir de data/signals y movimientos.json.
Cada archivo de 10 min de video cubre 5 min reales -> tiempo real = tiempo de video * escala_tiempo_real."""
import glob, json
import numpy as np

esc = json.load(open("config.json", encoding="utf-8")).get("escala_tiempo_real", 1.0)
tot = 0.0
for p in glob.glob("data/signals/*.mp4.npy"):
    fps = json.load(open(p + ".json"))["fps"]
    if fps >= 1: tot += len(np.load(p)) / fps          # segundos de video legibles
m = json.load(open("movimientos.json"))
E = {"video_total": tot, "grab": tot * esc, "mov": sum(g["dur"] for g in m), "n": len(m), "videos": 194}
json.dump(E, open("estadisticas.json", "w"))
print({k: round(v, 1) for k, v in E.items()})
