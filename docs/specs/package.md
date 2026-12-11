# Mod package (PKG)
What the mod ships and how it hooks into the game: modDesc.xml, the shipped files and the texts.

## modDesc and files
- **PKG-001** The mod's folder and zip are named `FS25_Liquid_Dumping` (no version in the name). modDesc.xml has
  descVersion 116, the author "DTM Mods, PropaineX", the English title "Liquid Dumping", the icon
  `icon_LiquidDumping.dds` and supports multiplayer.
- **PKG-002** Every file the mod loads ships with it.
- **PKG-003** The English description ends with the changelog of the current `<version>` (`Changelog <version>:`),
  the same lines as the top entry of PATCH_NOTES.md, which is that version.
- **PKG-004** The icon `icon_LiquidDumping.dds` is a 512 x 512 px DDS in BC1 (DXT1) with no mipmaps.
- **PKG-005** The first version is 1.0.0.0.

## Texts
- **PKG-010** The shop's one-line function text: "No questions asked. Liquids go in, you pay the hush money."
- **PKG-011** The description (shop and modDesc), in English:
  "Got a tank full of something you'd rather not explain? Back the truck up, open the valve and let it go down the
  hole. Milk, slurry, diesel, herbicide: if it pours, it goes. The guy who runs this place doesn't ask questions,
  but his silence isn't free. Every liter costs a little hush money, and the nastier the stuff, the more it takes
  to keep him quiet."
  The modDesc description adds the fee table (DRAIN-041 to DRAIN-048) after this text.
- **PKG-012** The fee is called "Hush money" in the game: in the F1 help at the drain, one line per liquid in the
  player's vehicle ("Hush money (<liquid>): $<fee> / 1,000 L"), and in the money popup when it is charged (the
  finances book it under "Other", DRAIN-050).
- **PKG-013** The drain's code lives in `scripts/LiquidDumping.lua` (liquid rule, fees, money type, F1 help) and
  `scripts/PlaceableLiquidDrain.lua` (the placeable specialization `liquidDrain`, its unload target, the hum and the
  needle). The placeable XML is `placeables/liquidDrain/liquidDrain.xml`.
