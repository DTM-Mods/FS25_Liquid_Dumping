"""A small stand-in for Farming Simulator 25, enough to run the mod's real scripts offline.

tests/game.lua holds the engine stubs. `new_game()` loads it into Lua 5.1 (the lupa package), adds a set of fill
types like the base game's (plus two from a pretend mod), then loads the mod's scripts unchanged: the
extraSourceFiles and the placeable specialization, as modDesc.xml lists them. The English texts come from modDesc.

Tests use `test` to register themselves, `check` to assert, and `new_game()` for a fresh game with the mod loaded.
"""
import pathlib
import re
import xml.etree.ElementTree as ET

try:
    import lupa.lua51 as lupa_lua  # lupa 2.x ships several Lua versions; the game runs 5.1
except ImportError:  # pragma: no cover
    import lupa as lupa_lua

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOD_DIR = ROOT.as_posix() + "/"
MODDESC = ET.parse(ROOT / "modDesc.xml").getroot()
SCRIPTS = [f.get("filename") for f in MODDESC.find("extraSourceFiles")] + \
          [s.get("filename") for s in MODDESC.find("placeableSpecializations")]

# GIANTS Lua has `continue`, Lua 5.1 doesn't (as DTM-Mods/.github ci/fs25_mod.py does in its Lua check)
CONTINUE_RE = re.compile(r"(?<![\w.:'\"])continue(?![\w])")

# name, heap (None = no heap, "tip", "notip"), categories, title
FILL_TYPES = [
    ("UNKNOWN", None, [], "Unknown"),
    ("WATER", None, ["LIQUID"], "Water"),
    ("MILK", None, ["LIQUID"], "Milk"),
    ("GOATMILK", None, [], "Goat milk"),
    ("BUFFALOMILK", None, ["LIQUID"], "Buffalo milk"),
    ("DIESEL", None, ["LIQUID"], "Diesel"),
    ("DEF", None, ["LIQUID"], "DEF"),
    ("LIQUIDFERTILIZER", None, ["SPRAYER"], "Liquid fertilizer"),
    ("HERBICIDE", None, ["SPRAYER"], "Herbicide"),
    ("LIQUIDSEEDTREATMENT", None, [], "Liquid seed treatment"),
    ("SILAGE_ADDITIVE", None, [], "Silage additive"),
    ("LIQUIDMANURE", "notip", ["SLURRYTANK"], "Slurry"),
    ("DIGESTATE", "notip", ["SLURRYTANK"], "Digestate"),
    ("GRAPEJUICE", None, ["PRODUCT"], "Grape juice"),
    ("SUNFLOWER_OIL", None, ["PRODUCT"], "Sunflower oil"),
    ("CANOLA_OIL", None, ["PRODUCT"], "Canola oil"),
    ("OLIVE_OIL", None, ["PRODUCT"], "Olive oil"),
    ("RICE_OIL", None, ["PRODUCT"], "Rice oil"),
    # solids and the things the rule must keep out
    ("WHEAT", "tip", ["BULK"], "Wheat"),
    ("MANURE", "tip", ["BULK"], "Manure"),
    ("FERTILIZER", "tip", ["BULK"], "Fertilizer"),
    ("LIME", "tip", ["BULK"], "Lime"),
    ("AIR", None, [], "Air"),
    ("METHANE", None, ["PRODUCT_BGA"], "Methane"),
    ("ELECTRICCHARGE", None, ["PRODUCT_BGA"], "Electric charge"),
    ("COW_ANGUS", None, ["ANIMAL"], "Angus"),
    ("HORSE_BAY", None, ["HORSE"], "Horse"),
    ("EGG", None, ["PIECE"], "Eggs"),
    ("WOOL", None, ["PIECE"], "Wool"),
    ("TREESAPLINGS", None, ["PIECE"], "Saplings"),
    ("WOOD", None, [], "Wood"),
    # a pretend mod: one liquid, one heap
    ("WHEY", None, [], "Whey"),
    ("GRAVEL", "tip", [], "Gravel"),
]
BASE_LIQUIDS = ["MILK", "GOATMILK", "BUFFALOMILK", "WATER", "DIESEL", "DEF", "LIQUIDFERTILIZER", "HERBICIDE",
                "LIQUIDSEEDTREATMENT", "SILAGE_ADDITIVE", "LIQUIDMANURE", "DIGESTATE", "GRAPEJUICE",
                "SUNFLOWER_OIL", "CANOLA_OIL", "OLIVE_OIL", "RICE_OIL"]

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def near(a, b, tol=1e-6):
    return a is not None and b is not None and abs(a - b) <= tol


def english_texts():
    return {t.get("name"): t.findtext("en") for t in MODDESC.find("l10n")}


class Game:
    def __init__(self):
        self.lua = lupa_lua.LuaRuntime(unpack_returned_tuples=True)
        g = self.lua.globals()
        g.MOD_DIR = MOD_DIR
        g.L10N = self.lua.table_from(english_texts())
        self._load = self.lua.eval(
            "function(src, name) local f, err = loadstring(src, '@' .. name); if not f then error(err) end; f() end")
        self._load((ROOT / "tests" / "game.lua").read_text(encoding="utf-8"), "tests/game.lua")
        for name, heap, cats, title in FILL_TYPES:
            self.ev("addFillType")(name, heap, self.lua.table_from(cats), title)
        for rel in SCRIPTS:
            text = (ROOT / rel).read_text(encoding="utf-8")
            self._load(CONTINUE_RE.sub("do end", text), rel)

    def run(self, code):
        self._load(code, "test")

    def ev(self, expr):
        return self.lua.eval(expr)

    def index(self, name):
        return self.ev(f"g_fillTypeManager:getFillTypeIndexByName('{name}')")

    def start_mission(self):
        self.run("for _, l in ipairs(MOD_EVENT_LISTENERS) do if l.loadMap then l:loadMap('map') end end; "
                 "Mission00.onStartMission()")


def new_game(start=True):
    game = Game()
    if start:
        game.start_mission()
    return game
