import sys, json, cv2
import numpy as np

src = sys.argv[1] if len(sys.argv) > 1 else "video/output/correa_movimiento.mp4"
dst = sys.argv[2] if len(sys.argv) > 2 else "video/output/correa_zoom.mp4"
vel = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0  # velocidad de reproducción
cfg = json.load(open("config.json", encoding="utf-8"))
r, z = cfg["roi_correa"], cfg["zona_ampliada"]
zw, zh = z["x2"] - z["x1"], z["y2"] - z["y1"]
rw, rh = r["x2"] - r["x1"], r["y2"] - r["y1"]

# Ampliación manteniendo proporción, centrada en la zona
k = z.get("zoom", min(zw / rw, zh / rh))
nw, nh = int(rw * k), int(rh * k)
ox, oy = z["x1"] + (zw - nw) // 2, z["y1"] + (zh - nh) // 2

def procesar(f):
    out = cv2.cvtColor(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    out[r["y1"]:r["y2"], r["x1"]:r["x2"]] = f[r["y1"]:r["y2"], r["x1"]:r["x2"]]  # ROI a color
    cv2.rectangle(out, (r["x1"], r["y1"]), (r["x2"], r["y2"]), (0, 0, 255), 2)
    # zona ampliada: marco negro con borde blanco
    cv2.rectangle(out, (z["x1"], z["y1"]), (z["x2"], z["y2"]), (0, 0, 0), -1)
    zoom = cv2.resize(f[r["y1"]:r["y2"], r["x1"]:r["x2"]], (nw, nh), interpolation=cv2.INTER_CUBIC)
    out[oy:oy + nh, ox:ox + nw] = zoom
    cv2.rectangle(out, (ox, oy), (ox + nw, oy + nh), (0, 0, 255), 2)
    cv2.rectangle(out, (z["x1"], z["y1"]), (z["x2"], z["y2"]), (255, 255, 255), 2)
    return out

cap = cv2.VideoCapture(src)
fps, w, h = cap.get(5), int(cap.get(3)), int(cap.get(4))
wr = cv2.VideoWriter(dst, cv2.VideoWriter_fourcc(*"mp4v"), fps * vel, (w, h))
first = True
while True:
    ok, f = cap.read()
    if not ok: break
    o = procesar(f)
    if first:
        cv2.imwrite("zoom_preview.png", o); first = False
    wr.write(o)
wr.release()
print("OK", dst)
