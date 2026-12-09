# cv-larox-filter-holes

> **Para Claude (agente de código):** este README es para que puedas descargar, configurar y ejecutar el proyecto en un PC nuevo sin contexto previo. Léelo completo antes de ejecutar nada. El usuario habla español.

## Qué hace el proyecto

Cámara fija sobre un **filtro Larox**. Se detecta cuándo se mueve la **tela (correa)** del filtro con visión por computador (OpenCV) y se arma un **timelapse solo con los tramos en movimiento**, con:

- ROI de la tela ampliado 2x en un recuadro (negro, borde blanco) y el resto de la imagen en blanco y negro.
- Debajo del zoom: hora de inicio, fin y duración de cada movimiento.
- Al cambiar de video de origen: 3 s con la fecha/hora de inicio de ese video en verde lima.
- Movimientos cortos (< 5 s de video) destacados en naranja, con 5 s antes y 5 s después.
- Dos portadas de 5 s: estadísticas generales y explicación del algoritmo.

Resultado final: `video/output/timelapse_correa.mp4` (~6 min, ~400 MB, 1280×720, 30 fps, 10x).

## Algoritmo de detección (clásico, sin modelo entrenado)

Diferencia entre cuadros consecutivos sobre el ROI: recorte → gris → suavizado gaussiano 5×5 → `absdiff` con el cuadro anterior → promedio → media móvil de 1 s → umbral `0.5` = tela en movimiento. Pausas < 10 s se unen; tramos < 1 s se descartan. Un movimiento cortado en el borde entre dos archivos consecutivos se une en un solo evento.

## Qué hay en el repo y qué NO

El repo solo tiene código y configuración. El `.gitignore` excluye `*.mp4`, `*.zip`, `data/`, `video/`, `*.npy`, imágenes de vista previa y logs. **Nunca hagas commit de videos ni de `data/`.**

| Archivo | Rol |
|---|---|
| `config.json` | ROI (`roi_correa`), recuadro del zoom (`zona_ampliada`, `zoom`) y `escala_tiempo_real` |
| `analizar_zips.py` | Etapa 1: señal de movimiento por video → `data/signals/*.npy` |
| `armar_timelapse.py` | Etapa 2: detecta movimientos → `movimientos.json`, genera clips intermedios |
| `estadisticas.py` | Genera `estadisticas.json` (lo usa la portada) |
| `roi_correa.py` | Dibuja el ROI sobre el primer frame → `roi_frame.png`, `roi_crop.png` |
| `portada.py` | Genera las dos portadas (`portada_preview.png`, `portada2_preview.png`) |
| `ensamblar.py` | Etapa final: portadas + clips + textos → `video/output/timelapse_correa.mp4` |
| `zoom_roi.py`, `frame_ejes.py`, `movimiento_correa.py` | Utilidades sueltas (zoom de un video, ejes en píxeles, señal de un video) |
| `movimientos.json`, `estadisticas.json` | Resultados pequeños, sí versionados (horas de cada movimiento) |

## Instalación en otro PC

```bash
git clone https://github.com/patovega/cv-larox-filter-holes.git
cd cv-larox-filter-holes
pip install opencv-python numpy pillow
```

- Python 3.10+. Funciona en Windows (probado); en Linux/macOS la portada busca una fuente DejaVu/Arial (ver `portada.py`).
- **No hay `ffmpeg`**: el video se escribe con OpenCV (códec `mp4v`). No lo necesitas.
- En Windows, si `python` abre la Microsoft Store, usa la ruta completa del intérprete real (p. ej. `C:\Users\<usuario>\AppData\Local\Python\bin\python.exe`).

## Datos de entrada (no están en el repo)

Pídele al usuario los zips y colócalos así:

```
data/zipped/12022026-...-001.zip ... -015.zip     # 15 zips, ~31 GB, 194 videos .mp4
```

