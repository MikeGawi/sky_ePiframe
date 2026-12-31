"""The star map: the sky over the place at a moment, a picture of the display's
size (the photo of the source, :meth:`Plugin.fetch_photo`).

Two views: the whole sky in a circle with the zenith in the middle (looking up:
the north at the top, the east on the left, like a planisphere), or one
direction with the horizon at the bottom. Both are stereographic projections
(the shapes of the constellations stay). Drawn: the stars down to a magnitude
(their dots by brightness), the constellation lines, the planets, the Moon in
its phase, the cardinal points and the names: the Moon and the planets first,
then the bright stars, then the constellations, each only where it doesn't
cover another one.

The colors keep to the display: white on black; the lines and the names of the
constellations light gray where the display has grays, else dotted white lines
and white names, the texts without smoothing (nothing to dither); the planets
in the accent color of a color display.
"""

import csv
import itertools
import json
import math
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime
from functools import cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from epiframe import fonts
from epiframe.tiles.names import date_text, time_text
from epiframe.tiles.theme import BLACK, LIGHT_GRAY, WHITE, Color, Palette

from . import astro, names
from .moon import disc_mask, moon_picture

DATA = Path(__file__).with_name("data")
VIEWS = ("sky", "north", "east", "south", "west")
AZIMUTHS = {"north": 0.0, "east": 90.0, "south": 180.0, "west": 270.0}
FACING_ALTITUDE = 35.0  # the middle of a one-direction view
MARGIN = 0.04  # of the shorter side
TEXT = 1 / 38  # the size of the names, of the shorter side
NAMED_UP_TO = 2.3  # the magnitude of the faintest star with its name
DOT = 4  # px between the dots of a dotted line
Box = tuple[int, int, int, int]
Point = tuple[float, float]


@dataclass(frozen=True)
class Star:
    hr: int
    ra: float
    dec: float
    magnitude: float


@cache
def catalogue() -> tuple[Star, ...]:
    with (DATA / "stars.csv").open(encoding="utf-8") as rows:
        return tuple(
            Star(int(hr), float(ra), float(dec), float(magnitude))
            for hr, ra, dec, magnitude in csv.reader(rows)
        )


@cache
def constellation_lines() -> dict[str, list[list[list[float]]]]:
    return dict(json.loads((DATA / "lines.json").read_text(encoding="utf-8")))


@cache
def labels() -> dict[str, list[float]]:
    return dict(json.loads((DATA / "labels.json").read_text(encoding="utf-8")))


@cache
def named() -> dict[int, str]:
    found = json.loads((DATA / "named.json").read_text(encoding="utf-8"))
    return {int(hr): key for hr, key in found.items()}


def named_stars(faintest: float) -> list[Star]:
    """The stars with a name down to ``faintest``, the brightest first."""
    stars = (s for s in catalogue() if s.hr in named() and s.magnitude <= faintest)
    return sorted(stars, key=lambda star: star.magnitude)


# ---------------------------------------------------------------- the views


@dataclass(frozen=True)
class Dome:
    """The whole sky in a circle (``middle``, ``radius``)."""

    middle: Point
    radius: float

    def point(self, position: astro.Horizontal) -> Point | None:
        if position.altitude < 0:
            return None
        distance = self.radius * math.tan(math.radians(90 - position.altitude) / 2)
        x, y = self.middle
        return (
            x - distance * astro.sin(position.azimuth),
            y - distance * astro.cos(position.azimuth),
        )


@dataclass(frozen=True)
class Facing:
    """One direction (``azimuth``) with the horizon at ``horizon`` (the y of
    its middle)."""

    azimuth: float
    width: int
    horizon: float
    scale: float

    @classmethod
    def make(cls, azimuth: float, size: tuple[int, int]) -> "Facing":
        width, height = size
        margin = MARGIN * min(size)
        # the horizon of the middle direction at the bottom, the zenith in sight
        low = cls._y(0.0, 0.0)
        top = cls._y(90.0, 0.0)
        scale = (height - 2 * margin) / (top - low)
        return cls(azimuth, width, height - margin, scale)

    @staticmethod
    def _y(altitude: float, offset: float) -> float:
        """The height in the projection centred at :data:`FACING_ALTITUDE`."""
        middle = FACING_ALTITUDE
        k = 2 / (
            1
            + astro.sin(middle) * astro.sin(altitude)
            + astro.cos(middle) * astro.cos(altitude) * astro.cos(offset)
        )
        return k * (
            astro.cos(middle) * astro.sin(altitude)
            - astro.sin(middle) * astro.cos(altitude) * astro.cos(offset)
        )

    def point(self, position: astro.Horizontal) -> Point | None:
        offset = (position.azimuth - self.azimuth + 180) % 360 - 180
        if position.altitude < 0 or abs(offset) > 120:
            return None
        middle = FACING_ALTITUDE
        altitude = position.altitude
        k = 2 / (
            1
            + astro.sin(middle) * astro.sin(altitude)
            + astro.cos(middle) * astro.cos(altitude) * astro.cos(offset)
        )
        x = k * astro.cos(altitude) * astro.sin(offset)
        y = self._y(altitude, offset) - self._y(0.0, 0.0)
        return (self.width / 2 + x * self.scale, self.horizon - y * self.scale)


