"""Genera portada_preview.png (portada negra de 5 s del timelapse) a partir de estadisticas.json."""
import json, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

E = json.load(open("estadisticas.json"))
import os
F = next((p for p in ("C:/Windows/Fonts/segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                      "/System/Library/Fonts/Supplemental/Arial.ttf") if os.path.exists(p)), None)
if F is None: raise SystemExit("No se encontró una fuente TrueType; edita la variable F en portada.py")
t1, t2, t3 = (ImageFont.truetype(F, s) for s in (42, 26, 29))
hm = lambda s: f"{int(s // 3600)} h {int(s % 3600 // 60):02d} min"
prom = E["mov"] / E["n"]

img = Image.new("RGB", (1280, 720), (0, 0, 0)); d = ImageDraw.Draw(img)
def centrado(txt, y, fnt, col=(255, 255, 255)):
    w = d.textlength(txt, font=fnt); d.text(((1280 - w) / 2, y), txt, font=fnt, fill=col)
centrado("Movimientos de la tela del filtro Larox", 40, t1)
centrado("El siguiente video muestra los movimientos de la tela capturados.", 108, t2, (210, 210, 210))
centrado("Se omiten los tiempos en que la tela no se mueve.", 143, t2, (210, 210, 210))
d.line([(200, 200), (1080, 200)], fill=(255, 255, 255), width=2)
filas = [("Videos", str(E["videos"])),
         ("Tamaño", "29,1 GB"),
         ("Inicio de grabaciones", "01-12-2026  16:04:05"),
         ("Fin de grabaciones", "02-12-2026  08:14:10"),
         ("Horas de grabación", f"{E['grab'] / 3600:.1f} h".replace(".", ",") + f"  (el video dura {E['video_total'] / 3600:.1f} h a 15 fps)".replace(".", ",")),
         ("Tiempo con movimiento", hm(E["mov"])),
         ("Tiempo sin movimiento", hm(E["grab"] - E["mov"])),
         ("Un movimiento dura en promedio", f"{int(prom // 60)} min {int(prom % 60):02d} s" if prom >= 60 else f"{prom:.0f} s")]
for j, (k, v) in enumerate(filas):
    y = 218 + j * 55
    col = (255, 165, 0) if j < 5 else (0, 255, 0) if False else (255, 165, 0)
    d.text((190, y), k, font=t3, fill=col)
    d.text((780, y), v, font=t3, fill=(255, 255, 255))
pie = ImageFont.truetype(F, 21)
centrado("Tiempos reales: el video está a 15 fps y dura el doble que el tiempo real de grabación.", 672, pie, (170, 170, 170))
cv2.imwrite("portada_preview.png", cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR))

# ---------- Portada 2: ROI y algoritmo de detección ----------
C = json.load(open("config.json", encoding="utf-8"))["roi_correa"]
h1, b1, b2 = (ImageFont.truetype(F, s) for s in (40, 25, 23))
img = Image.new("RGB", (1280, 720), (0, 0, 0)); d = ImageDraw.Draw(img)
d.text((60, 36), "Detección de movimiento", font=h1, fill=(255, 255, 255))
d.text((60, 100), "Se destaca la región de interés (ROI) para ver daños en la tela.", font=b1, fill=(255, 165, 0))
d.text((60, 150), "El movimiento se detecta con visión por computador (OpenCV),", font=b1, fill=(255, 255, 255))
d.text((60, 182), "mediante el siguiente algoritmo (clásico, sin modelo entrenado):", font=b1, fill=(255, 255, 255))
d.line([(60, 226), (1220, 226)], fill=(255, 255, 255), width=2)
d.text((60, 242), "Diferencia entre cuadros consecutivos (frame differencing) sobre el ROI", font=b1, fill=(255, 165, 0))
pasos = ["1.  Se recorta el ROI de cada cuadro y se pasa a escala de grises.",
         "2.  Suavizado gaussiano (5×5) para reducir el ruido de imagen.",
         "3.  Diferencia absoluta con el cuadro anterior; se promedia sobre el ROI.",
         "4.  Promedio móvil de 1 s: si supera el umbral 0,5, la tela se mueve.",
         "5.  Pausas menores a 10 s se unen en un solo movimiento;",
         "     se descartan los menores a 1 s y los menores a 5 s se destacan."]
for j, t in enumerate(pasos):
    d.text((60, 292 + j * 40), t, font=b2, fill=(235, 235, 235))
d.text((60, 560), f"ROI:  x {C['x1']}–{C['x2']},  y {C['y1']}–{C['y2']}  ({C['x2'] - C['x1']}×{C['y2'] - C['y1']} px)", font=b2, fill=(255, 165, 0))
miniatura = cv2.cvtColor(cv2.resize(cv2.imread("roi_frame.png"), (420, 236)), cv2.COLOR_BGR2RGB)
img.paste(Image.fromarray(miniatura), (800, 400))
d.rectangle([(800, 400), (1220, 636)], outline=(255, 255, 255), width=2)
cv2.imwrite("portada2_preview.png", cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR))
