"""The Sun, the Moon and the planets for a place and a moment: offline, without
numpy, low precision (the Sun about an arcminute, the Moon and the planets a few:
enough for a picture and for times to the minute).

- The Sun: the formula of the Astronomical Almanac (USNO); the Moon: the mean
  orbit with its biggest perturbations (P. Schlyter, "How to compute planetary
  positions"); the planets: the Keplerian elements of E. M. Standish (JPL,
  1800-2050).
- The positions are of the date; the stars of the catalogue are of J2000: the
  difference (precession, a third of a degree in 2027) is left out, it is a
  pixel or two on a map of the whole sky.
- Times are aware datetimes (any zone); angles in degrees.
"""

import math
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

J2000 = 2451545.0  # the Julian day of 2000-01-01 12:00 UTC
UNIX_EPOCH = 2440587.5  # the Julian day of 1970-01-01 00:00 UTC
DAY = 86400.0
OBLIQUITY = 23.4393  # of the ecliptic, J2000 (the planets' frame)
# the altitude of the middle of the Moon at its rise and set: the parallax (about
# 0.95 degree) brings it up, the refraction (34') and nothing else down
MOON_HORIZON = 0.125
STEP = timedelta(minutes=20)  # of the search of a rise or a set
EXACT = timedelta(seconds=20)
SYNODIC = 29.530589  # days of the phases


def julian_day(moment: datetime) -> float:
    return moment.timestamp() / DAY + UNIX_EPOCH


def _days(moment: datetime) -> float:
    """Days since J2000."""
    return julian_day(moment) - J2000


def sin(degrees: float) -> float:
    return math.sin(math.radians(degrees))


def cos(degrees: float) -> float:
    return math.cos(math.radians(degrees))


def atan2(y: float, x: float) -> float:
    return math.degrees(math.atan2(y, x))


def asin(value: float) -> float:
    return math.degrees(math.asin(max(-1.0, min(1.0, value))))


def normal(degrees: float) -> float:
    """``degrees`` in 0-360."""
    return degrees % 360


@dataclass(frozen=True)
class Place:
    latitude: float
    longitude: float  # east positive


@dataclass(frozen=True)
class Ecliptic:
    longitude: float
    latitude: float
    distance: float  # Earth radii (the Moon) or astronomical units


@dataclass(frozen=True)
class Equatorial:
    ra: float  # right ascension, degrees
    dec: float


@dataclass(frozen=True)
class Horizontal:
    altitude: float
    azimuth: float  # from the north through the east


def obliquity(moment: datetime) -> float:
    return 23.439291 - 0.0130042 * _days(moment) / 36525


def equatorial(position: Ecliptic, tilt: float) -> Equatorial:
    """The ecliptic ``position`` on the sky of the equator (``tilt``: the
    obliquity)."""
    lon, lat = position.longitude, position.latitude
    ra = atan2(sin(lon) * cos(tilt) - math.tan(math.radians(lat)) * sin(tilt), cos(lon))
    dec = asin(sin(lat) * cos(tilt) + cos(lat) * sin(tilt) * sin(lon))
    return Equatorial(normal(ra), dec)


def sidereal(moment: datetime, longitude: float) -> float:
    """The local sidereal time, degrees."""
    days = _days(moment)
    century = days / 36525
    return normal(
        280.46061837 + 360.98564736629 * days + 0.000387933 * century**2 + longitude
    )


def horizontal(position: Equatorial, place: Place, moment: datetime) -> Horizontal:
    hour = sidereal(moment, place.longitude) - position.ra
    lat, dec = place.latitude, position.dec
    altitude = asin(sin(lat) * sin(dec) + cos(lat) * cos(dec) * cos(hour))
    azimuth = atan2(
        -sin(hour) * cos(dec), cos(lat) * sin(dec) - sin(lat) * cos(dec) * cos(hour)
    )
    return Horizontal(altitude, normal(azimuth))


# ------------------------------------------------------------------ the Sun


