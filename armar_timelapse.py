"""Etapa 2: detecta los movimientos de la correa desde data/signals y arma el timelapse
(solo los tramos con movimiento, con ROI ampliado y hora de inicio/fin/duración)."""
import glob, json, os, sys, tempfile, zipfile
from datetime import datetime, timedelta
from multiprocessing import Pool
import cv2
import numpy as np

STEP = int(sys.argv[1]) if len(sys.argv) > 1 else 10      # 1 de cada STEP frames
OUT_FPS = 30
UMBRAL, MIN_DUR, UNIR_GAP = 0.5, 1.0, 10.0
CORTO, PAD = 5.0, 5.0   # movimientos < CORTO s se destacan y llevan PAD s antes y después               # señal, s, s
SCRATCH = os.path.join(tempfile.gettempdir(), "larox_clips")  # clips intermedios (cache)
CFG = json.load(open("config.json", encoding="utf-8"))
ESC = CFG.get("escala_tiempo_real", 1.0)   # tiempo real = tiempo de video * ESC (cada archivo de 10 min cubre 5 min reales)
R, Z = CFG["roi_correa"], CFG["zona_ampliada"]

def t0(name):  # 20261201_160405.mp4 -> datetime
    return datetime.strptime(name[:15], "%Y%m%d_%H%M%S")

def segmentos(sig, fps):
    m = np.convolve(sig, np.ones(int(fps)) / int(fps), "same") > UMBRAL
    d = np.diff(np.r_[0, m, 0]); st, en = list(np.where(d == 1)[0]), list(np.where(d == -1)[0])
    seg = []
    for a, b in zip(st, en):
        if seg and (a - seg[-1][1]) / fps < UNIR_GAP: seg[-1][1] = b
        else: seg.append([a, b])
    return [(int(a), int(b)) for a, b in seg if (b - a) / fps >= MIN_DUR]

def detectar():
    """Tramos de movimiento por video; si un movimiento queda cortado en el borde entre dos videos
    consecutivos (orden por nombre) se unen en un solo evento."""
    vids = sorted(os.path.basename(p)[:-4] for p in glob.glob("data/signals/*.mp4.npy"))
    segs, ultimo = [], None
    for v in vids:
        sig = np.load(f"data/signals/{v}.npy"); fps = json.load(open(f"data/signals/{v}.npy.json"))["fps"]
        if fps < 1 or len(sig) == 0: print("Video ilegible, se omite:", v); ultimo = None; continue
        for a, b in segmentos(sig, fps):
            parte = {"video": v, "a": a, "b": b, "fps": fps}
            if ultimo is not None and a < 2 * fps and ultimo["partes"][-1]["video"] == ultimo_video                and ultimo["partes"][-1]["b"] >= ultimo_n - 2 * ultimo["partes"][-1]["fps"]:
                ultimo["partes"].append(parte)
            else:
                ultimo = {"partes": [parte]}; segs.append(ultimo)
        ultimo_video, ultimo_n = v, len(sig)
        if ultimo is not None and ultimo["partes"][-1]["video"] != v: ultimo = None
    for g in segs:
        p0 = g["partes"][0]
        g["inicio"] = t0(p0["video"]) + timedelta(seconds=p0["a"] / p0["fps"] * ESC)
        g["dur_video"] = sum((p["b"] - p["a"]) / p["fps"] for p in g["partes"])
        g["dur"] = g["dur_video"] * ESC          # duración real
        g["fin"] = g["inicio"] + timedelta(seconds=g["dur"])
        g["archivo"] = p0["video"]
        g["corto"] = g["dur_video"] < CORTO
    return segs

def dibujar(f, corto=False):
    out = cv2.cvtColor(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    roi = f[R["y1"]:R["y2"], R["x1"]:R["x2"]]
    out[R["y1"]:R["y2"], R["x1"]:R["x2"]] = roi
    cv2.rectangle(out, (R["x1"], R["y1"]), (R["x2"], R["y2"]), (0, 0, 255), 2)
    zw, zh = Z["x2"] - Z["x1"], Z["y2"] - Z["y1"]; rw, rh = R["x2"] - R["x1"], R["y2"] - R["y1"]
    k = Z["zoom"]; nw, nh = int(rw * k), int(rh * k)
    ox, oy = Z["x1"] + (zw - nw) // 2, Z["y1"] + (zh - nh) // 2
    cv2.rectangle(out, (Z["x1"], Z["y1"]), (Z["x2"], Z["y2"]), (0, 0, 0), -1)
    out[oy:oy + nh, ox:ox + nw] = cv2.resize(roi, (nw, nh), interpolation=cv2.INTER_CUBIC)
    cv2.rectangle(out, (ox, oy), (ox + nw, oy + nh), (0, 0, 255), 2)
    cv2.rectangle(out, (Z["x1"], Z["y1"]), (Z["x2"], Z["y2"]), (255, 255, 255), 2)
    if corto:
        cv2.rectangle(out, (0, 0), (1279, 719), (0, 165, 255), 10)
        cv2.putText(out, "MOVIMIENTO CORTO", (Z["x1"] + 70, Z["y1"] + 45), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 165, 255), 2, cv2.LINE_AA)
    return out

