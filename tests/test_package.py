"""The shipped files: PKG-001 to PKG-013, DRAIN-001, DRAIN-014, DRAIN-016."""
import re
import xml.etree.ElementTree as ET

from harness import MODDESC, ROOT, check, test

PLACEABLE = ET.parse(ROOT / "placeables" / "liquidDrain" / "liquidDrain.xml").getroot()


@test
def moddesc_basics():
    check(ROOT.name == "FS25_Liquid_Dumping", "PKG-001: folder name")
    check(MODDESC.get("descVersion") == "116", "PKG-001: descVersion 116")
    check(MODDESC.findtext("author") == "DTM Mods, PropaineX", "PKG-001: author")
    check(MODDESC.findtext("title/en") == "Liquid Dumping", "PKG-001: title")
    check(MODDESC.findtext("iconFilename") == "icon_LiquidDumping.dds", "PKG-001: icon")
    check(MODDESC.find("multiplayer").get("supported") == "true", "PKG-001: multiplayer")
    check(re.fullmatch(r"\d+\.\d+\.\d+\.\d+", MODDESC.findtext("version")), "PKG-005: version scheme")


@test
def changelog_matches_patch_notes():
    version = MODDESC.findtext("version")
    desc = MODDESC.findtext("description/en")
    check(f"Changelog {version}:" in desc, "PKG-003: the description ends with this version's changelog")
    notes = (ROOT / "PATCH_NOTES.md").read_text(encoding="utf-8")
    top = re.search(r"^## (\S+)", notes, re.M)
    check(top and top.group(1) == version, "PKG-003: PATCH_NOTES top entry is the current version")


@test
def texts():
    l10n = {t.get("name"): t.findtext("en") for t in MODDESC.find("l10n")}
    check(l10n["ld_function"] == "No questions asked. Liquids go in, you pay the hush money.", "PKG-010")
    desc = MODDESC.findtext("description/en")
    check("Every liter costs a little hush money, and the nastier the stuff, the more it takes to keep him quiet."
          in desc, "PKG-011: the description text")
    check(l10n["ld_hushMoney"] == "Hush money", "PKG-012")


@test
def shop_entry():
    store = PLACEABLE.find("storeData")
    check(store.findtext("category") == "fillableTanks", "DRAIN-001: store category")
    check(store.findtext("brush/category") == "buildings" and store.findtext("brush/tab") == "containers",
          "DRAIN-001: Buildings > Containers")
    check(store.findtext("price") == "7500" and store.findtext("dailyUpkeep") == "0", "DRAIN-001: $7,500, no upkeep")


@test
def tip_point_and_sound():
    trig = PLACEABLE.find("liquidDrain/unloadTrigger")
    check(trig is not None and trig.get("exactFillRootNode") and trig.get("fillTypes") is None,
          "DRAIN-014: one unload trigger, the drain decides the fill types")
    pump = PLACEABLE.find("liquidDrain/sounds/pump")
    check(pump.get("file") == "$data/vehicles/jungheinrich/efgS50S/sounds/efgS50S_loop.gls",
          "DRAIN-016: the EFG S50S loop")


@test
def code_files_ship():
    for rel in ["scripts/LiquidDumping.lua", "scripts/PlaceableLiquidDrain.lua",
                "placeables/liquidDrain/liquidDrain.xml"]:
        check((ROOT / rel).is_file(), f"PKG-013: {rel}")
    spec = MODDESC.find("placeableSpecializations/specialization")
    check(spec.get("name") == "liquidDrain" and (ROOT / spec.get("filename")).is_file(), "PKG-013: specialization")
    check(PLACEABLE.get("type") == MODDESC.find("placeableTypes/type").get("name"), "PKG-013: placeable type")


@test
def every_loaded_file_ships():
    """PKG-002 and PKG-004: checked once the model, icon and store image exist (i3d export)."""
    missing = []
    files = [MODDESC.findtext("iconFilename"), PLACEABLE.findtext("base/filename"), PLACEABLE.findtext("storeData/image")]
    for rel in files:
        if not (ROOT / rel).is_file():
            missing.append(rel)
    mapped = {m.get("id") for m in PLACEABLE.iter("i3dMapping")}
    used = set()
    for el in PLACEABLE.iter():
        for attr in ("node", "startNode", "endNode", "widthNode", "heightNode", "linkNode", "teleportNode",
                     "exactFillRootNode", "aiNode", "needleNode"):
            if el.get(attr) and not el.get(attr)[0].isdigit():
                used.add(el.get(attr))
    unmapped = sorted(used - mapped)
    check(not missing and not unmapped, f"PKG-002: missing files {missing}, unmapped nodes {unmapped}")
    dds = (ROOT / MODDESC.findtext("iconFilename")).read_bytes()
    check(dds[84:88] == b"DXT1" and int.from_bytes(dds[12:16], "little") == 512
          and int.from_bytes(dds[16:20], "little") == 512 and int.from_bytes(dds[28:32], "little") <= 1,
          "PKG-004: icon is 512x512 BC1 without mipmaps")
