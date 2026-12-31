"""The Moon tile: the picture of the phase with its name and, as the room
allows, the lit part, the moonrise and the moonset of today and the next full
and new Moon (the tile's ``show`` setting picks which).

A wide tile puts the picture on the left and the lines on the right, a tall one
the picture on top; a square one has the picture with the name (and what else
fits) under it.
"""

from dataclasses import dataclass
from datetime import datetime

from epiframe import fonts
from epiframe.tiles.model import Tile
from epiframe.tiles.names import date_text, time_text
from epiframe.tiles.paint import MIN_TEXT, SPACING, Box, Painter

from . import astro, names
from .moon import disc_mask, moon_picture, phase_index

SHOWN = ("lit", "rise", "phases")  # the choices of the tile's "show"
NO_TIME = "\u2013"  # an en dash
RISE, SET = "\uf0c9", "\uf0ca"  # moonrise and moonset of the Weather Icons
WIDE, TALL = 1.4, 1.3  # the side ratios of a wide and of a tall tile
LARGEST = 0.2  # the biggest text, of the tile's inner height
PICTURE = {"wide": 0.4, "tall": 0.55, "square": 0.62}  # of the width / height


@dataclass(frozen=True)
class MoonNow:
    """The Moon at ``now`` over a place."""

    now: datetime
    elongation: float
    lit: float  # 0-1
    rise_set: astro.RiseSet
    full: datetime
    new: datetime

    @classmethod
    def at(cls, now: datetime, place: astro.Place) -> "MoonNow":
        return cls(
            now,
            astro.elongation(now),
            astro.illumination(now),
            astro.moon_rise_set(now.date(), place, now),
            astro.next_phase(now, 180),
            astro.next_phase(now, 0),
        )

    @property
    def phase(self) -> int:
        return phase_index(self.elongation)

    @property
    def percent(self) -> int:
        return round(self.lit * 100)


def texts(moon: MoonNow, language: str, shown: set[str]) -> list[str]:
    """The lines of the tile: the name of the phase first."""
    phases = names.words(names.PHASES, language)
    lines = [phases[moon.phase]]
    if "lit" in shown:
        lines.append(names.word(names.LIT, language).format(percent=moon.percent))
    if "rise" in shown:
        lines.append(_rise_set(moon))
    if "phases" in shown:
        lines += _coming(moon, language)
    return lines


def _clock(moon: MoonNow, when: datetime | None) -> str:
    return time_text(when.astimezone(moon.now.tzinfo)) if when else NO_TIME


def _rise_set(moon: MoonNow) -> str:
    rise, set_ = _clock(moon, moon.rise_set.rise), _clock(moon, moon.rise_set.set)
    return f"{RISE} {rise}  {SET} {set_}"


def _coming(moon: MoonNow, language: str) -> list[str]:
    """The next full and new Moon, the sooner first."""
    phases = names.words(names.PHASES, language)
    coming = sorted(((moon.full, phases[4]), (moon.new, phases[0])))
    zone = moon.now.tzinfo
    return [
        f"{name} {date_text(when.astimezone(zone).date(), language)}"
        for when, name in coming
    ]


def _fitting(lines: list[str], box: Box, largest: int) -> tuple[list[str], int]:
    """The lines that fit in ``box`` and their size, at most ``largest``: as
    big as the longest one fits its width; the last ones go when even the
    smallest text is too high for all of them (none: the box is too low)."""
    left, top, right, bottom = box
    height = bottom - top
    while lines:
        count = len(lines)
        size = min(largest, int(height / (count + (count - 1) * SPACING)))
        if size >= MIN_TEXT:
            return lines, max(
                MIN_TEXT, min(size, _wide_enough(lines, size, right - left))
            )
        lines = lines[:-1]
    return [], 0


def _wide_enough(lines: list[str], size: int, width: int) -> int:
    """The size at which the longest of ``lines`` (the first bold) fits."""
    longest = max(
        fonts.text_font(size, number == 0).getlength(line)
        for number, line in enumerate(lines)
    )
    return size if longest <= width else int(size * width / longest)


class MoonPainter:
    def __init__(self, tile: Tile, moon: MoonNow, *, south: bool) -> None:
        self.tile = tile
        self.moon = moon
        self.south = south
        self.painter = Painter(tile)

    def draw(self) -> None:
        painter = self.painter
        painter.card()
        left, top, right, bottom = painter.inner
        width, height = right - left, bottom - top
        shown = set(self.tile.settings.get("show", ",".join(SHOWN)).split(","))
        lines = texts(self.moon, self.tile.language, shown)
        largest, gap = round(height * LARGEST), painter.padding
        if width >= WIDE * height:
            side = min(height, round(width * PICTURE["wide"]))
            self._picture((left, top, left + side, bottom))
            self._lines((left + side + gap, top, right, bottom), lines, largest)
        elif height >= TALL * width:
            side = min(width, round(height * PICTURE["tall"]))
            self._picture((left, top, right, top + side))
            self._lines((left, top + side + gap, right, bottom), lines, largest)
        else:
            side = round(height * PICTURE["square"])
            self._picture((left, top, right, top + side))
            box = (left, top + side + gap // 2, right, bottom)
            self._lines(box, lines[:2], largest, center=True)

    def _picture(self, box: Box) -> None:
        left, top, right, bottom = box
        side = min(right - left, bottom - top)
        x, y = left + (right - left - side) // 2, top + (bottom - top - side) // 2
        picture = moon_picture(side, self.moon.elongation, south=self.south)
        self.tile.image.paste(picture, (x, y), disc_mask(side))
        self.tile.pictures.append((x, y, x + side, y + side))  # dithered like the photo

    def _lines(
        self, box: Box, lines: list[str], largest: int, *, center: bool = False
    ) -> None:
        """The lines (:func:`_fitting`) in the middle of the height of ``box``,
        the first one bold; centred across with ``center``."""
        left, top, right, bottom = box
        lines, size = _fitting(lines, box, largest)
        step = round(size * (1 + SPACING))
        start = top + (bottom - top - step * len(lines) + round(size * SPACING)) // 2
        for number, line in enumerate(lines):
            row = (left, start + number * step, right, start + number * step + size)
            if RISE in line:
                self._rise_set(row, line, size)
            elif center:
                self.painter.fit(row, line, bold=number == 0, largest=size)
            else:
                self.painter.lines(row, [line], size, bold=number == 0)

    def _rise_set(self, row: Box, line: str, size: int) -> None:
        """The moonrise and moonset line: its icons from the icon font."""
        x, middle = float(row[0]), (row[1] + row[3]) / 2
        for part in line.split():
            if part in (RISE, SET):
                box = self.painter.icon((x + size * 0.6, middle), part, size)
                x = box[2] + size * 0.15
            else:
                box = self.painter.text((x, middle), part, size, anchor="lm")
                x = box[2] + size * 0.6
