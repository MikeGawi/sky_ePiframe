"""The words of the plugin in the languages of ePiframe (``[General] language``):
the phases of the Moon, the planets, the cardinal points, the names of the
constellations and of the bright stars (an own table: Latin and the IAU names,
Polish where it has its own; the other languages use them as they are).
"""

from collections.abc import Mapping
from dataclasses import dataclass, field

DEFAULT = "en"
LANGUAGES = ("en", "pl", "de", "fr", "es", "it", "nl", "pt", "cs")

# new, waxing crescent, first quarter, waxing gibbous, full, waning gibbous,
# last quarter, waning crescent
PHASES = {
    "en": (
        "New Moon",
        "Waxing crescent",
        "First quarter",
        "Waxing gibbous",
        "Full Moon",
        "Waning gibbous",
        "Last quarter",
        "Waning crescent",
    ),
    "pl": (
        "Nów",
        "Przybywający sierp",
        "Pierwsza kwadra",
        "Przybywający garb",
        "Pełnia",
        "Ubywający garb",
        "Ostatnia kwadra",
        "Ubywający sierp",
    ),
    "de": (
        "Neumond",
        "Zunehmende Sichel",
        "Erstes Viertel",
        "Zunehmender Mond",
        "Vollmond",
        "Abnehmender Mond",
        "Letztes Viertel",
        "Abnehmende Sichel",
    ),
    "fr": (
        "Nouvelle lune",
        "Premier croissant",
        "Premier quartier",
        "Gibbeuse croissante",
        "Pleine lune",
        "Gibbeuse décroissante",
        "Dernier quartier",
        "Dernier croissant",
    ),
    "es": (
        "Luna nueva",
        "Luna creciente",
        "Cuarto creciente",
        "Gibosa creciente",
        "Luna llena",
        "Gibosa menguante",
        "Cuarto menguante",
        "Luna menguante",
    ),
    "it": (
        "Luna nuova",
        "Luna crescente",
        "Primo quarto",
        "Gibbosa crescente",
        "Luna piena",
        "Gibbosa calante",
        "Ultimo quarto",
        "Luna calante",
    ),
    "nl": (
        "Nieuwe maan",
        "Wassende sikkel",
        "Eerste kwartier",
        "Wassende maan",
        "Volle maan",
        "Afnemende maan",
        "Laatste kwartier",
        "Afnemende sikkel",
    ),
    "pt": (
        "Lua nova",
        "Lua crescente",
        "Quarto crescente",
        "Crescente gibosa",
        "Lua cheia",
        "Minguante gibosa",
        "Quarto minguante",
        "Lua minguante",
    ),
    "cs": (
        "Nov",
        "Dorůstající srpek",
        "První čtvrť",
        "Dorůstající Měsíc",
        "Úplněk",
        "Couvající Měsíc",
        "Poslední čtvrť",
        "Couvající srpek",
    ),
}
# the keys of the phases (the Home Assistant sensor)
PHASE_KEYS = (
    "new_moon",
    "waxing_crescent",
    "first_quarter",
    "waxing_gibbous",
    "full_moon",
    "waning_gibbous",
    "last_quarter",
    "waning_crescent",
)
LIT = {
    "en": "{percent}% lit",
    "pl": "oświetlenie {percent}%",
    "de": "{percent}% beleuchtet",
    "fr": "{percent}% éclairée",
    "es": "{percent}% iluminada",
    "it": "{percent}% illuminata",
    "nl": "{percent}% verlicht",
    "pt": "{percent}% iluminada",
    "cs": "osvětleno {percent} %",
}
MOON = {
    "en": "Moon",
    "pl": "Księżyc",
    "de": "Mond",
    "fr": "Lune",
    "es": "Luna",
    "it": "Luna",
    "nl": "Maan",
    "pt": "Lua",
    "cs": "Měsíc",
}
PLANETS = {  # mercury, venus, mars, jupiter, saturn
    "en": ("Mercury", "Venus", "Mars", "Jupiter", "Saturn"),
    "pl": ("Merkury", "Wenus", "Mars", "Jowisz", "Saturn"),
    "de": ("Merkur", "Venus", "Mars", "Jupiter", "Saturn"),
    "fr": ("Mercure", "Vénus", "Mars", "Jupiter", "Saturne"),
    "es": ("Mercurio", "Venus", "Marte", "Júpiter", "Saturno"),
    "it": ("Mercurio", "Venere", "Marte", "Giove", "Saturno"),
    "nl": ("Mercurius", "Venus", "Mars", "Jupiter", "Saturnus"),
    "pt": ("Mercúrio", "Vénus", "Marte", "Júpiter", "Saturno"),
    "cs": ("Merkur", "Venuše", "Mars", "Jupiter", "Saturn"),
}
CARDINAL = {  # north, east, south, west
    "en": ("N", "E", "S", "W"),
    "pl": ("Pn", "Wsch", "Pd", "Zach"),
    "de": ("N", "O", "S", "W"),
    "fr": ("N", "E", "S", "O"),
    "es": ("N", "E", "S", "O"),
    "it": ("N", "E", "S", "O"),
    "nl": ("N", "O", "Z", "W"),
    "pt": ("N", "L", "S", "O"),
    "cs": ("S", "V", "J", "Z"),
}

