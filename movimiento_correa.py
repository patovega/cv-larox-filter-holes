import sys, glob, json, cv2
import numpy as np

video = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob("data/12022026/*.mp4"))[0]
r = json.load(open("config.json", encoding="utf-8"))["roi_correa"]
cap = cv2.VideoCapture(video)
fps = cap.get(cv2.CAP_PROP_FPS)
prev, sig = None, []
while True:
    ok, f = cap.read()
    if not ok: break
    g = cv2.GaussianBlur(cv2.cvtColor(f[r["y1"]:r["y2"], r["x1"]:r["x2"]], cv2.COLOR_BGR2GRAY), (5,5), 0)
    sig.append(0 if prev is None else float(np.mean(cv2.absdiff(g, prev))))
    prev = g
np.save("sig.npy", np.array(sig)); print(fps, len(sig))
