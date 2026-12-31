<img src="https://github.com/MikeGawi/sky_ePiframe/blob/master/assets/star_map.png" width="800">

# Sky_ePiframe

<img src="https://raw.githubusercontent.com/MikeGawi/sky_ePiframe/badges/tests.svg" alt="tests"> <img src="https://raw.githubusercontent.com/MikeGawi/sky_ePiframe/badges/coverage.svg" alt="coverage"> <img src="https://raw.githubusercontent.com/MikeGawi/sky_ePiframe/badges/ruff.svg" alt="ruff"> <img src="https://raw.githubusercontent.com/MikeGawi/sky_ePiframe/badges/mypy.svg" alt="mypy"> <img src="https://raw.githubusercontent.com/MikeGawi/sky_ePiframe/badges/epiframe.svg" alt="ePiframe">

The sky over the frame on [ePiframe](https://github.com/MikeGawi/ePiframe): the Moon in its phase in a tile, and the
star map of the sky now as photos among the others. Everything is computed on the frame: no external service, no
key, works offline.

This plugin has been created with the [ePiframe_plugin](https://github.com/MikeGawi/ePiframe_plugin) template.

## Requirements

* [ePiframe](https://github.com/MikeGawi/ePiframe) 2.7 or newer (kinds of tile with their own settings). An older
  ePiframe doesn't load the plugin and says so in the log and on the *Plugins* page. The Home Assistant sensors need
  2.7 with the plugin sensors; without them the rest works.
* Nothing else to install.

## The Moon tile

<img src="https://github.com/MikeGawi/sky_ePiframe/blob/master/assets/moon_tiles.png" width="800">

* The *Moon* tile is placed on the *Tiles* page of the WebUI (*Plugins → Tiles*) in any size: *small*, *wide*,
  *large*, a *strip* along an edge or *cells* (any rectangle of cells).
* It shows a photo of the Moon lit as it is now (the unlit part faintly, as the earthshine; upside down south of the
  equator) and the name of the phase. As the room allows, and as the tile's *Show* setting picks:
  * the lit part, %;
  * today's moonrise and moonset (a dash when there is none that day);
  * the dates of the next full and new Moon.
* A wide tile has the picture on the left, a tall one on top; a small one has the picture with the name and one line
  more under it. The lines are as big as they all fit; the last ones go when even the smallest readable text doesn't.
* The picture is dithered like the photo on e-Paper; the texts follow the tile theme of ePiframe (light, dark, clear
  on the photo) and `[General] language` (en, pl, de, fr, es, it, nl, pt, cs).
* The tile is drawn at every photo change.

## The star map

<img src="https://github.com/MikeGawi/sky_ePiframe/blob/master/assets/star_map_south.png" width="800">

* With `star_map` on, the plugin is a photo source: a map of the sky over the place at the moment it is shown, in the
  size of the display. When it comes is set on the *Cadence* tab of ePiframe like for every plugin source (e.g. every
  5th picture, or instead of the photos after sunset). It isn't kept in the cache: it is made new every time.
* The view (`view`): `sky`, the whole sky in a circle (the zenith in the middle, the north at the top, the east on the
  left, as seen looking up), or one direction (`north`, `east`, `south`, `west`) with the horizon at the bottom,
  240° across.
* It shows the stars down to `magnitude` (bigger: brighter), the lines of the constellations, the planets from Mercury
  to Saturn (in the accent color of the display, if it has one), the Moon in its phase, and the names of the planets,
  the bright stars and the constellations, without covering each other. The caption has the date, the time and the
  place.
* On a display with grays the lines and the names are gray; on black and white everything is white, the lines dotted.
* The rest of a photo area of another shape is filled with `background_color` of ePiframe: black suits the map.

## Home Assistant

With the MQTT connection of ePiframe on, the plugin adds the sensors of the Moon to the frame's device: the phase
(`moon_phase`: `new_moon`, `waxing_crescent`, `first_quarter`, `waxing_gibbous`, `full_moon`, `waning_gibbous`,
`last_quarter`, `waning_crescent`), the lit part (`moon_lit`, %) and the moments of the next full and new Moon
(`next_full_moon`, `next_new_moon`).

## Accuracy

The positions are computed with short published formulas: the Sun (the USNO formula), the Moon (Schlyter, with the
main perturbations), the planets (the Keplerian elements of Standish, JPL). The tests check them against
[JPL Horizons](https://ssd.jpl.nasa.gov/horizons/) and the [USNO](https://aa.usno.navy.mil/data/api) phases and
moonrise: the Sun and the planets within a few arc minutes, the Moon within 5′, the moments of the phases within
minutes, the moonrise and moonset within 2 minutes. Plenty for a map and a tile; not for a telescope.

## Installation

On ePiframe 2.7 or newer: *Plugins - Install* in the WebUI (the service restarts by itself after a short countdown).

By hand, on working ePiframe:

* Clone to ePiframe plugins path:
	```
	cd <ePiframe path>/plugins
	git clone https://github.com/MikeGawi/sky_ePiframe sky_ePiframe
	```

OR

* Download and extract:
	```
	cd <ePiframe path>/plugins
	wget -q https://github.com/MikeGawi/sky_ePiframe/archive/master.zip -O sky_ePiframe.zip
	unzip sky_ePiframe.zip
	mv sky_ePiframe-master sky_ePiframe
	rm sky_ePiframe.zip
	```

With the ePiframe DEB package the plugins folder is */var/lib/epiframe/plugins* (owned by the `epiframe` user:
`cd /var/lib/epiframe/plugins` and `sudo -u epiframe git clone ...`).

The plugin folder name must stay a valid Python name (letters, digits, `_`), e.g. `sky_ePiframe`: ePiframe
skips plugins in folders with dashes or dots.

## Configuration

* Configure with the file [*config.cfg*](https://github.com/MikeGawi/sky_ePiframe/blob/master/config.cfg) inside
  *ePiframe_path/plugins/sky_ePiframe*

OR

* In ePiframe WebUI (if enabled) under *Plugins - Sky*

| Entry | Default | |
|-------|---------|---|
| `is_enabled` | `0` | Turn the plugin on |
| `latitude`, `longitude` | empty | The place of the sky in decimal degrees (the south and the west negative); empty: `lat` and `lon` of ePiframe |
| `star_map` | `1` | The star map as a photo source |
| `view` | `sky` | `sky` (the whole sky) or one direction: `north`, `east`, `south`, `west` |
| `magnitude` | `5.0` | The faintest stars drawn, 1 - 6.5 (6.5: all of the catalogue, about what the eye sees on a dark night) |
| `constellation_lines` | `1` | Draw the lines of the constellations |
| `names` | `1` | Write the names of the planets, bright stars and constellations (the constellations in Latin, in Polish in Polish) |

The *Show* setting of the Moon tile is set on the *Tiles* page. Check the configuration with `epiframe check-config`
and place the tile on the *Tiles* page.

## Development

The tests run in the ePiframe environment (a checkout of ePiframe 2.7 or newer, set up with `uv sync`; the test
fixtures are in `epiframe.plugins.testing`):

```
cd <ePiframe checkout>/plugins
git clone https://github.com/MikeGawi/sky_ePiframe sky_ePiframe
cd sky_ePiframe
uv run --project ../.. ruff check . && uv run --project ../.. ruff format --check .
uv run --project ../.. pytest --cov
(cd .. && uv run --project .. mypy --config-file sky_ePiframe/pyproject.toml -p sky_ePiframe)
```

The plugin reads only `data/`; [scripts/build_data.py](scripts/build_data.py) makes it again from the sources below
(only needed to change it).

The [workflow](.github/workflows/plugin.yml) runs the same on every push and pull request (the shared workflow of
[ePiframe_plugin](https://github.com/MikeGawi/ePiframe_plugin/blob/master/docs/SETUP.md#ci-and-badges)) and keeps
the badges up to date.

## Credits

* The photo of the Moon: NASA's Scientific Visualization Studio,
  [Moon Phase and Libration](https://svs.gsfc.nasa.gov/5048); LRO, LROC mosaic: Arizona State University.
* The photo under the clear tiles of the sample picture above (only in `assets/`, not in the plugin): NASA/Bill
  Ingalls, [Moonrise on the 50th Anniversary of the Apollo 11 Launch](https://images.nasa.gov/details/NHQ201907160022).
* The stars: the Yale Bright Star Catalogue, 5th revised edition (D. Hoffleit and W. H. Warren Jr., NASA Astronomical
  Data Center, 1991).
* The lines and the name places of the constellations:
  [d3-celestial](https://github.com/ofrohn/d3-celestial), © 2015 Olaf Frohn, BSD-3-Clause; the notice is in
  [data/LICENSE-d3-celestial.txt](data/LICENSE-d3-celestial.txt).

## License

[LGPL-2.1](LICENSE), the data as in *Credits*. The fonts and the drawing come from ePiframe.