def sun(moment: datetime) -> Ecliptic:
    days = _days(moment)
    anomaly = 357.529 + 0.98560028 * days
    mean = 280.459 + 0.98564736 * days
    longitude = mean + 1.915 * sin(anomaly) + 0.020 * sin(2 * anomaly)
    distance = 1.00014 - 0.01671 * cos(anomaly) - 0.00014 * cos(2 * anomaly)
    return Ecliptic(normal(longitude), 0.0, distance)


# ----------------------------------------------------------------- the Moon


def _kepler(anomaly: float, eccentricity: float) -> float:
    """The eccentric anomaly of the mean ``anomaly`` (degrees)."""
    eccentric = anomaly + math.degrees(eccentricity) * sin(anomaly) * (
        1 + eccentricity * cos(anomaly)
    )
    for _ in range(6):
        eccentric -= (
            eccentric - math.degrees(eccentricity) * sin(eccentric) - anomaly
        ) / (1 - eccentricity * cos(eccentric))
    return eccentric


@dataclass(frozen=True)
class _Arguments:
    """The angles of the perturbations of the Moon."""

    moon: float  # mean anomaly of the Moon
    sun: float  # mean anomaly of the Sun
    elongation: float  # mean elongation D
    latitude: float  # argument of latitude F


def _orbit(days: float) -> tuple[Ecliptic, _Arguments]:
    """The Moon on its mean orbit (Schlyter's day 0: 1999-12-31 0:00 UTC)."""
    node = 125.1228 - 0.0529538083 * days
    perigee = 318.0634 + 0.1643573223 * days
    anomaly = 115.3654 + 13.0649929509 * days
    eccentricity, axis, inclination = 0.0549, 60.2666, 5.1454
    eccentric = _kepler(normal(anomaly), eccentricity)
    x = axis * (cos(eccentric) - eccentricity)
    y = axis * math.sqrt(1 - eccentricity**2) * sin(eccentric)
    true, distance = atan2(y, x), math.hypot(x, y)
    angle = true + perigee
    xh = cos(node) * cos(angle) - sin(node) * sin(angle) * cos(inclination)
    yh = sin(node) * cos(angle) + cos(node) * sin(angle) * cos(inclination)
    zh = sin(angle) * sin(inclination)
    position = Ecliptic(atan2(yh, xh), atan2(zh, math.hypot(xh, yh)), distance)
    sun_anomaly = 356.0470 + 0.9856002585 * days
    mean = anomaly + perigee + node
    elongation = mean - (sun_anomaly + 282.9404 + 4.70935e-5 * days)
    return position, _Arguments(anomaly, sun_anomaly, elongation, mean - node)


LONGITUDE_TERMS = (  # (degrees, Moon, Sun, D, F)
    (-1.274, 1, 0, -2, 0),
    (0.658, 0, 0, 2, 0),
    (-0.186, 0, 1, 0, 0),
    (-0.059, 2, 0, -2, 0),
    (-0.057, 1, 1, -2, 0),
    (0.053, 1, 0, 2, 0),
    (0.046, 0, -1, 2, 0),
    (0.041, 1, -1, 0, 0),
    (-0.035, 0, 0, 1, 0),
    (-0.031, 1, 1, 0, 0),
    (-0.015, 0, 0, -2, 2),
    (0.011, 1, 0, -4, 0),
)
LATITUDE_TERMS = (
    (-0.173, 0, 0, -2, 1),
    (-0.055, 1, 0, -2, -1),
    (-0.046, 1, 0, -2, 1),
    (0.033, 0, 0, 2, 1),
    (0.017, 2, 0, 0, 1),
)
DISTANCE_TERMS = ((-0.58, 1, 0, -2, 0), (-0.46, 0, 0, 2, 0))  # Earth radii, cosines


def _sum(
    terms: tuple[tuple[float, int, int, int, int], ...],
    arguments: _Arguments,
    wave: Callable[[float], float],
) -> float:
    return sum(
        size
        * wave(
            moon * arguments.moon
            + sun_ * arguments.sun
            + d * arguments.elongation
            + f * arguments.latitude
        )
        for size, moon, sun_, d, f in terms
    )


