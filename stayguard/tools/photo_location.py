"""Read the GPS location stored in a photo. Many listings have none."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, UnidentifiedImageError

from .. import config
from ..schemas import ToolResult
from ..state import InvestigationState

_GPS_IFD = 0x8825


def _ratio(value) -> float:
    if isinstance(value, tuple) and len(value) == 2 and value[1]:
        return float(value[0]) / float(value[1])
    return float(value)


def _degrees(dms, ref: str) -> float | None:
    try:
        degrees = _ratio(dms[0]) + _ratio(dms[1]) / 60 + _ratio(dms[2]) / 3600
    except (TypeError, ValueError, IndexError, ZeroDivisionError):
        return None
    if str(ref).upper() in {"S", "W"}:
        degrees = -degrees
    return degrees


def gps_from_image(path: Path) -> tuple[float, float] | None:
    with Image.open(path) as image:
        exif = image.getexif()
        gps = exif.get_ifd(_GPS_IFD) if exif else {}
    if not gps:
        return None
    lat = _degrees(gps.get(2), gps.get(1, "N"))
    lon = _degrees(gps.get(4), gps.get(3, "E"))
    if lat is None or lon is None:
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return lat, lon


def read_photo_location(state: InvestigationState, image_id: str) -> dict:
    """Return the photo's stored coordinates. Never raises and never calls the network."""
    try:
        raw = state.images.get(image_id)
        if not raw or not Path(raw).is_file():
            return ToolResult(ok=False, error=f"unknown image_id: {image_id}").model_dump()
        try:
            point = gps_from_image(Path(raw))
        except (UnidentifiedImageError, OSError) as exc:
            return ToolResult(ok=False, error=f"could not read photo: {exc}").model_dump()
        if point is None:
            return ToolResult(
                ok=True,
                data={"has_location": False, "lat": None, "lon": None},
                cached=config.replay(),
            ).model_dump()
        lat, lon = point
        return ToolResult(
            ok=True,
            data={"has_location": True, "lat": lat, "lon": lon},
            cached=config.replay(),
        ).model_dump()
    except Exception as exc:  # noqa: BLE001
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}").model_dump()
