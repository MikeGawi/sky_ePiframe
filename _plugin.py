"""Sky_ePiframe: the Moon and the stars over the frame (ePiframe 2.7+), offline.

- A tile of the Moon (*Moon*, placed on the *Tiles* page): a real picture of the
  Moon in its phase (the photo of NASA SVS with the terminator drawn), the name
  of the phase and, as the room allows, the lit part, the moonrise and the
  moonset of today and the next full and new Moon.
- A photo source (``star_map``): the star map of the sky over the place now,
  made at its turn (``cache_photos = False``): the whole sky in a circle or one
  direction, the stars to ``magnitude``, the constellations, the planets, the
  Moon and the names in the language of ePiframe. When it comes is set on the
  *Cadence* tab of the plugin (e.g. every 5th picture, from sunset).
- Home Assistant sensors (ePiframe 2.7 with ``use_mqtt``): the phase, the lit
  part, the next full and new Moon.

The place is ``latitude`` / ``longitude``, else ``lat`` / ``lon`` of ePiframe's
weather. The positions come from formulas (``astro.py``), the stars from the
Yale Bright Star Catalogue (``data/``, built by ``scripts/build_data.py``).
"""

from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

from epiframe.config.property import ConfigProperty, PropertyType
from epiframe.photos.model import Photo
from epiframe.plugins.base import Plugin as PluginBase
from epiframe.plugins.schedule import Schedule
from epiframe.tiles.model import Tile, TileKind, TileOption, TileSize
from epiframe.tiles.theme import Palette

from . import astro, names, skymap
from .moontile import SHOWN, MoonNow, MoonPainter

if TYPE_CHECKING:
    from epiframe.plugins.sensors import Sensor
    from epiframe.service.frame import Frame

ALL = (TileSize.SMALL, TileSize.WIDE, TileSize.LARGE, TileSize.STRIP, TileSize.CELLS)
MIDNIGHT = "0:00"  # a new day: the moonrise and the moonset of the tile
MAP_ID = "star-map"
MAP_TIME = datetime(2027, 1, 1, tzinfo=UTC)  # one picture, made new at each fetch

KINDS = (
    TileKind(
        "moon",
        "Moon",
        ALL,
        (
            TileOption(
                "show",
                "Show",
                ",".join(SHOWN),
                SHOWN,
                multiple=True,
                help="with the phase: the lit part, the moonrise and moonset of"
                " today, the next full and new Moon (as the room allows)",
            ),
        ),
    ),
)


def _now() -> datetime:
    return datetime.now().astimezone()


class Plugin(PluginBase):
    name = "Sky"
    author = "MikeGawi"
    description = (
        "The Moon in its phase in a tile and the star map of the sky as photos"
    )
    site = "https://github.com/MikeGawi/sky_ePiframe"
    info = (
        "Offline; the Moon: NASA SVS, the stars: Yale BSC5,"
        " the lines: d3-celestial (BSD); LGPL-2.1"
    )
    requires = "2.7"  # kinds of tile
    cache_photos = False  # the map is made new at every fetch

    def settings(self) -> list[ConfigProperty]:
        return [
            *super().settings(),  # is_enabled
            ConfigProperty(
                "latitude",
                PropertyType.FLOAT,
                not_empty=False,
                min_value=-90,
                max_value=90,
            ),
            ConfigProperty(
                "longitude",
                PropertyType.FLOAT,
                not_empty=False,
                min_value=-180,
                max_value=180,
            ),
            ConfigProperty("star_map", PropertyType.BOOLEAN),
            ConfigProperty("view", possible=skymap.VIEWS, dependency="star_map"),
            ConfigProperty(
                "magnitude",
                PropertyType.FLOAT,
                min_value=1,
                max_value=6.5,
                dependency="star_map",
            ),
            ConfigProperty(
                "constellation_lines", PropertyType.BOOLEAN, dependency="star_map"
            ),
            ConfigProperty("names", PropertyType.BOOLEAN, dependency="star_map"),
        ]

    @property
    def place(self) -> astro.Place:
        """The place of the plugin, else the one of ePiframe's weather; raise
        ``ValueError`` without any."""
        latitude = self.config.get("latitude") or self.global_config.get("lat")
        longitude = self.config.get("longitude") or self.global_config.get("lon")
        if not (latitude and longitude):
            raise ValueError("No place: set latitude and longitude")
        return astro.Place(float(latitude), float(longitude))

    # ------------------------------------------------------------- the Moon

    def moon(self) -> MoonNow:
        return MoonNow.at(_now(), self.place)

    def tile_kinds(self) -> list[TileKind]:
        return list(KINDS)

    def draw_tile(self, tile: Tile) -> None:
        place = self.place
        MoonPainter(tile, MoonNow.at(_now(), place), south=place.latitude < 0).draw()

    def schedule(self) -> Schedule | None:
        return Schedule(at=(MIDNIGHT,))

    def refresh(self, frame: "Frame") -> bool:
        """A new day: the moonrise and the moonset of the tile change."""
        return True

    # -------------------------------------------------------- the star map

    @property
    def star_map(self) -> bool:
        return bool(self.config.getint("star_map"))

    def is_source(self) -> bool:
        """A photo source only with ``star_map`` (ePiframe keeps the photos of an
        empty source: off, the plugin is no source)."""
        return self.star_map and super().is_source()

    def source_photos(self) -> Iterable[Photo]:
        return [Photo(MAP_ID, self.source, MAP_TIME)]

    def map_settings(self) -> skymap.MapSettings:
        config = self.config
        return skymap.MapSettings(
            config.get("view"),
            float(config.get("magnitude")),
            bool(config.getint("constellation_lines")),
            bool(config.getint("names")),
            self.global_config.get("language"),
            Palette.from_config(self.global_config),
        )

    def map_size(self) -> tuple[int, int]:
        """The upright size of the display."""
        width = self.global_config.getint("image_width")
        height = self.global_config.getint("image_height")
        return (
            (width, height)
            if self.global_config.getint("horizontal")
            else (height, width)
        )

    def fetch_photo(self, photo: Photo, directory: Path, name: str) -> Path:
        path = directory / f"{name}.png"
        skymap.render(self.map_size(), _now(), self.place, self.map_settings()).save(
            path
        )
        return path

    # ---------------------------------------------------------- Home Assistant

    def sensors(self) -> list["Sensor"]:
        # imported here: ePiframe 2.7.0a1 has no sensors and still loads the plugin
        from epiframe.plugins.sensors import Sensor  # noqa: PLC0415

        return [
            Sensor(
                "moon_phase",
                "Moon phase",
                lambda: names.PHASE_KEYS[self.moon().phase],
                device_class="enum",
                icon="mdi:moon-waning-gibbous",
                options=names.PHASE_KEYS,
            ),
            Sensor(
                "moon_lit",
                "Moon lit",
                lambda: self.moon().percent,
                unit="%",
                state_class="measurement",
                icon="mdi:brightness-6",
            ),
            Sensor(
                "next_full_moon",
                "Next full Moon",
                lambda: _iso(astro.next_phase(_now(), 180)),
                device_class="timestamp",
            ),
            Sensor(
                "next_new_moon",
                "Next new Moon",
                lambda: _iso(astro.next_phase(_now(), 0)),
                device_class="timestamp",
            ),
        ]


def _iso(moment: datetime) -> str:
    return moment.astimezone().isoformat(timespec="seconds")