def moon(moment: datetime) -> Ecliptic:
    """The Moon seen from the middle of the Earth."""
    orbit, arguments = _orbit(_days(moment) + 1.5)
    return Ecliptic(
        normal(orbit.longitude + _sum(LONGITUDE_TERMS, arguments, sin)),
        orbit.latitude + _sum(LATITUDE_TERMS, arguments, sin),
        orbit.distance + _sum(DISTANCE_TERMS, arguments, cos),
    )


def moon_sky(moment: datetime) -> Equatorial:
    return equatorial(moon(moment), obliquity(moment))


def sun_sky(moment: datetime) -> Equatorial:
    return equatorial(sun(moment), obliquity(moment))


# ---------------------------------------------------------------- the phase


def elongation(moment: datetime) -> float:
    """The Moon east of the Sun along the ecliptic, 0-360: 0 new, 90 the first
    quarter, 180 full, 270 the last quarter."""
    return normal(moon(moment).longitude - sun(moment).longitude)


def illumination(moment: datetime) -> float:
    """The lit part of the Moon's disc, 0-1."""
    position = moon(moment)
    angle = cos(position.longitude - sun(moment).longitude) * cos(position.latitude)
    return (1 - angle) / 2


def next_phase(moment: datetime, target: float) -> datetime:
    """The first time after ``moment`` when the elongation is ``target`` (0: the
    new Moon, 180: the full Moon)."""

    def ahead(when: datetime) -> float:
        """Negative before the target, positive after it (within a half turn)."""
        return (elongation(when) - target + 180) % 360 - 180

    start = moment
    while True:  # 12 degrees a day: the target comes within a synodic month
        end = start + timedelta(days=1)
        if ahead(start) < 0 <= ahead(end):
            return _bisect(start, end, lambda when: ahead(when) >= 0)
        start = end


def _bisect(
    start: datetime, end: datetime, after: Callable[[datetime], bool]
) -> datetime:
    """The moment between ``start`` (not ``after``) and ``end`` (``after``)."""
    while end - start > EXACT:
        middle = start + (end - start) / 2
        if after(middle):
            end = middle
        else:
            start = middle
    return start + (end - start) / 2


# ------------------------------------------------------- rise and set


def moon_altitude(moment: datetime, place: Place) -> float:
    return horizontal(moon_sky(moment), place, moment).altitude - MOON_HORIZON


@dataclass(frozen=True)
class RiseSet:
    """The rise and the set of a day (``None``: not on that day)."""

    rise: datetime | None
    set: datetime | None


def moon_rise_set(day: date, place: Place, zone: datetime) -> RiseSet:
    """The moonrise and the moonset on ``day`` in the time zone of ``zone``."""
    start = datetime.combine(day, time(), zone.tzinfo)
    rises: list[datetime] = []
    sets: list[datetime] = []
    for moment, later, before, after in _steps(start, place):
        if before < 0 <= after:
            rises.append(
                _bisect(moment, later, lambda when: moon_altitude(when, place) >= 0)
            )
        if before >= 0 > after:
            sets.append(
                _bisect(moment, later, lambda when: moon_altitude(when, place) < 0)
            )
    return RiseSet(next(iter(rises), None), next(iter(sets), None))


def _steps(
    start: datetime, place: Place
) -> Iterator[tuple[datetime, datetime, float, float]]:
    """The :data:`STEP` long parts of the day from ``start`` with the
    altitudes of the Moon at their ends."""
    end = start + timedelta(days=1)
    moment, before = start, moon_altitude(start, place)
    while moment < end:
        later = min(moment + STEP, end)
        after = moon_altitude(later, place)
        yield moment, later, before, after
        moment, before = later, after


# -------------------------------------------------------------- the planets


