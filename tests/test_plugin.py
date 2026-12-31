from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from PIL import Image

from epiframe.config.manager import ConfigManager
from epiframe.plugins.schedule import Schedule
from epiframe.plugins.testing import MakePlugin, MakeTile, check_plugin
from epiframe.tiles.model import Edge, TileSize
from epiframe.tiles.theme import ThemeName
from sky_ePiframe import _plugin, astro, moontile
from sky_ePiframe._plugin import KINDS, MAP_ID, Plugin
from sky_ePiframe.names import PHASE_KEYS

ROOT = Path(__file__).resolve().parent.parent
NOW = datetime(2027, 1, 5, 20, 0).astimezone()
PLACE = {"latitude": "52.23", "longitude": "21.01"}
FRAME_NOW = _plugin._now  # before the fixture replaces it


@pytest.fixture(autouse=True)
def now(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_plugin, "_now", lambda: NOW)


def sky(make_plugin: MakePlugin, **entries: str) -> Plugin:
    made = make_plugin(**entries)
    assert isinstance(made, Plugin)
    return made


@pytest.fixture
def plugin(make_plugin: MakePlugin) -> Plugin:
    return sky(make_plugin, **PLACE)


def test_plugin_checks(make_plugin: MakePlugin, make_tile: MakeTile) -> None:
    """The checks of ePiframe for every plugin: every size and theme."""
    check_plugin(make_plugin(**PLACE), make_tile)


def test_config_file_is_the_default() -> None:
    assert (ROOT / "config.cfg").read_text() == (
        ROOT / "default" / "config.default"
    ).read_text()


def test_metadata(plugin: Plugin) -> None:
    assert plugin.name == "Sky"
    assert plugin.requires == "2.7"
    assert plugin.cache_photos is False
    assert [kind.key for kind in plugin.tile_kinds()] == ["moon"]
    assert plugin.schedule() == Schedule(at=("0:00",))
    assert plugin.refresh(MagicMock()) is True


def test_place(make_plugin: MakePlugin, global_config: ConfigManager) -> None:
    plugin = sky(make_plugin)
    with pytest.raises(ValueError, match="No place"):
        _ = plugin.place
    global_config.set("lat", "-33.9")
    global_config.set("lon", "18.4")
    assert (plugin.place.latitude, plugin.place.longitude) == (-33.9, 18.4)


def test_the_star_map_source(plugin: Plugin, tmp_path: Path) -> None:
    assert plugin.is_source()
    (photo,) = plugin.source_photos()
    assert photo.id == MAP_ID
    path = plugin.fetch_photo(photo, tmp_path, "picked")
    with Image.open(path) as image:
        assert path.name == "picked.png"
        assert image.size == (800, 480)


def test_a_vertical_frame(plugin: Plugin, global_config: ConfigManager) -> None:
    global_config.set("horizontal", "0")
    assert plugin.map_size() == (480, 800)


def test_no_star_map_no_source(make_plugin: MakePlugin) -> None:
    assert not make_plugin(star_map="0", **PLACE).is_source()


def test_map_settings(make_plugin: MakePlugin, global_config: ConfigManager) -> None:
    global_config.set("language", "pl")
    plugin = sky(make_plugin, view="south", magnitude="4.5", names="0", **PLACE)
    settings = plugin.map_settings()
    assert (settings.view, settings.magnitude, settings.names, settings.lines) == (
        "south",
        4.5,
        False,
        True,
    )
    assert settings.language == "pl"


def test_sensors(plugin: Plugin) -> None:
    sensors = {sensor.key: sensor for sensor in plugin.sensors()}
    assert list(sensors) == [
        "moon_phase",
        "moon_lit",
        "next_full_moon",
        "next_new_moon",
    ]
    assert sensors["moon_phase"].value() in PHASE_KEYS
    assert sensors["moon_phase"].options == PHASE_KEYS
    assert 0 <= int(sensors["moon_lit"].value() or 0) <= 100
    assert str(sensors["next_new_moon"].value()).startswith("2027-01-07T")
    assert str(sensors["next_full_moon"].value()).startswith("2027-01-22T")


@pytest.mark.parametrize(
    "size", [TileSize.SMALL, TileSize.WIDE, TileSize.LARGE, TileSize.STRIP]
)
def test_tiles_draw_the_moon(
    plugin: Plugin, make_tile: MakeTile, size: TileSize
) -> None:
    tile = make_tile(size, Edge.BOTTOM, kind="moon")
    plugin.draw_tile(tile)
    assert len(tile.pictures) == 1  # the Moon, dithered like the photo


def test_tile_texts() -> None:
    moon = moontile.MoonNow.at(NOW, astro.Place(52.23, 21.01))
    lines = moontile.texts(moon, "pl", set(moontile.SHOWN))
    assert lines[0] == "Ubywający sierp"
    assert lines[1].startswith("oświetlenie ")
    assert lines[2].startswith(moontile.RISE + " ")
    assert lines[3:] == ["Nów 7 stycznia", "Pełnia 22 stycznia"]
    assert moontile.texts(moon, "en", set()) == ["Waning crescent"]


def test_no_rise_on_a_day() -> None:
    moon = moontile.MoonNow(NOW, 100, 0.4, astro.RiseSet(None, None), NOW, NOW)
    assert (
        moontile.texts(moon, "en", {"rise"})[1]
        == f"{moontile.RISE} \u2013  {moontile.SET} \u2013"
    )


def test_a_tile_too_small_for_text(plugin: Plugin, make_tile: MakeTile) -> None:
    tile = make_tile(TileSize.CELLS, cells=(1, 1), kind="moon")
    tile.image = tile.image.resize((40, 40))
    plugin.draw_tile(tile)  # only the picture
    assert len(tile.pictures) == 1


def test_the_south(make_plugin: MakePlugin, make_tile: MakeTile) -> None:
    plugin = make_plugin(latitude="-33.9", longitude="18.4")
    tile = make_tile(
        TileSize.WIDE, theme=ThemeName.DARK, kind="moon", settings={"show": "lit"}
    )
    plugin.draw_tile(tile)
    assert len(tile.pictures) == 1


def test_kind_options() -> None:
    (kind,) = KINDS
    assert kind.options[0].name == "show"


def test_the_time_of_the_frame() -> None:
    assert FRAME_NOW().tzinfo is not None