# ---------------------------------------------------------------- the picture


@dataclass(frozen=True)
class MapSettings:
    view: str
    magnitude: float  # the faintest star drawn
    lines: bool
    names: bool
    language: str
    palette: Palette


@dataclass(frozen=True)
class Inks:
    star: Color
    line: Color
    name: Color
    planet: Color
    dotted: bool  # no grays: the lines dotted, the texts not smoothed

    @classmethod
    def of(cls, palette: Palette) -> "Inks":
        accent = palette.accent if palette.accent != BLACK else WHITE
        if palette.grays:
            return cls(WHITE, palette.grays[0], LIGHT_GRAY, accent, False)
        return cls(WHITE, WHITE, WHITE, accent, True)


class SkyMap:
    """Draws the map of ``settings`` at ``moment`` over ``place``."""

    def __init__(
        self,
        size: tuple[int, int],
        moment: datetime,
        place: astro.Place,
        settings: MapSettings,
    ) -> None:
        self.size = size
        self.moment = moment
        self.place = place
        self.settings = settings
        self.inks = Inks.of(settings.palette)
        self.image = Image.new("RGB", size, BLACK)
        self.draw = ImageDraw.Draw(self.image)
        if self.inks.dotted:
            self.draw.fontmode = "1"
        shorter = min(size)
        self.text_size = max(12, round(shorter * TEXT))
        self.taken: list[Box] = []
        self.projection = self._projection()

    def _projection(self) -> "Dome | Facing":
        width, height = self.size
        if self.settings.view in AZIMUTHS:
            return Facing.make(AZIMUTHS[self.settings.view], self.size)
        margin = MARGIN * min(self.size) + self.text_size * 1.6
        return Dome((width / 2, height / 2), min(width, height) / 2 - margin)

    def where(self, ra: float, dec: float) -> Point | None:
        position = astro.horizontal(astro.Equatorial(ra, dec), self.place, self.moment)
        return self.projection.point(position)

    # ------------------------------------------------------------- drawing

    def render(self) -> Image.Image:
        self._frame()
        if self.settings.lines:
            self._lines()
        self._stars()
        self._planets()
        self._moon()
        self._cardinal()
        if self.settings.names:
            self._star_names()
            self._constellation_names()
        self._caption()
        return self.image

    def _frame(self) -> None:
        if isinstance(self.projection, Dome):
            (x, y), radius = self.projection.middle, self.projection.radius
            self.draw.ellipse(
                (x - radius, y - radius, x + radius, y + radius), outline=self.inks.line
            )
            return
        points = [
            self.projection.point(
                astro.Horizontal(0.0, self.projection.azimuth + offset)
            )
            for offset in range(-120, 121, 2)
        ]
        self._polyline([point for point in points if point])

    def _lines(self) -> None:
        for parts in constellation_lines().values():
            for line in parts:
                self._line([self.where(ra, dec) for ra, dec in line])

    def _line(self, points: list[Point | None]) -> None:
        """The segments of a constellation line with both ends in sight."""
        for start, end in itertools.pairwise(points):
            if start and end:
                self._polyline([start, end])

    def _polyline(self, points: list[Point]) -> None:
        if not self.inks.dotted:
            self.draw.line(points, self.inks.line, 1)
            return
        for start, end in itertools.pairwise(points):
            for x, y in _dots(start, end):
                self.draw.point((x, y), self.inks.line)

    def _stars(self) -> None:
        limit = self.settings.magnitude
        scale = min(self.size) / 480
        for star in catalogue():
            if star.magnitude > limit:
                continue
            point = self.where(star.ra, star.dec)
            if point:
                radius = max(0.6, (limit - star.magnitude + 0.6) * 0.55 * scale)
                self._dot(point, radius, self.inks.star)

    def _dot(self, point: Point, radius: float, color: Color) -> None:
        x, y = point
        self.draw.ellipse((x - radius, y - radius, x + radius, y + radius), color)

    def _planets(self) -> None:
        titles = names.words(names.PLANETS, self.settings.language)
        scale = min(self.size) / 480
        for key, title in zip(astro.PLANETS, titles, strict=True):
            sky = astro.planet_sky(key, self.moment)
            point = self.where(sky.ra, sky.dec)
            if point:
                self._dot(point, 2.6 * scale, self.inks.planet)
                self._label(point, title, self.inks.planet, bold=True)

    def _moon(self) -> None:
        sky = astro.moon_sky(self.moment)
        point = self.where(sky.ra, sky.dec)
        if not point:
            return
        size = max(14, round(min(self.size) / 18))
        picture = moon_picture(
            size, astro.elongation(self.moment), south=self.place.latitude < 0
        )
        x, y = round(point[0] - size / 2), round(point[1] - size / 2)
        self.image.paste(picture, (x, y), disc_mask(size))
        self.taken.append((x, y, x + size, y + size))
        self._label(
            (point[0], point[1] + size / 2),
            names.word(names.MOON, self.settings.language),
            self.inks.star,
            bold=True,
        )

    def _cardinal(self) -> None:
        letters = names.words(names.CARDINAL, self.settings.language)
        for letter, azimuth in zip(letters, (0.0, 90.0, 180.0, 270.0), strict=True):
            self._cardinal_letter(letter, azimuth)

    def _cardinal_letter(self, letter: str, azimuth: float) -> None:
        font = fonts.text_font(self.text_size, bold=True)
        if isinstance(self.projection, Dome):
            (x, y), radius = (
                self.projection.middle,
                self.projection.radius + self.text_size,
            )
            place = (x - radius * astro.sin(azimuth), y - radius * astro.cos(azimuth))
        else:
            point = self.projection.point(astro.Horizontal(0.0, azimuth))
            if point is None:
                return
            place = (point[0], point[1] - self.text_size)
        box = self._text(place, letter, font, self.inks.star, "mm")
        self.taken.append(box)

    def _star_names(self) -> None:
        for star in named_stars(min(NAMED_UP_TO, self.settings.magnitude)):
            point = self.where(star.ra, star.dec)
            if point:
                name = names.star_name(named()[star.hr], self.settings.language)
                self._label(point, name, self.inks.star)

    def _constellation_names(self) -> None:
        for key, (ra, dec) in labels().items():
            point = self.where(ra, dec)
            if point:
                self._label(
                    point,
                    names.constellation(key, self.settings.language),
                    self.inks.name,
                    middle=True,
                )

    def _caption(self) -> None:
        moment, language = self.moment, self.settings.language
        where = coordinates(self.place)
        text = f"{date_text(moment.date(), language)} {time_text(moment)} · {where}"
        margin = MARGIN * min(self.size)
        font = fonts.text_font(self.text_size)
        self._text((margin, margin), text, font, self.inks.name, "la")

    # ------------------------------------------------------------- texts

    def _label(
        self,
        point: Point,
        text: str,
        color: Color,
        *,
        bold: bool = False,
        middle: bool = False,
    ) -> None:
        """``text`` next to ``point`` (on it: ``middle``) where it covers
        nothing drawn before and stays in the picture."""
        font = fonts.text_font(self.text_size, bold)
        x, y = point
        place, anchor = (
            ((x, y), "mm") if middle else ((x + self.text_size * 0.4, y), "lm")
        )
        box = self.draw.textbbox(place, text, font, anchor)
        bounds = (int(box[0]) - 2, int(box[1]) - 2, int(box[2]) + 2, int(box[3]) + 2)
        if not self._free(bounds):
            return
        self.taken.append(bounds)
        self._text(place, text, font, color, anchor)

    def _free(self, box: Box) -> bool:
        inside = box == _clipped(box, self.size)
        return inside and not any(_overlap(box, other) for other in self.taken)

    def _text(
        self,
        place: Point,
        text: str,
        font: ImageFont.FreeTypeFont,
        color: Color,
        anchor: str,
    ) -> Box:
        self.draw.text(place, text, color, font, anchor)
        box = self.draw.textbbox(place, text, font, anchor)
        return (int(box[0]), int(box[1]), int(box[2]), int(box[3]))


def coordinates(place: astro.Place) -> str:
    """``52.2°N 21.0°E``."""
    north = "N" if place.latitude >= 0 else "S"
    east = "E" if place.longitude >= 0 else "W"
    return f"{abs(place.latitude):.1f}°{north} {abs(place.longitude):.1f}°{east}"


def _clipped(box: Box, size: tuple[int, int]) -> Box:
    left, top, right, bottom = box
    return (max(0, left), max(0, top), min(size[0], right), min(size[1], bottom))


def _overlap(one: Box, other: Box) -> bool:
    return (
        one[0] < other[2]
        and other[0] < one[2]
        and one[1] < other[3]
        and other[1] < one[3]
    )


def _dots(start: Point, end: Point) -> Iterator[Point]:
    length = math.dist(start, end)
    count = max(1, int(length // DOT))
    for step in range(count + 1):
        part = step / count
        yield (
            start[0] + (end[0] - start[0]) * part,
            start[1] + (end[1] - start[1]) * part,
        )


def render(
    size: tuple[int, int], moment: datetime, place: astro.Place, settings: MapSettings
) -> Image.Image:
    return SkyMap(size, moment, place, settings).render()