- Cada video: 1280×720, 15 fps, ~10 min (≈9000 cuadros).
- `20261202_080910.mp4` está **truncado** dentro del zip (sin índice `moov`): es ilegible y el código lo omite (`fps < 1`). Es esperado; no lo "arregles".
- Los scripts leen los videos **directo desde los zips**, uno a la vez, a una carpeta temporal (`%TEMP%/larox_tmp` y `%TEMP%/larox_clips`). Necesitas ~5 GB libres; **no descomprimas los zips completos** (≈31 GB).

## Cómo ejecutar (en orden)

Ejecuta desde la raíz del repo. **No uses `python -I`** en `ensamblar.py` (importa `armar_timelapse` del mismo directorio).

```bash
python analizar_zips.py 6            # 1) señal por video (6 procesos); ~45 min con 6 procesos; reanudable
python armar_timelapse.py 10         # 2) detecta + clips (STEP=10 → 10x); --solo-detectar para solo ver movimientos.json
python estadisticas.py               # 3) estadisticas.json
python roi_correa.py                 # 4) roi_frame.png para la portada 2
python portada.py                    # 5) portadas
python ensamblar.py                  # 6) video final con portadas
```

- La etapa 1 omite videos cuya señal ya existe en `data/signals/`, así que se puede interrumpir y retomar.
- El paso 2 escribe un `timelapse_correa.mp4` simple (sin portadas); el paso 6 lo **reemplaza** por la versión final.
- Los clips del paso 2 son caché en `%TEMP%/larox_clips`. Si cambias parámetros (ROI, `STEP`, umbral, padding), borra esa carpeta antes de repetir.
- Para solo cambiar textos/portadas basta repetir 3→6 (los clips ya existen).

## Parámetros clave

En `armar_timelapse.py`: `UMBRAL=0.5`, `MIN_DUR=1.0`, `UNIR_GAP=10.0`, `CORTO=5.0`, `PAD=5.0`, `STEP` (argumento, por defecto 10), `OUT_FPS=30`. En `config.json`: ROI actual `(595,200)–(819,335)` en un frame de 1280×720.

## Cosas no obvias (importante)

1. **Tiempo real = tiempo de video × 0.5** (`escala_tiempo_real` en `config.json`). Cada video dura 10 min pero los nombres avanzan de a 5 min: cada archivo cubre ~5 min reales. Por eso 193 videos legibles = 32,2 h de video = **16,1 h reales**. Todas las horas y duraciones que se muestran ya están en tiempo real.
2. **Los videos no se traslapan en contenido**, aunque los nombres sí avanzan de a 5 min con archivos de 10 min. No deduplicar por hora: un movimiento puede quedar partido entre dos archivos consecutivos (por nombre) y se une.
3. **La hora de un movimiento** = hora del nombre del archivo (`AAAAMMDD_HHMMSS`) + (segundo dentro del video × 0.5). No se pudo contrastar con un reloj real; la cámara no trae timestamp en la imagen ni en los metadatos mp4.
4. Hay 90 movimientos (~1 h reales en total), casi todos de ~37 s reales (75 s de video). Dos son muy largos (~4 min reales, a las 21:51 y 05:40) y es una marcha continua, no varios fusionados.
5. Los picos de ~1 s que aparecen al bajar `MIN_DUR` parecen artefactos de imagen, no movimiento real; por eso casi todos se funden con eventos grandes. Solo uno queda aislado (21:09:16) y se destaca como "MOVIMIENTO CORTO".
6. En `portada.py` hay valores fijos a mano: `194` videos, `29,1 GB`, inicio `01-12-2026 16:04:05` y fin `02-12-2026 08:14:10`. Si cambian los datos, actualízalos.
7. Las portadas usan PIL (acentos); los textos sobre el video usan `cv2.putText` (sin acentos, por eso "Duracion").
8. El disco puede llenarse: si ves `Failed to write frame` o `Insufficient memory`, libera espacio y borra los clips parciales antes de repetir.

## Git

Remoto: `https://github.com/patovega/cv-larox-filter-holes` (público), rama `main`. Con `gh` instalado y autenticado (`gh auth login`, flujo con código en el navegador) puedes hacer `git push` normalmente. No hagas commit ni push sin que el usuario lo pida.
