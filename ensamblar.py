"""Ensambla el video final: portada de 5 s + clips de movimiento con texto de inicio/fin/duración.
Al cambiar de video de origen, muestra 3 s la fecha y hora de inicio de ese video en verde lima."""
import os, json, cv2
from datetime import datetime
import armar_timelapse as t

FPS, LIMA = 30, (0, 255, 0)   # BGR
DST, TMP = "video/output/timelapse_correa.mp4", "video/output/timelapse_correa.tmp.mp4"
segs = json.load(open("movimientos.json"))
portadas = [cv2.imread("portada_preview.png"), cv2.imread("portada2_preview.png")]

def etiqueta_video(f, video):
    ini = t.t0(video)
    txt = f"Video: {ini:%Y-%m-%d  %H:%M:%S}"
    cv2.rectangle(f, (770, 12), (1268, 62), (0, 0, 0), -1)
    cv2.rectangle(f, (770, 12), (1268, 62), LIMA, 2)
    cv2.putText(f, txt, (790, 45), cv2.FONT_HERSHEY_SIMPLEX, 0.85, LIMA, 2, cv2.LINE_AA)

os.makedirs(os.path.dirname(DST), exist_ok=True)
wr = cv2.VideoWriter(TMP, cv2.VideoWriter_fourcc(*"mp4v"), FPS, (1280, 720))
for portada in portadas:
    for _ in range(FPS * 5): wr.write(portada)
n = 0
for k, g in enumerate(segs):
    ini, fin = datetime.fromisoformat(g["inicio"]), datetime.fromisoformat(g["fin"])
    for p in g["partes"]:
        cap = cv2.VideoCapture(f"{t.SCRATCH}/{k:04d}_{p['video']}.mp4")
        i = 0
        while True:
            ok, f = cap.read()
            if not ok: break
            t.texto(f, ini, fin, g["dur"], g["corto"])
            if i < FPS * 3: etiqueta_video(f, p["video"])
            wr.write(f); i += 1; n += 1
        cap.release()
wr.release(); os.replace(TMP, DST)
print(n, "frames de movimiento + 2 portadas ->", round((n + FPS * 10) / FPS), "s")
