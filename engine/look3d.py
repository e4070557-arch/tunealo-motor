"""Aspecto 3D compartido por todos los motores (Reinicio/Reboot, Tunealo/Junker, polls, multiball, vídeos sueltos).

- shade(sprite): ilumina un sprite RGBA plano como si fuera de plastilina/vinilo: biselado con luz arriba-izquierda,
  oclusión en los bordes, degradado vertical y brillo especular. Se aplica una vez por sprite (cachear fuera).
- post(rgb): acabado de cámara para el fotograma (antes de dibujar HUD y subtítulos): bloom en las luces,
  gradación de color (contraste suave, sombras frías, luces cálidas) y desenfoque tilt-shift arriba/abajo
  que da sensación de maqueta/diorama con profundidad.
Todo con OpenCV en uint8 para que el coste por fotograma sea de pocos ms.
"""
import numpy as np
import cv2
from PIL import Image

LIGHT = (-0.55, -0.83)          # hacia la luz (arriba-izquierda)


def shade(im, strength=1.0, radius=None, spec=0.32):
    """Bisel/volumen sobre un sprite RGBA de PIL. Devuelve un sprite nuevo del mismo tamaño."""
    if im.mode != "RGBA":
        return im
    arr = np.asarray(im)
    a = arr[..., 3].astype(np.float32) / 255.0
    if a.max() <= 0:
        return im
    h, w = a.shape
    r = radius or max(2.0, min(h, w) * 0.016)
    b = cv2.GaussianBlur(a, (0, 0), r)
    gx = cv2.Sobel(b, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(b, cv2.CV_32F, 0, 1, ksize=3)
    s = -(gx * LIGHT[0] + gy * LIGHT[1]) * r * 1.6      # >0 cara a la luz, <0 cara en sombra
    s = np.clip(s, -1, 1)
    ao = np.clip(b * 1.6, 0, 1)                           # 0 en el borde exterior, 1 dentro
    yy = np.linspace(0.10, -0.12, h, dtype=np.float32)[:, None]
    rgb = arr[..., :3].astype(np.float32)
    fac = (1.0 + yy * strength) * (0.80 + 0.20 * ao) * (1.0 - 0.30 * strength * np.clip(-s, 0, 1))
    rgb = rgb * fac[..., None]
    hi = (np.clip(s, 0, 1) ** 1.6) * strength
    rgb += (255.0 - rgb) * (hi * spec)[..., None]
    out = np.dstack([np.clip(rgb, 0, 255), arr[..., 3:4].astype(np.float32)]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def _grade_lut():
    x = np.arange(256, dtype=np.float32) / 255.0
    s = x + 0.12 * (x - x * x) * (x - 0.5) * 4   # S suave
    s = np.clip(0.5 + (s - 0.5) * 1.07, 0, 1)
    sh = (1 - x) ** 2
    hl = x ** 2
    r = np.clip(s + 0.025 * hl - 0.015 * sh, 0, 1)
    g = np.clip(s + 0.008 * hl, 0, 1)
    bl = np.clip(s - 0.02 * hl + 0.03 * sh, 0, 1)
    return [(c * 255).astype(np.uint8) for c in (r, g, bl)]


_LUT = _grade_lut()
_MASK = {}


def _tilt_mask(h, w, top=0.17, bot=0.82):
    k = (h, w, top, bot)
    if k not in _MASK:
        y = np.linspace(0, 1, h, dtype=np.float32)
        m = np.clip((top - y) / top, 0, 1) ** 1.4 + np.clip((y - bot) / (1 - bot), 0, 1) ** 1.4
        _MASK[k] = (np.clip(m, 0, 1) * 255).astype(np.uint8)[:, None].repeat(w, 1)
    return _MASK[k]


def post(rgb, bloom=0.4, tilt=True, grade=True):
    """rgb: np.uint8 HxWx3 (o PIL RGB). Devuelve np.uint8 HxWx3."""
    arr = np.asarray(rgb)
    if arr.shape[-1] == 4:
        arr = arr[..., :3]
    arr = np.ascontiguousarray(arr)
    h, w = arr.shape[:2]
    small = cv2.resize(arr, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    if tilt:
        far = cv2.GaussianBlur(small, (0, 0), 2.2)
        far = cv2.resize(far, (w, h), interpolation=cv2.INTER_LINEAR)
        m = _tilt_mask(h, w)
        m3 = cv2.merge([m, m, m])
        arr = (arr.astype(np.uint16) * (255 - m3) + far.astype(np.uint16) * m3) // 255
        arr = arr.astype(np.uint8)
    if bloom > 0:
        br = cv2.subtract(small, (190, 190, 190, 0))
        br = cv2.GaussianBlur(br, (0, 0), 9)
        br = cv2.resize(br, (w, h), interpolation=cv2.INTER_LINEAR)
        arr = cv2.addWeighted(arr, 1.0, br, bloom * 2.2, 0)
    if grade:
        r, g, b = cv2.split(arr)
        arr = cv2.merge([cv2.LUT(r, _LUT[0]), cv2.LUT(g, _LUT[1]), cv2.LUT(b, _LUT[2])])
    return arr
