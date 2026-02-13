import os
import cv2
import numpy as np
from pathlib import Path
from typing import Optional

DEBUG = os.environ.get("FLOCCARE_DEBUG", "").lower() in ("1", "true", "yes")

# Band-aid path
_BANDAID_IMAGE_PATH = Path(__file__).resolve().parent.parent / "images" / "bandaid.png"
_bandaid_cache: Optional[np.ndarray] = None

# Overlay tuning
BANDAID_SCALE = 1.4
FEATHER_SIGMA = 2.0
SHADOW_ALPHA = 0.25
SHADOW_OFFSET = (4, 5)


# =========================================================
# DETECTION (Skin + Red wound detection — production stable)
# =========================================================

def detect_wound(bgr: np.ndarray) -> Optional[tuple]:
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

    # Skin mask
    lower_skin = np.array([0, 20, 70])
    upper_skin = np.array([20, 170, 255])
    skin_mask = cv2.inRange(hsv, lower_skin, upper_skin)

    kernel = np.ones((5, 5), np.uint8)
    skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_CLOSE, kernel, iterations=3)
    skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_OPEN, kernel, iterations=2)

    # Red mask
    lower_red1 = np.array([0, 70, 50])
    upper_red1 = np.array([10, 255, 255])
    lower_red2 = np.array([170, 70, 50])
    upper_red2 = np.array([180, 255, 255])

    red_mask = cv2.bitwise_or(
        cv2.inRange(hsv, lower_red1, upper_red1),
        cv2.inRange(hsv, lower_red2, upper_red2),
    )

    wound_mask = cv2.bitwise_and(red_mask, skin_mask)

    kernel_small = np.ones((3, 3), np.uint8)
    wound_mask = cv2.morphologyEx(wound_mask, cv2.MORPH_OPEN, kernel_small, iterations=2)
    wound_mask = cv2.morphologyEx(wound_mask, cv2.MORPH_CLOSE, kernel_small, iterations=2)

    contours, _ = cv2.findContours(wound_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    if not contours:
        return None

    valid = []
    for c in contours:
        area = cv2.contourArea(c)
        if 30 < area < 20000:
            valid.append((c, area))

    if not valid:
        return None

    valid.sort(key=lambda x: x[1], reverse=True)
    best = valid[0][0]

    x, y, w, h = cv2.boundingRect(best)

    M = cv2.moments(best)
    if M["m00"] > 0:
        cx = M["m10"] / M["m00"]
        cy = M["m01"] / M["m00"]
    else:
        cx = x + w / 2
        cy = y + h / 2

    angle = 0
    if len(best) >= 5:
        try:
            (_, _), (_, _), angle = cv2.fitEllipse(best)
        except:
            pass

    if DEBUG:
        print(f"[cv] wound at {cx:.1f},{cy:.1f} size={w}x{h}")

    return (float(cx), float(cy), float(w), float(h), float(angle))


# =========================================================
# BAND-AID IMAGE
# =========================================================

def _load_bandaid():
    global _bandaid_cache
    if _bandaid_cache is not None:
        return _bandaid_cache

    if _BANDAID_IMAGE_PATH.exists():
        img = cv2.imread(str(_BANDAID_IMAGE_PATH), cv2.IMREAD_UNCHANGED)
        if img is not None:
            if img.shape[2] == 3:
                alpha = np.ones(img.shape[:2], dtype=np.uint8) * 255
                img = np.dstack([img, alpha])
            _bandaid_cache = img
            return img

    raise RuntimeError("Band-aid image not found!")


# =========================================================
# OVERLAY
# =========================================================

def overlay_bandaid(bgr, center_xy, size_wh, angle):
    cx, cy = center_xy
    wound_w, wound_h = size_wh

    bandaid = _load_bandaid()

    long_side = max(wound_w, wound_h)
    band_w = int(long_side * BANDAID_SCALE)
    band_h = int(band_w * 0.5)

    band_w = max(band_w, 40)
    band_h = max(band_h, 20)

    bandaid = cv2.resize(bandaid, (band_w, band_h))

    if angle != 0:
        M = cv2.getRotationMatrix2D((band_w / 2, band_h / 2), angle, 1.0)
        bandaid = cv2.warpAffine(
            bandaid, M, (band_w, band_h),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(0, 0, 0, 0),
        )

    x = int(cx - band_w / 2)
    y = int(cy - band_h / 2)

    h_img, w_img = bgr.shape[:2]

    x1 = max(0, x)
    y1 = max(0, y)
    x2 = min(w_img, x + band_w)
    y2 = min(h_img, y + band_h)

    band_crop = bandaid[y1 - y:y2 - y, x1 - x:x2 - x]

    roi = bgr[y1:y2, x1:x2]

    alpha = band_crop[:, :, 3] / 255.0
    alpha = np.expand_dims(alpha, axis=2)

    roi[:] = (alpha * band_crop[:, :, :3] + (1 - alpha) * roi).astype(np.uint8)

    return bgr


# =========================================================
# FALLBACK (demo never fails)
# =========================================================

def _fallback(img):
    h, w = img.shape[:2]
    cx, cy = w / 2, h / 2
    size = min(w, h) * 0.2
    return (cx, cy), (size, size), 0


# =========================================================
# MAIN ENTRY
# =========================================================

def process_image(image_path, output_path=None):
    img = cv2.imread(str(image_path))
    if img is None:
        raise ValueError("Image load failed")

    result = img.copy()
    wound_detected = False

    wound = detect_wound(img)

    if wound:
        cx, cy, w, h, angle = wound
        result = overlay_bandaid(result, (cx, cy), (w, h), angle)
        wound_detected = True
    else:
        center, size, angle = _fallback(img)
        result = overlay_bandaid(result, center, size, angle)

    if output_path:
        Path(output_path).parent.mkdir(exist_ok=True, parents=True)
        cv2.imwrite(str(output_path), result)

    return result, wound_detected
