from typing import Any

from PIL import ImageStat

from sky_ePiframe.moon import disc_mask, lit_mask, moon_picture, phase_index


def lit(elongation: float) -> float:
    """The lit part of the disc in the mask."""
    mask, disc = lit_mask(80, elongation), disc_mask(80)
    return ImageStat.Stat(mask).sum[0] / ImageStat.Stat(disc).sum[0]


def test_phases() -> None:
    angles = (0, 5, 10, 30, 86, 90, 135, 180, 185, 270, 300, 350, 356)
    assert [phase_index(angle) for angle in angles] == [
        0,
        0,
        1,
        1,
        2,
        2,
        3,
        4,
        4,
        6,
        7,
        7,
        0,
    ]


def test_lit_part() -> None:
    assert lit(0) < 0.01
    assert abs(lit(90) - 0.5) < 0.03
    assert lit(180) > 0.97
    assert abs(lit(270) - 0.5) < 0.03


def test_the_lit_side() -> None:
    """Waxing: lit on the right (from the north), waning on the left."""
    waxing, waning = lit_mask(80, 90), lit_mask(80, 270)
    assert waxing.getpixel((70, 40)) == 255
    assert waxing.getpixel((10, 40)) == 0
    assert waning.getpixel((10, 40)) == 255


def test_picture() -> None:
    picture: Any = moon_picture(60, 90, ground=(255, 255, 255))
    assert picture.size == (60, 60)
    assert picture.getpixel((0, 0)) == (255, 255, 255)  # around the disc
    right, left = picture.getpixel((50, 30)), picture.getpixel((10, 30))
    assert right[0] > left[0] + 50
    # from the south: upside down, the lit side on the left
    south: Any = moon_picture(60, 90, south=True)
    assert south.getpixel((10, 30))[0] > south.getpixel((50, 30))[0] + 50
