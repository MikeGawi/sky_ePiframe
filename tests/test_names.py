import json
from pathlib import Path

from sky_ePiframe import names

DATA = Path(__file__).resolve().parent.parent / "data"


def test_every_language_has_every_word() -> None:
    for table in (names.PHASES, names.LIT, names.MOON, names.PLANETS, names.CARDINAL):
        assert set(table) == set(names.LANGUAGES)
    assert all(len(phases) == 8 for phases in names.PHASES.values())
    assert len(names.PHASE_KEYS) == 8


def test_the_88_constellations_of_the_data() -> None:
    labels = json.loads((DATA / "labels.json").read_text())
    lines = json.loads((DATA / "lines.json").read_text())
    assert len(names.CONSTELLATIONS) == 88
    assert set(labels) == set(names.CONSTELLATIONS) == set(lines)


def test_the_named_stars_of_the_data() -> None:
    named = json.loads((DATA / "named.json").read_text())
    assert sorted(named.values()) == sorted(names.STARS)


def test_names() -> None:
    assert names.constellation("UMa", "pl") == "Wielka Niedźwiedzica"
    assert names.constellation("UMa", "de") == "Ursa Major"
    assert names.star_name("sirius", "pl") == "Syriusz"
    assert names.star_name("sirius", "fr") == "Sirius"
    assert names.word(names.MOON, "xx") == "Moon"
    assert names.words(names.CARDINAL, "cs") == ("S", "V", "J", "Z")