# the 88 constellations: Latin, Polish
CONSTELLATIONS = {
    "And": ("Andromeda", "Andromeda"),
    "Ant": ("Antlia", "Pompa"),
    "Aps": ("Apus", "Ptak Rajski"),
    "Aqr": ("Aquarius", "Wodnik"),
    "Aql": ("Aquila", "Orzeł"),
    "Ara": ("Ara", "Ołtarz"),
    "Ari": ("Aries", "Baran"),
    "Aur": ("Auriga", "Woźnica"),
    "Boo": ("Boötes", "Wolarz"),
    "Cae": ("Caelum", "Rylec"),
    "Cam": ("Camelopardalis", "Żyrafa"),
    "Cnc": ("Cancer", "Rak"),
    "CVn": ("Canes Venatici", "Psy Gończe"),
    "CMa": ("Canis Major", "Wielki Pies"),
    "CMi": ("Canis Minor", "Mały Pies"),
    "Cap": ("Capricornus", "Koziorożec"),
    "Car": ("Carina", "Kil"),
    "Cas": ("Cassiopeia", "Kasjopeja"),
    "Cen": ("Centaurus", "Centaur"),
    "Cep": ("Cepheus", "Cefeusz"),
    "Cet": ("Cetus", "Wieloryb"),
    "Cha": ("Chamaeleon", "Kameleon"),
    "Cir": ("Circinus", "Cyrkiel"),
    "Col": ("Columba", "Gołąb"),
    "Com": ("Coma Berenices", "Warkocz Bereniki"),
    "CrA": ("Corona Australis", "Korona Południowa"),
    "CrB": ("Corona Borealis", "Korona Północna"),
    "Crv": ("Corvus", "Kruk"),
    "Crt": ("Crater", "Puchar"),
    "Cru": ("Crux", "Krzyż Południa"),
    "Cyg": ("Cygnus", "Łabędź"),
    "Del": ("Delphinus", "Delfin"),
    "Dor": ("Dorado", "Złota Ryba"),
    "Dra": ("Draco", "Smok"),
    "Equ": ("Equuleus", "Źrebię"),
    "Eri": ("Eridanus", "Erydan"),
    "For": ("Fornax", "Piec"),
    "Gem": ("Gemini", "Bliźnięta"),
    "Gru": ("Grus", "Żuraw"),
    "Her": ("Hercules", "Herkules"),
    "Hor": ("Horologium", "Zegar"),
    "Hya": ("Hydra", "Hydra"),
    "Hyi": ("Hydrus", "Wąż Wodny"),
    "Ind": ("Indus", "Indianin"),
    "Lac": ("Lacerta", "Jaszczurka"),
    "Leo": ("Leo", "Lew"),
    "LMi": ("Leo Minor", "Mały Lew"),
    "Lep": ("Lepus", "Zając"),
    "Lib": ("Libra", "Waga"),
    "Lup": ("Lupus", "Wilk"),
    "Lyn": ("Lynx", "Ryś"),
    "Lyr": ("Lyra", "Lutnia"),
    "Men": ("Mensa", "Góra Stołowa"),
    "Mic": ("Microscopium", "Mikroskop"),
    "Mon": ("Monoceros", "Jednorożec"),
    "Mus": ("Musca", "Mucha"),
    "Nor": ("Norma", "Węgielnica"),
    "Oct": ("Octans", "Oktant"),
    "Oph": ("Ophiuchus", "Wężownik"),
    "Ori": ("Orion", "Orion"),
    "Pav": ("Pavo", "Paw"),
    "Peg": ("Pegasus", "Pegaz"),
    "Per": ("Perseus", "Perseusz"),
    "Phe": ("Phoenix", "Feniks"),
    "Pic": ("Pictor", "Malarz"),
    "Psc": ("Pisces", "Ryby"),
    "PsA": ("Piscis Austrinus", "Ryba Południowa"),
    "Pup": ("Puppis", "Rufa"),
    "Pyx": ("Pyxis", "Kompas"),
    "Ret": ("Reticulum", "Sieć"),
    "Sge": ("Sagitta", "Strzała"),
    "Sgr": ("Sagittarius", "Strzelec"),
    "Sco": ("Scorpius", "Skorpion"),
    "Scl": ("Sculptor", "Rzeźbiarz"),
    "Sct": ("Scutum", "Tarcza"),
    "Ser": ("Serpens", "Wąż"),
    "Sex": ("Sextans", "Sekstant"),
    "Tau": ("Taurus", "Byk"),
    "Tel": ("Telescopium", "Luneta"),
    "Tri": ("Triangulum", "Trójkąt"),
    "TrA": ("Triangulum Australe", "Trójkąt Południowy"),
    "Tuc": ("Tucana", "Tukan"),
    "UMa": ("Ursa Major", "Wielka Niedźwiedzica"),
    "UMi": ("Ursa Minor", "Mała Niedźwiedzica"),
    "Vel": ("Vela", "Żagiel"),
    "Vir": ("Virgo", "Panna"),
    "Vol": ("Volans", "Ryba Latająca"),
    "Vul": ("Vulpecula", "Lisek"),
}


