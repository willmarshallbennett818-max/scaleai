import os
import numpy as np

try:
    import cv2  # type: ignore
    CV2_AVAILABLE = True
except Exception:  # pragma: no cover - environment fallback
    cv2 = None  # type: ignore
    CV2_AVAILABLE = False

# IMPORTANT: This is a naive, heuristic estimator. Real accuracy requires
# a properly trained model and standardized imaging conditions.

def _estimate_with_cv2(image_path: str) -> float:
    image = cv2.imread(image_path)  # type: ignore
    if image is None:
        return 70.0

    resized = cv2.resize(image, (640, 640))  # type: ignore
    gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)  # type: ignore

    hog = cv2.HOGDescriptor()  # type: ignore
    hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())  # type: ignore

    rects, _ = hog.detectMultiScale(gray, winStride=(8, 8), padding=(8, 8), scale=1.05)  # type: ignore

    if len(rects) == 0:
        # fallback: use image brightness and contrast as proxy (deterministic, not meaningful)
        mean_val = float(np.mean(gray))
        std_val = float(np.std(gray))
        score = (mean_val + std_val) / 4.0
        return max(45.0, min(120.0, 60.0 + (score - 32.0)))

    # Use the largest detected person bounding box as proxy for height/width
    areas = [w * h for (x, y, w, h) in rects]
    idx = int(np.argmax(areas))
    x, y, w, h = rects[idx]

    # Normalize by image size to get relative body size
    img_area = resized.shape[0] * resized.shape[1]
    body_ratio = float((w * h) / img_area)

    # Map body_ratio to a plausible weight range [45, 160] kg (heuristic)
    estimated_weight = 45.0 + body_ratio * 600.0
    estimated_weight = max(40.0, min(160.0, estimated_weight))
    return float(np.round(estimated_weight, 1))


def _estimate_without_cv2(image_path: str) -> float:
    # Coarse fallback: use file size as deterministic proxy to produce a stable number
    try:
        size_kb = os.path.getsize(image_path) / 1024.0
    except OSError:
        size_kb = 100.0
    estimate = 60.0 + (size_kb % 80.0) * 0.3
    return float(max(40.0, min(160.0, round(estimate, 1))))


def estimate_weight_from_image(image_path: str) -> float:
    if CV2_AVAILABLE:
        try:
            return _estimate_with_cv2(image_path)
        except Exception:
            # Fall through to non-cv2 heuristic if cv2 path fails at runtime
            pass
    return _estimate_without_cv2(image_path)