@dataclass(frozen=True)
class Elements:
    """Keplerian elements and their change per century (Standish, table 1):
    the axis (AU), the eccentricity, the inclination, the mean longitude, the
    longitude of the perihelion and of the ascending node."""

    axis: tuple[float, float]
    eccentricity: tuple[float, float]
    inclination: tuple[float, float]
    mean: tuple[float, float]
    perihelion: tuple[float, float]
    node: tuple[float, float]


ELEMENTS = {
    "mercury": Elements(
        (0.38709927, 0.00000037),
        (0.20563593, 0.00001906),
        (7.00497902, -0.00594749),
        (252.25032350, 149472.67411175),
        (77.45779628, 0.16047689),
        (48.33076593, -0.12534081),
    ),
    "venus": Elements(
        (0.72333566, 0.00000390),
        (0.00677672, -0.00004107),
        (3.39467605, -0.00078890),
        (181.97909950, 58517.81538729),
        (131.60246718, 0.00268329),
        (76.67984255, -0.27769418),
    ),
    "earth": Elements(
        (1.00000261, 0.00000562),
        (0.01671123, -0.00004392),
        (-0.00001531, -0.01294668),
        (100.46457166, 35999.37244981),
        (102.93768193, 0.32327364),
        (0.0, 0.0),
    ),
    "mars": Elements(
        (1.52371034, 0.00001847),
        (0.09339410, 0.00007882),
        (1.84969142, -0.00813131),
        (-4.55343205, 19140.30268499),
        (-23.94362959, 0.44441088),
        (49.55953891, -0.29257343),
    ),
    "jupiter": Elements(
        (5.20288700, -0.00011607),
        (0.04838624, -0.00013253),
        (1.30439695, -0.00183714),
        (34.39644051, 3034.74612775),
        (14.72847983, 0.21252668),
        (100.47390909, 0.20469106),
    ),
    "saturn": Elements(
        (9.53667594, -0.00125060),
        (0.05386179, -0.00050991),
        (2.48599187, 0.00193609),
        (49.95424423, 1222.49362201),
        (92.59887831, -0.41897216),
        (113.66242448, -0.28867794),
    ),
}
PLANETS = ("mercury", "venus", "mars", "jupiter", "saturn")


def _value(pair: tuple[float, float], century: float) -> float:
    return pair[0] + pair[1] * century


def heliocentric(name: str, moment: datetime) -> tuple[float, float, float]:
    """The place of a planet (or of the Earth and the Moon, ``earth``) around the
    Sun: x, y, z in AU on the ecliptic of J2000."""
    elements, century = ELEMENTS[name], _days(moment) / 36525
    axis = _value(elements.axis, century)
    eccentricity = _value(elements.eccentricity, century)
    inclination = _value(elements.inclination, century)
    node = _value(elements.node, century)
    perihelion = _value(elements.perihelion, century)
    argument = perihelion - node
    eccentric = _kepler(
        normal(_value(elements.mean, century) - perihelion), eccentricity
    )
    x = axis * (cos(eccentric) - eccentricity)
    y = axis * math.sqrt(1 - eccentricity**2) * sin(eccentric)
    return (
        (cos(argument) * cos(node) - sin(argument) * sin(node) * cos(inclination)) * x
        + (-sin(argument) * cos(node) - cos(argument) * sin(node) * cos(inclination))
        * y,
        (cos(argument) * sin(node) + sin(argument) * cos(node) * cos(inclination)) * x
        + (-sin(argument) * sin(node) + cos(argument) * cos(node) * cos(inclination))
        * y,
        sin(argument) * sin(inclination) * x + cos(argument) * sin(inclination) * y,
    )


def planet_sky(name: str, moment: datetime) -> Equatorial:
    """A planet seen from the Earth."""
    planet, earth = heliocentric(name, moment), heliocentric("earth", moment)
    x, y, z = (one - other for one, other in zip(planet, earth, strict=True))
    tilt = OBLIQUITY
    ye, ze = y * cos(tilt) - z * sin(tilt), y * sin(tilt) + z * cos(tilt)
    return Equatorial(normal(atan2(ye, x)), atan2(ze, math.hypot(x, ye)))
