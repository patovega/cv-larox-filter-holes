import sys, glob, cv2
import numpy as np

video = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob("data/12022026/*.mp4"))[0]
paso = 100  # separación de marcas en píxeles

cap = cv2.VideoCapture(video)
ok, frame = cap.read()
cap.release()
if not ok:
    sys.exit(f"No se pudo leer {video}")

h, w = frame.shape[:2]
print(f"{video}: ancho (x) = 0..{w-1}, alto (y) = 0..{h-1}")

# Margen para dibujar los ejes: izquierda y arriba
mx, my = 60, 35
canvas = np.full((h + my, w + mx, 3), 255, np.uint8)
canvas[my:, mx:] = frame

font = cv2.FONT_HERSHEY_SIMPLEX
for x in range(0, w, paso):
    cv2.line(canvas, (mx + x, my - 8), (mx + x, my), (0, 0, 0), 1)
    cv2.putText(canvas, str(x), (mx + x - 12, my - 12), font, 0.4, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.line(canvas, (mx + x, my), (mx + x, my + h), (0, 255, 255), 1)  # grilla
for y in range(0, h, paso):
    cv2.line(canvas, (mx - 8, my + y), (mx, my + y), (0, 0, 0), 1)
    cv2.putText(canvas, str(y), (5, my + y + 4), font, 0.4, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.line(canvas, (mx, my + y), (mx + w, my + y), (0, 255, 255), 1)
cv2.putText(canvas, "x", (mx - 25, my - 12), font, 0.5, (0, 0, 255), 1, cv2.LINE_AA)
cv2.putText(canvas, "y", (8, my - 12), font, 0.5, (255, 0, 0), 1, cv2.LINE_AA)

cv2.imwrite("frame_ejes.png", canvas)
print("Guardado frame_ejes.png")
