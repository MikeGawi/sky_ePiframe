"""The picture of the Moon in its phase: the bundled photo of the full Moon
(``data/moon.jpg``, NASA SVS) with the unlit part darkened up to the
terminator (an ellipse across the disc). Shared by the Moon tile and the star
map.

Seen from the north the lit side is on the right while the Moon waxes; from the
south of the equator the Moon is upside down (turned by 180 degrees).
"""

import math
from functools import cache
from pathlib import Path

from PIL import Image, ImageDraw

Color = tuple[int, int, int]

MOON_FILE = Path(__file__).with_name("data") / "moon.jpg"
EARTHSHINE = 0.12  # the brightness of the unlit part
SMOOTH = 4  # the edges are drawn this many times bigger, then made smaller
EXACT_PHASE = 7.0  # degrees of the elongation around a new, quarter, full Moon


@cache
def _photo() -> Image.Image:
    with Image.open(MOON_FILE) as photo:
        return photo.convert("L")


def phase_index(elongation: float) -> int:
    """0 the new Moon, 2 the first quarter, 4 full, 6 the last quarter: within
    :data:`EXACT_PHASE` degrees (about 14 hours) of them; between them 1, 3, 5
    and 7 (the crescents and the gibbous Moon)."""
    nearest = round(elongation / 90) % 4
    if abs((elongation - nearest * 90 + 180) % 360 - 180) < EXACT_PHASE:
        return nearest * 2
    return int(elongation // 90) * 2 + 1


def lit_mask(size: int, elongation: float) -> Image.Image:
    """White where the disc is lit (seen from the north)."""
    big = size * SMOOTH
    mask = Image.new("L", (big, big), 0)
    draw = ImageDraw.Draw(mask)
    radius = big / 2
    terminator = math.cos(math.radians(elongation))
    for row in range(big):
        y = (row + 0.5 - radius) / radius
        half = math.sqrt(max(0.0, 1 - y * y))
        if elongation < 180:  # waxing: lit on the right
            start, end = terminator * half, half
        else:
            start, end = -half, -terminator * half
        if end > start:
            draw.line(
                [(radius + start * radius, row), (radius + end * radius, row)], 255
            )
    return mask.resize((size, size), Image.Resampling.BOX)


def disc_mask(size: int) -> Image.Image:
    big = size * SMOOTH
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, big - 1, big - 1), 255)
    return mask.resize((size, size), Image.Resampling.BOX)


def moon_picture(
    size: int, elongation: float, *, south: bool = False, ground: Color = (0, 0, 0)
) -> Image.Image:
    """The Moon of ``elongation`` (:func:`astro.elongation`) in a square of
    ``size`` pixels on ``ground``."""
    photo = _photo().resize((size, size), Image.Resampling.LANCZOS)
    dark = photo.point(lambda value: round(value * EARTHSHINE))
    phase = Image.composite(photo, dark, lit_mask(size, elongation))
    picture = Image.new("RGB", (size, size), ground)
    picture.paste(phase.convert("RGB"), (0, 0), disc_mask(size))
    return picture.rotate(180) if south else picture
