import io
from typing import Tuple
import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError


class InvalidLeafImageError(ValueError):
    """Raised when uploaded file is not a valid readable image."""


def validate_and_preprocess_image(image_bytes: bytes) -> Tuple[np.ndarray, dict]:
    """
    Validates uploaded image bytes, checks resolution and visual clarity (blur/brightness),
    and returns RGB numpy array (224x224) + quality diagnostics.
    """
    if not image_bytes or len(image_bytes) < 512:
        raise InvalidLeafImageError("Uploaded file is empty or too small to be a valid leaf image.")

    try:
        pil_img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except (UnidentifiedImageError, OSError) as exc:
        raise InvalidLeafImageError(f"Unsupported or corrupted image file: {exc}") from exc

    width, height = pil_img.size
    if width < 64 or height < 64:
        raise InvalidLeafImageError(
            f"Image resolution ({width}x{height}) is too low. Upload at least a 64x64 leaf image."
        )

    # Bound working resolution to limit peak RAM spikes on high-megapixel phone photos
    if max(width, height) > 800:
        pil_img.thumbnail((800, 800), Image.Resampling.BILINEAR)

    rgb_full = np.array(pil_img)
    gray = cv2.cvtColor(rgb_full, cv2.COLOR_RGB2GRAY)
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(np.mean(gray))

    # Measure proportion of plant-like hues (green, yellow-green, necrotic brown) in HSV
    hsv = cv2.cvtColor(rgb_full, cv2.COLOR_RGB2HSV)
    plant_mask = (hsv[:, :, 0] >= 12) & (hsv[:, :, 0] <= 95) & (hsv[:, :, 1] >= 25) & (hsv[:, :, 2] >= 25)
    plant_pixel_ratio = float(np.mean(plant_mask))

    is_unclear = blur_score < 22.0 or brightness < 20.0 or brightness > 245.0 or plant_pixel_ratio < 0.08
    unclear_reason = None
    if blur_score < 22.0:
        unclear_reason = "Image is too blurry to inspect leaf lesions reliably."
    elif brightness < 20.0 or brightness > 245.0:
        unclear_reason = "Image lighting is too dark or overexposed."
    elif plant_pixel_ratio < 0.08:
        unclear_reason = "Image does not appear to contain a clear plant leaf."

    resized = cv2.resize(rgb_full, (224, 224), interpolation=cv2.INTER_AREA)
    diagnostics = {
        "width": width,
        "height": height,
        "blur_score": round(blur_score, 2),
        "brightness": round(brightness, 2),
        "plant_pixel_ratio": round(plant_pixel_ratio, 3),
        "is_unclear": is_unclear,
        "unclear_reason": unclear_reason,
    }
    return resized, diagnostics
