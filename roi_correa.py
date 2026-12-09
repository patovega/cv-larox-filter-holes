import sys, glob, json, os, shutil, tempfile, zipfile, cv2

def primer_video_de_zips():
    """Extrae a %TEMP% el primer video (por nombre) que haya dentro de data/zipped/*.zip."""
    cands = [(os.path.basename(i.filename), z, i.filename) for z in sorted(glob.glob("data/zipped/*.zip"))
             for i in zipfile.ZipFile(z).infolist() if i.filename.endswith(".mp4")]
    if not cands: sys.exit("No hay videos en data/zipped/*.zip")
    _, z, member = min(cands)
    dst = os.path.join(tempfile.gettempdir(), "larox_roi.mp4")
    with zipfile.ZipFile(z) as zf, zf.open(member) as s, open(dst, "wb") as d:
        shutil.copyfileobj(s, d, 1 << 22)
    return dst

video = sys.argv[1] if len(sys.argv) > 1 else primer_video_de_zips()
# ROI de la correa del filtro Larox (x1, y1, x2, y2) en píxeles del frame 1280x720
with open("config.json", encoding="utf-8") as f:
    r = json.load(f)["roi_correa"]
X1, Y1, X2, Y2 = r["x1"], r["y1"], r["x2"], r["y2"]

cap = cv2.VideoCapture(video)
ok, frame = cap.read()
cap.release()
if not ok:
    sys.exit(f"No se pudo leer {video}")

cv2.imwrite("roi_crop.png", frame[Y1:Y2, X1:X2])
vis = frame.copy()
cv2.rectangle(vis, (X1, Y1), (X2, Y2), (0, 0, 255), 3)
cv2.putText(vis, f"ROI correa ({X1},{Y1})-({X2},{Y2})", (X1, Y1 - 10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2, cv2.LINE_AA)
cv2.imwrite("roi_frame.png", vis)
print("ROI:", X1, Y1, X2, Y2, "->", X2 - X1, "x", Y2 - Y1)