@dataclass(frozen=True)
class NamedStar:
    """A bright star with a name: its place (J2000) and magnitude find it in
    the catalogue (``scripts/build_data.py``)."""

    name: str  # the IAU name
    ra: float
    dec: float
    magnitude: float
    own: dict[str, str] = field(default_factory=dict)  # names of a language


STARS = {
    "sirius": NamedStar("Sirius", 101.29, -16.72, -1.46, {"pl": "Syriusz"}),
    "canopus": NamedStar("Canopus", 95.99, -52.70, -0.72, {"pl": "Kanopus"}),
    "arcturus": NamedStar("Arcturus", 213.92, 19.18, -0.04, {"pl": "Arktur"}),
    "rigil": NamedStar("Rigil Kentaurus", 219.90, -60.83, -0.01),
    "vega": NamedStar("Vega", 279.23, 38.78, 0.03, {"pl": "Wega"}),
    "capella": NamedStar("Capella", 79.17, 46.00, 0.08, {"pl": "Kapella"}),
    "rigel": NamedStar("Rigel", 78.63, -8.20, 0.12),
    "procyon": NamedStar("Procyon", 114.83, 5.22, 0.38, {"pl": "Procjon"}),
    "achernar": NamedStar("Achernar", 24.43, -57.24, 0.46),
    "betelgeuse": NamedStar("Betelgeuse", 88.79, 7.41, 0.50, {"pl": "Betelgeza"}),
    "hadar": NamedStar("Hadar", 210.96, -60.37, 0.61),
    "altair": NamedStar("Altair", 297.70, 8.87, 0.77),
    "acrux": NamedStar("Acrux", 186.65, -63.10, 1.33),
    "aldebaran": NamedStar("Aldebaran", 68.98, 16.51, 0.85),
    "antares": NamedStar("Antares", 247.35, -26.43, 0.96),
    "spica": NamedStar("Spica", 201.30, -11.16, 0.98, {"pl": "Spika"}),
    "pollux": NamedStar("Pollux", 116.33, 28.03, 1.14, {"pl": "Polluks"}),
    "fomalhaut": NamedStar("Fomalhaut", 344.41, -29.62, 1.16),
    "deneb": NamedStar("Deneb", 310.36, 45.28, 1.25),
    "mimosa": NamedStar("Mimosa", 191.93, -59.69, 1.25),
    "regulus": NamedStar("Regulus", 152.09, 11.97, 1.35),
    "adhara": NamedStar("Adhara", 104.66, -28.97, 1.50),
    "castor": NamedStar("Castor", 113.65, 31.89, 1.98, {"pl": "Kastor"}),
    "shaula": NamedStar("Shaula", 263.40, -37.10, 1.63),
    "gacrux": NamedStar("Gacrux", 187.79, -57.11, 1.63),
    "bellatrix": NamedStar("Bellatrix", 81.28, 6.35, 1.64),
    "elnath": NamedStar("Elnath", 81.57, 28.61, 1.65),
    "alnilam": NamedStar("Alnilam", 84.05, -1.20, 1.70),
    "alnitak": NamedStar("Alnitak", 85.19, -1.94, 1.77),
    "alioth": NamedStar("Alioth", 193.51, 55.96, 1.77),
    "dubhe": NamedStar("Dubhe", 165.93, 61.75, 1.79),
    "mirfak": NamedStar("Mirfak", 51.08, 49.86, 1.80),
    "alkaid": NamedStar("Alkaid", 206.89, 49.31, 1.86),
    "polaris": NamedStar("Polaris", 37.95, 89.26, 2.02, {"pl": "Gwiazda Polarna"}),
    "algol": NamedStar("Algol", 47.04, 40.96, 2.12),
    "mizar": NamedStar("Mizar", 200.98, 54.93, 2.27),
    "denebola": NamedStar("Denebola", 177.26, 14.57, 2.14),
    "alpheratz": NamedStar("Alpheratz", 2.10, 29.09, 2.06),
    "hamal": NamedStar("Hamal", 31.79, 23.46, 2.00),
    "alphecca": NamedStar("Alphecca", 233.67, 26.71, 2.23),
    "rasalhague": NamedStar("Rasalhague", 263.73, 12.56, 2.08),
    "schedar": NamedStar("Schedar", 10.13, 56.54, 2.23),
    "kochab": NamedStar("Kochab", 222.68, 74.16, 2.08),
    "albireo": NamedStar("Albireo", 292.68, 27.96, 3.08),
}


def words(table: Mapping[str, tuple[str, ...]], language: str) -> tuple[str, ...]:
    return table.get(language, table[DEFAULT])


def word(table: Mapping[str, str], language: str) -> str:
    return table.get(language, table[DEFAULT])


def constellation(key: str, language: str) -> str:
    latin, polish = CONSTELLATIONS[key]
    return polish if language == "pl" else latin


def star_name(key: str, language: str) -> str:
    star = STARS[key]
    return star.own.get(language, star.name)
