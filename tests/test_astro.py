"""The positions against JPL Horizons (fetched 2026-12-31): the Sun and the Moon
apparent of the date, the planets astrometric J2000, geocentric; the phases and
the moonrise against the USNO API (aa.usno.navy.mil, fetched 2026-12-31)."""

from datetime import UTC, date, datetime, timedelta

import pytest

from sky_ePiframe import astro

MOMENTS = (
    datetime(2026, 12, 31, 12, tzinfo=UTC),
    datetime(2027, 1, 14, 18, tzinfo=UTC),
    datetime(2028, 8, 17, tzinfo=UTC),
)
HORIZONS = {
    "sun": ((280.67350, -23.07500), (296.24140, -21.24793), (146.91674, 13.31288)),
    "moon": ((195.15382, -11.15474), (8.51780, 8.06826), (98.28075, 24.60820)),
}
PLANETS = {  # astrometric J2000
    "mercury": ((279.61929, -24.83040), (304.90488, -21.71998), (165.81920, 6.59894)),
    "venus": ((231.10167, -15.15174), (246.21403, -18.37499), (99.20583, 20.23170)),
    "mars": ((162.24715, 11.04864), (162.91123, 11.31916), (109.21803, 23.00993)),
    "jupiter": ((148.65656, 13.69378), (147.57354, 14.12805), (178.76580, 1.76390)),
    "saturn": ((8.25605, 0.88754), (8.87482, 1.21491), (39.25661, 12.69330)),
}
WARSAW = astro.Place(52.23, 21.01)


def arcminutes(one: astro.Equatorial, ra: float, dec: float) -> tuple[float, float]:
    across = ((one.ra - ra + 180) % 360 - 180) * astro.cos(dec)
    return abs(across) * 60, abs(one.dec - dec) * 60


@pytest.mark.parametrize(
    ("moment", "expected"), list(zip(MOMENTS, HORIZONS["sun"], strict=True))
)
def test_sun(moment: datetime, expected: tuple[float, float]) -> None:
    across, up = arcminutes(astro.sun_sky(moment), *expected)
    assert across < 1
    assert up < 1


@pytest.mark.parametrize(
    ("moment", "expected"), list(zip(MOMENTS, HORIZONS["moon"], strict=True))
)
def test_moon(moment: datetime, expected: tuple[float, float]) -> None:
    across, up = arcminutes(astro.moon_sky(moment), *expected)
    assert across < 5
    assert up < 5


@pytest.mark.parametrize(
    ("name", "moment", "expected"),
    [
        (name, moment, expected)
        for name, values in PLANETS.items()
        for moment, expected in zip(MOMENTS, values, strict=True)
    ],
)
def test_planets(name: str, moment: datetime, expected: tuple[float, float]) -> None:
    across, up = arcminutes(astro.planet_sky(name, moment), *expected)
    assert across < 6
    assert up < 6


def test_phases() -> None:
    moment = MOMENTS[0]
    assert astro.illumination(moment) == pytest.approx(0.427, abs=0.01)
    full, new = astro.next_phase(moment, 180), astro.next_phase(moment, 0)
    # USNO: the full Moon 2027-01-22 12:17 UTC, the new Moon 2027-01-07 20:24 UTC
    assert abs(full - datetime(2027, 1, 22, 12, 17, tzinfo=UTC)) < timedelta(minutes=10)
    assert abs(new - datetime(2027, 1, 7, 20, 24, tzinfo=UTC)) < timedelta(minutes=10)
    assert min(astro.elongation(new), 360 - astro.elongation(new)) < 0.05


def test_moonrise_and_moonset() -> None:
    """Warsaw, 5 January 2027 (USNO: the rise 05:24 UTC, the set 11:59 UTC)."""
    times = astro.moon_rise_set(date(2027, 1, 5), WARSAW, MOMENTS[0])
    assert times.rise is not None
    assert times.set is not None
    assert abs(times.rise - datetime(2027, 1, 5, 5, 24, tzinfo=UTC)) < timedelta(
        minutes=2
    )
    assert abs(times.set - datetime(2027, 1, 5, 11, 59, tzinfo=UTC)) < timedelta(
        minutes=2
    )


def test_a_day_without_a_moonset() -> None:
    """About once a month the Moon doesn't rise (or set) on a day."""
    days = [date(2027, 1, 1) + timedelta(days=number) for number in range(31)]
    found = [astro.moon_rise_set(day, WARSAW, MOMENTS[0]) for day in days]
    assert any(times.rise is None for times in found)
    assert any(times.set is None for times in found)


def test_horizontal() -> None:
    """The Moon over Warsaw (Horizons, airless: the parallax taken off)."""
    moment = datetime(2027, 1, 5, 8, 42, tzinfo=UTC)
    position = astro.horizontal(astro.moon_sky(moment), WARSAW, moment)
    assert position.azimuth == pytest.approx(179.93, abs=0.1)
    assert position.altitude - 0.9 * astro.cos(position.altitude) == pytest.approx(
        9.40, abs=0.1
    )


def test_helpers() -> None:
    assert astro.normal(-30) == 330
    assert astro.asin(2) == 90
    assert astro.julian_day(datetime(2000, 1, 1, 12, tzinfo=UTC)) == astro.J2000