def trabajo(args):
    sid, video, a, b, zpath, member, corto = args
    os.makedirs(SCRATCH, exist_ok=True)
    clip = f"{SCRATCH}/{sid:04d}_{video}.mp4"
    if os.path.exists(clip): return clip
    tmp = f"{SCRATCH}/src_{os.getpid()}.mp4"
    with zipfile.ZipFile(zpath) as zf, zf.open(member) as s, open(tmp, "wb") as d:
        while chunk := s.read(1 << 22): d.write(chunk)
    cap = cv2.VideoCapture(tmp); cap.set(cv2.CAP_PROP_POS_FRAMES, a)
    wr = cv2.VideoWriter(clip + ".part.mp4", cv2.VideoWriter_fourcc(*"mp4v"), OUT_FPS, (1280, 720))
    for i in range(a, b):
        ok, f = cap.read()
        if not ok: break
        if (i - a) % STEP == 0: wr.write(dibujar(f, corto))
    wr.release(); cap.release(); os.remove(tmp); os.replace(clip + ".part.mp4", clip)
    return clip

def texto(img, inicio, fin, dur, corto=False):
    x1, y1, x2, y2 = Z["x1"], Z["y2"] + 8, Z["x2"], Z["y2"] + 76
    cv2.rectangle(img, (x1, y1), (x2, y2), (0, 0, 0), -1); cv2.rectangle(img, (x1, y1), (x2, y2), (0, 165, 255) if corto else (255, 255, 255), 2)
    for j, t in enumerate([f"Inicio:   {inicio:%Y-%m-%d %H:%M:%S}", f"Fin:      {fin:%Y-%m-%d %H:%M:%S}",
                           f"Duracion: {int(dur // 60)} min {int(dur % 60):02d} s" if dur >= 60 or not corto else f"Duracion: {dur:.1f} s"]):
        cv2.putText(img, t, (x1 + 12, y1 + 22 + j * 21), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)

if __name__ == "__main__":
    segs = detectar()
    json.dump([{**g, "inicio": g["inicio"].isoformat(), "fin": g["fin"].isoformat()} for g in segs],
              open("movimientos.json", "w"), indent=1)
    tot = sum(g["dur_video"] for g in segs)
    print(f"{len(segs)} movimientos, {tot/60:.1f} min de movimiento -> timelapse ~{tot/STEP:.0f}s con STEP={STEP}", flush=True)
    if "--solo-detectar" in sys.argv: sys.exit()
    ubic = {}
    for z in sorted(glob.glob("data/zipped/*.zip")):
        for i in zipfile.ZipFile(z).infolist():
            ubic.setdefault(os.path.basename(i.filename), (z, i.filename))
    def rango(g, p):
        pad = int(PAD * p["fps"]) if g["corto"] else 0
        return max(0, p["a"] - pad), p["b"] + pad
    jobs = [(k, p["video"], *rango(g, p), *ubic[p["video"]], g["corto"]) for k, g in enumerate(segs) for p in g["partes"]]
    with Pool(6) as p:
        clips = p.map(trabajo, jobs, chunksize=1)
    os.makedirs("video/output", exist_ok=True)
    wr = cv2.VideoWriter("video/output/timelapse_correa.mp4", cv2.VideoWriter_fourcc(*"mp4v"), OUT_FPS, (1280, 720))
    c = 0
    for g in segs:
        for _ in g["partes"]:
            cap = cv2.VideoCapture(clips[c]); c += 1
            while True:
                ok, f = cap.read()
                if not ok: break
                texto(f, g["inicio"], g["fin"], g["dur"], g["corto"]); wr.write(f)
    wr.release(); print("listo")
