from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from PIL import Image, ImageStat

from epiframe.tiles.theme import PALETTES, SCREEN, Palette
from sky_ePiframe import astro, skymap

EVENING = datetime(2026, 12, 31, 21, tzinfo=ZoneInfo("Europe/Warsaw"))
WARSAW = astro.Place(52.23, 21.01)


def settings(
    view: str = "sky", palette: Palette = SCREEN, **changed: object
) -> skymap.MapSettings:
    values: dict[str, object] = {
        "magnitude": 5.0,
        "lines": True,
        "names": True,
        "language": "pl",
    }
    return skymap.MapSettings(view, palette=palette, **(values | changed))  # type: ignore[arg-type]


def colors(image: Image.Image) -> set[Any]:
    return {color for _, color in image.getcolors(1 << 20) or []}


@pytest.mark.parametrize("view", skymap.VIEWS)
def test_views(view: str) -> None:
    image = skymap.render((800, 480), EVENING, WARSAW, settings(view))
    assert image.size == (800, 480)
    assert len(colors(image)) > 3


def test_black_and_white_has_only_black_and_white() -> None:
    image = skymap.render((400, 300), EVENING, WARSAW, settings(palette=PALETTES["bw"]))
    assert colors(image) <= {(0, 0, 0), (255, 255, 255)}


def test_planets_in_the_accent() -> None:
    image = skymap.render(
        (800, 480), EVENING, WARSAW, settings(palette=PALETTES["bw+red"])
    )
    assert (255, 0, 0) in colors(image)


def test_fewer_stars_less_light() -> None:
    def light(magnitude: float) -> int:
        image = skymap.render(
            (400, 300),
            EVENING,
            WARSAW,
            settings(magnitude=magnitude, lines=False, names=False),
        )
        return int(ImageStat.Stat(image.convert("L")).sum[0])

    assert light(3.0) < light(6.5)


def test_the_moon_on_the_map() -> None:
    """The Moon high in the south at midnight of a full Moon (22 January 2027)."""
    moment = datetime(2027, 1, 22, 13, 17, tzinfo=ZoneInfo("Europe/Warsaw")).replace(
        hour=23
    )
    sky = skymap.SkyMap((800, 480), moment, WARSAW, settings())
    position = astro.moon_sky(moment)
    point = sky.where(position.ra, position.dec)
    assert point is not None
    sky.render()
    x, y = (round(value) for value in point)
    pixel: Any = sky.image.getpixel((x, y))
    assert sum(pixel) > 300  # the lit Moon


def test_below_the_horizon_and_behind() -> None:
    dome = skymap.Dome((100, 100), 90)
    assert dome.point(astro.Horizontal(-1, 0)) is None
    assert dome.point(astro.Horizontal(90, 0)) == (100, 100)
    north = dome.point(astro.Horizontal(0, 0))
    east = dome.point(astro.Horizontal(0, 90))
    assert north == pytest.approx((100, 10))
    assert east == pytest.approx((10, 100))  # looking up: the east on the left
    facing = skymap.Facing.make(180, (800, 480))
    assert facing.point(astro.Horizontal(10, 0)) is None  # the north, behind
    middle = facing.point(astro.Horizontal(0, 180))
    assert middle is not None
    assert middle[0] == pytest.approx(400)
    assert middle[1] > 450  # the horizon at the bottom
    right = facing.point(astro.Horizontal(0, 225))
    assert right is not None
    assert right[0] > 400  # facing the south the west is on the right


def test_the_moon_below_the_horizon() -> None:
    moment = datetime(2027, 1, 7, 23, tzinfo=ZoneInfo("Europe/Warsaw"))  # the new Moon
    sky = skymap.SkyMap((400, 300), moment, WARSAW, settings())
    sky._moon()
    assert sky.taken == []


def test_labels_dont_cover_each_other() -> None:
    sky = skymap.SkyMap((400, 300), EVENING, WARSAW, settings())
    sky._label((100, 100), "Pierwszy", (255, 255, 255))
    sky._label((102, 101), "Drugi", (255, 255, 255))
    sky._label((395, 100), "Poza", (255, 255, 255))  # out of the picture
    assert len(sky.taken) == 1


def test_one_direction_without_a_point_of_the_horizon() -> None:
    """Facing the north, the south letter is behind."""
    sky = skymap.SkyMap((800, 480), EVENING, WARSAW, settings("north"))
    sky._cardinal()
    assert len(sky.taken) == 3  # N, E, W (the east and the west at the edges)
