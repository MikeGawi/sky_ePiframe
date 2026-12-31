"""Build the data files of the plugin (``data/``) from their sources; run again
only to change them (the plugin reads only ``data/``):

    python scripts/build_data.py <ybsc5.gz> <constellations.lines.json>
        <constellations.json> <moon.jpg>

- ``ybsc5.gz``: the Yale Bright Star Catalogue, 5th revised edition (Hoffleit and
  Warren, NASA ADC, 1991; http://tdc-www.harvard.edu/catalogs/bsc5.html):
  ``data/stars.csv`` (HR number, right ascension and declination of J2000 in
  degrees, the visual magnitude) of the stars with a position;
- ``constellations.lines.json`` and ``constellations.json`` of d3-celestial
  (Olaf Frohn, BSD-3-Clause, https://github.com/ofrohn/d3-celestial):
  ``data/lines.json`` (the lines of each constellation) and ``data/labels.json``
  (the place of its name);
- the full Moon of NASA SVS "Moon Phase and Libration"
  (https://svs.gsfc.nasa.gov/5048, phase_full-1571_print.jpg): ``data/moon.jpg``,
  the disc cut out, gray, :data:`MOON_SIZE` pixels.

``data/named.json``: the HR numbers of the bright stars with a name
(``names.STARS``), each checked to be the catalogue star at its place.
"""

import gzip
import json
import sys
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent))  # the plugin as a package
DATA = ROOT / "data"
MOON_SIZE = 400
DARK = 40  # the darkest gray of the Moon's disc (the sky around it is black)


def stars(catalogue: Path) -> list[tuple[int, float, float, float]]:
    with gzip.open(catalogue, "rt", encoding="latin-1") as source:
        entries = source.readlines()
    rows = []
    for line in entries:
        if not line[75:77].strip() or not line[102:107].strip():
            continue  # a removed entry (a nova, a galaxy): no position
        hours = int(line[75:77]) + int(line[77:79]) / 60 + float(line[79:83]) / 3600
        sign = -1 if line[83] == "-" else 1
        dec = sign * (
            int(line[84:86]) + int(line[86:88]) / 60 + int(line[88:90]) / 3600
        )
        rows.append(
            (int(line[0:4]), round(hours * 15, 3), round(dec, 3), float(line[102:107]))
        )
    return rows


def lines(source: Path) -> dict[str, list[list[list[float]]]]:
    """The lines by constellation (Serpens comes in two parts)."""
    found: dict[str, list[list[list[float]]]] = {}
    for feature in json.loads(source.read_text())["features"]:
        found.setdefault(feature["id"], []).extend(
            [[round(ra % 360, 3), round(dec, 3)] for ra, dec in line]
            for line in feature["geometry"]["coordinates"]
        )
    return found


def labels(source: Path) -> dict[str, list[float]]:
    features = json.loads(source.read_text())["features"]
    return {
        feature["id"]: [
            round(feature["geometry"]["coordinates"][0] % 360, 2),
            round(feature["geometry"]["coordinates"][1], 2),
        ]
        for feature in features
    }


def moon(source: Path) -> Image.Image:
    gray = ImageOps.grayscale(Image.open(source))
    box = gray.point(lambda value: 255 if value > DARK else 0).getbbox()
    return gray.crop(box).resize((MOON_SIZE, MOON_SIZE), Image.Resampling.LANCZOS)


def named(rows: list[tuple[int, float, float, float]]) -> dict[int, str]:
    """The HR numbers of the named stars (``names.STARS``), each checked: the
    brightest catalogue star near its place, of its magnitude."""
    from sky_ePiframe.names import STARS  # noqa: PLC0415

    found = {}
    for key, star in STARS.items():
        near = [
            row
            for row in rows
            if abs(row[1] - star.ra) < 0.4 and abs(row[2] - star.dec) < 0.4
        ]
        if not near:
            raise ValueError(f"{key}: no catalogue star at its place")
        hr, _, _, magnitude = min(near, key=lambda row: row[3])
        if abs(magnitude - star.magnitude) >= 0.3:
            raise ValueError(f"{key}: magnitude {magnitude}")
        found[hr] = key
    return found


def main(
    catalogue: str, line_file: str, constellation_file: str, moon_file: str
) -> None:
    rows = stars(Path(catalogue))
    DATA.mkdir(exist_ok=True)
    (DATA / "named.json").write_text(json.dumps(named(rows)))
    text = "\n".join(f"{hr},{ra},{dec},{magnitude}" for hr, ra, dec, magnitude in rows)
    (DATA / "stars.csv").write_text(text + "\n")
    (DATA / "lines.json").write_text(
        json.dumps(lines(Path(line_file)), separators=(",", ":"))
    )
    (DATA / "labels.json").write_text(
        json.dumps(labels(Path(constellation_file)), separators=(",", ":"))
    )
    moon(Path(moon_file)).save(DATA / "moon.jpg", quality=85, optimize=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
