"""Etapa 1: por cada video dentro de data/zipped/*.zip calcula la señal de movimiento en el ROI
y la guarda en data/signals/<video>.npy. Extrae un video a la vez (poco espacio en disco)."""
import glob, json, os, sys, zipfile, tempfile
from multiprocessing import Pool
import cv2
import numpy as np

SCRATCH = r"C:/Users/patri/AppData/Local/Temp/claude/s/625391431371/scratchpad/tmp"
R = json.load(open("config.json", encoding="utf-8"))["roi_correa"]

def senal(path):
    cap = cv2.VideoCapture(path)
    prev, sig = None, []
    while True:
        ok, f = cap.read()
        if not ok: break
        g = cv2.GaussianBlur(cv2.cvtColor(f[R["y1"]:R["y2"], R["x1"]:R["x2"]], cv2.COLOR_BGR2GRAY), (5, 5), 0)
        sig.append(0.0 if prev is None else float(np.mean(cv2.absdiff(g, prev))))
        prev = g
    return np.array(sig, np.float32), cap.get(cv2.CAP_PROP_FPS)

def tarea(args):
    zpath, member = args
    name = os.path.basename(member)
    out = f"data/signals/{name}.npy"
    if os.path.exists(out): return name
    os.makedirs(SCRATCH, exist_ok=True)
    tmp = os.path.join(SCRATCH, f"{os.getpid()}.mp4")  # nombre propio, no el del zip
    with zipfile.ZipFile(zpath) as zf, zf.open(member) as s, open(tmp, "wb") as d:
        while chunk := s.read(1 << 22): d.write(chunk)
    sig, fps = senal(tmp)
    os.remove(tmp)
    np.save(out, sig)
    json.dump({"fps": fps}, open(out + ".json", "w"))
    return name

if __name__ == "__main__":
    jobs, vistos = [], set()
    for z in sorted(glob.glob("data/zipped/*.zip")):
        for i in zipfile.ZipFile(z).infolist():
            n = os.path.basename(i.filename)
            if i.is_dir() or not n.endswith(".mp4") or n in vistos: continue
            vistos.add(n); jobs.append((z, i.filename))
    print(len(jobs), "videos únicos", flush=True)
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as p:
        for k, n in enumerate(p.imap_unordered(tarea, jobs), 1):
            print(k, n, flush=True)
