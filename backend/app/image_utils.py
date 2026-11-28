"""Validate uploaded photos, store a clean copy (see storage.py) and compute checks used for verification."""
import base64
import hashlib
import io
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone

import imagehash
from PIL import Image, ImageFilter, ImageOps, ImageStat, UnidentifiedImageError
from PIL.ExifTags import GPSTAGS, TAGS

from . import storage
from .config import settings

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
# Common phone-screen resolutions; a PNG with one of these sizes and no camera EXIF looks like a screenshot.
SCREEN_SIZES = {(1080, 1920), (1080, 2340), (1080, 2400), (1170, 2532), (1284, 2778), (1179, 2556),
                (1290, 2796), (720, 1600), (1440, 3200), (1366, 768), (1920, 1080), (2560, 1440)}


class ImageError(ValueError):
    pass


@dataclass
class SavedImage:
    image_id: str
    path: str               # storage URI, e.g. s3://grievance-images/2026/11/IMG-AB12CD34EF.jpg
    sha256: str
    phash: str
    width: int
    height: int
    captured_at: datetime | None
    exif_lat: float | None
    exif_lng: float | None
    has_camera_exif: bool
    blur_score: float
    brightness: float
    looks_like_screenshot_hint: bool
    ai_data_url: str        # resized JPEG as data URL for the AI call


def _exif(img: Image.Image) -> tuple[dict, dict]:
    raw = img.getexif()
    tags = {TAGS.get(k, k): v for k, v in raw.items()}
    try:
        exif_ifd = raw.get_ifd(0x8769)
        tags.update({TAGS.get(k, k): v for k, v in exif_ifd.items()})
    except Exception:
        pass
    gps = {}
    try:
        gps_ifd = raw.get_ifd(0x8825)
        gps = {GPSTAGS.get(k, k): v for k, v in gps_ifd.items()}
    except Exception:
        pass
    return tags, gps


def _gps_to_deg(vals, ref) -> float | None:
    try:
        d, m, s = (float(v) for v in vals)
        deg = d + m / 60 + s / 3600
        return -deg if ref in ("S", "W") else deg
    except Exception:
        return None


def _captured_at(tags: dict) -> datetime | None:
    v = tags.get("DateTimeOriginal") or tags.get("DateTime")
    if not v:
        return None
    try:
        # EXIF time has no zone; assume IST (phones in India)
        from zoneinfo import ZoneInfo
        return datetime.strptime(str(v), "%Y:%m:%d %H:%M:%S").replace(tzinfo=ZoneInfo("Asia/Kolkata"))
    except Exception:
        return None


def process_and_save(data: bytes) -> SavedImage:
    if len(data) > settings.max_image_mb * 1024 * 1024:
        raise ImageError(f"Photo is larger than {settings.max_image_mb:g} MB.")
    try:
        img = Image.open(io.BytesIO(data))
        fmt = img.format
        img.load()
    except (UnidentifiedImageError, OSError):
        raise ImageError("File is not a readable image.")
    if fmt not in ALLOWED_FORMATS:
        raise ImageError("Only JPEG, PNG or WEBP photos are allowed.")

    tags, gps = _exif(img)
    exif_lat = exif_lng = None
    if gps.get("GPSLatitude") and gps.get("GPSLongitude"):
        exif_lat = _gps_to_deg(gps["GPSLatitude"], gps.get("GPSLatitudeRef", "N"))
        exif_lng = _gps_to_deg(gps["GPSLongitude"], gps.get("GPSLongitudeRef", "E"))
    has_camera_exif = bool(tags.get("Make") or tags.get("Model"))
    captured_at = _captured_at(tags)

    img = ImageOps.exif_transpose(img).convert("RGB")
    w, h = img.size

    # Quality: edge variance (low = blurry) and mean brightness (0..1)
    gray = img.convert("L")
    small = gray.copy()
    small.thumbnail((800, 800))
    blur_score = float(ImageStat.Stat(small.filter(ImageFilter.FIND_EDGES)).var[0])
    brightness = float(ImageStat.Stat(small).mean[0]) / 255.0

    screenshot_hint = (fmt == "PNG" and not has_camera_exif) or (
        (w, h) in SCREEN_SIZES or (h, w) in SCREEN_SIZES) and not has_camera_exif

    # Store a clean re-encoded JPEG (drops EXIF/location metadata from the stored file)
    now = datetime.now(timezone.utc)
    image_id = "IMG-" + secrets.token_hex(5).upper()
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=88)
    uri = storage.put(f"{now:%Y}/{now:%m}/{image_id}.jpg", buf.getvalue())

    # Smaller copy for the AI call
    ai = img.copy()
    ai.thumbnail((1280, 1280))
    abuf = io.BytesIO()
    ai.save(abuf, "JPEG", quality=85)
    data_url = "data:image/jpeg;base64," + base64.b64encode(abuf.getvalue()).decode()

    return SavedImage(
        image_id=image_id,
        path=uri,
        sha256=hashlib.sha256(data).hexdigest(),
        phash=str(imagehash.phash(img)),
        width=w, height=h,
        captured_at=captured_at, exif_lat=exif_lat, exif_lng=exif_lng,
        has_camera_exif=has_camera_exif,
        blur_score=round(blur_score, 1), brightness=round(brightness, 3),
        looks_like_screenshot_hint=bool(screenshot_hint),
        ai_data_url=data_url,
    )


def hamming(a: str, b: str) -> int:
    return imagehash.hex_to_hash(a) - imagehash.hex_to_hash(b)


def is_too_blurry(s: SavedImage) -> bool:
    return s.blur_score < 25


def is_too_dark(s: SavedImage) -> bool:
    return s.brightness < 0.08
