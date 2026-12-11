# The drain (DRAIN)
A sketchy back-woods dumping spot the player buys in the shop and places like any other placeable: a worn-out pump
station on a cracked concrete pad. Any vehicle carrying a liquid drives into the lane, unloads at the tip point,
and the liquid is gone, for a fee (hush money).

## Shop and placing
- **DRAIN-001** The drain is a placeable in the shop next to the liquid fertilizer tank and the fertilizer bins:
  store category `fillableTanks`, and in construction mode under Buildings > Containers (`<brush>` category
  `buildings`, tab `containers`, as base `meridian/liquidFlatBottomTank1630`). It costs $7,500 and has no upkeep.
- **DRAIN-002** The pad sits flush with the ground: placing it levels the terrain under it, and vehicles drive onto
  it from either side. [manual]
- **DRAIN-003** Selling the drain refunds what the game normally refunds for a placeable. [manual]

## The look
Reference: `Reference/Three flush cast-iron lids beneath pump.png` (for modeling only; it never ships and nothing
is traced or textured from it). Layout: `docs/mockups/layout_mockup_v3.png`.

- **DRAIN-010** A small pump station: a rusty steel skid frame carrying a green cast centrifugal pump with a
  flanged pipe elbow, a gate valve with a handwheel on top and a round pressure gauge, next to an electric motor
  under a small corrugated-iron roof. [manual]
- **DRAIN-011** A ribbed hose with a brass coupling lies coiled on the ground beside the pump. It is decoration
  only: it never moves and never connects to a vehicle (the base game has no hose from a placeable to a vehicle). [manual]
- **DRAIN-012** In front of the pump are three round manholes in a row, open. Each cast-iron checker-plate lid is
  off and slid back, lying flat on the ground behind its hole, as in the top two pictures of the reference. The
  liquid goes into the manholes (DRAIN-014). [manual]
- **DRAIN-013** The layout, seen from above with the pump at the back: a concrete pad 6 m wide and 7 m deep. The
  pump skid (about 2.4 x 0.8 m, sized to the pump and motor as in the reference) and the hose coil sit along the back; the three manholes (1 m across) are in a row in
  front of it, 2 m apart, the middle one on the pad's center line. South of the holes a 3 m wide lane runs straight
  across the pad from side to side, which a truck drives through in either direction; a 2.55 m wide tanker in the
  lane stays clear of the holes. [manual]
- **DRAIN-014** The tip point is the manholes: a truck pulls up in the lane beside them and unloads. The unload area
  is the strip of the lane alongside the row of manholes, across the whole pad width, so a tanker unloads wherever
  its outlet is along that strip, whether the outlet is at the side or the back. There is no grate or other
  opening in the ground. [manual]
- **DRAIN-052** The unload area reaches from the pad up to 4.5 m, so tankers that find the tip point with a
  trigger volume high on the tank (e.g. the Man Milk Pack, outlet trigger about 2.5 m up) get the tip prompt as well
  as tankers that look straight down. [manual]
- **DRAIN-015** Everything looks run down: rusted steel, chipped green paint on the pump, tarnished brass. The
  whole shed over the motor (posts, rails, rafters and the corrugated roof) was once painted an ugly mustard
  yellow, now faded, dirty and mostly rusted through. The concrete pad is
  cracked, chipped and broken at the edges, stained and weathered, with weeds in the cracks. It must look like a
  sketchy operation where you pay to dump chemicals quietly, not a clean municipal facility. [manual]
- **DRAIN-016** While liquid is going into the drain, the pump's electric motor hums, heard near the station
  and fading with distance, and fading in and out briefly as it starts and stops. The sound is the base-game
  Jungheinrich EFG S50S electric motor loop (`$data/vehicles/jungheinrich/efgS50S/sounds/efgS50S_loop.gls`), played
  at a fixed motor speed and turned up so it is clearly heard (final volume set by ear in game). It is the only
  sound, the same for every player, and needs no DLC. Meanwhile the pressure gauge needle swings up from zero to a
  working pressure and trembles slightly there. When the unloading stops, the hum stops and the needle sinks back
  to zero over about a second. Nothing else on the station moves. [manual]
- **DRAIN-017** The hum plays through the game's sound system like the user's Lizard SLT16S power-pack sound does
  (`PowerPackSound.lua`: the sample loaded from the game's data with `g_soundManager:loadSampleFromXML`, then
  `setSampleLoopSynthesisRPM` and `setSampleLoopSynthesisLoadFactor` while it plays); no audio file is copied into
  the mod.
- **DRAIN-018** In multiplayer every player near the station hears the hum and sees the needle while anyone is
  unloading into it. [manual]
- **DRAIN-019** The model and its textures are built for this mod (Blender, then GIANTS Editor), not taken from
  another mod and not traced or textured from the reference image. It is modeled to look as close to the
  reference as possible: real detailed shapes (round pump casing with bolted flanges, spoked handwheel, gauge with
  glass, bezel and needle, ribbed motor housing with cooling fins, corrugated roof sheets, ribbed hose, raised
  checker pattern on the lids, cracked concrete), smooth curves and beveled edges, no boxy blockout shapes. [manual]
## What it takes
- **DRAIN-020** The drain accepts every base-game liquid: MILK, GOATMILK, BUFFALOMILK, WATER, DIESEL, DEF,
  LIQUIDFERTILIZER, HERBICIDE, LIQUIDSEEDTREATMENT, SILAGE_ADDITIVE, LIQUIDMANURE, DIGESTATE, GRAPEJUICE,
  SUNFLOWER_OIL, CANOLA_OIL, OLIVE_OIL and RICE_OIL.
- **DRAIN-021** Liquids added by other mods are accepted too (fee in DRAIN-046), by one blanket rule checked when the
  map loads: a fill type counts as a liquid when it cannot be tipped on the ground as a pile (the game has no heap
  for it, or its heap is marked as not tippable, as slurry and digestate are) and it is not an animal, a bale, wood,
  a tree, a sapling, a piece good (the game's PIECE category: eggs, wool), a gas (AIR, METHANE) or electric charge
  (ELECTRICCHARGE). If it pours out of a tanker, it goes in.
- **DRAIN-022** Solid goods (grain, root crops, chaff, manure, lime, fertilizer and so on), bales, pallets, logs and
  animals are not accepted.
- **DRAIN-023** There is no limit on how much the drain takes: it never fills up.

## Unloading into it
- **DRAIN-030** A vehicle that unloads to objects (milk and water trailers, slurry tankers, sprayers, fuel trailers)
  unloads into the drain when its discharge point is over the tip point, the same way it unloads at a selling
  point. [manual]
- **DRAIN-031** The liquid unloaded into the drain disappears. The drain never pays for it; it charges the disposal
  fee (DRAIN-040 to DRAIN-051).
- **DRAIN-032** AI helpers (Courseplay, AutoDrive) can use the drain as an unload point: AutoDrive unloads into it
  the way a player's discharge does. The base game's own helper and Courseplay only list selling and unloading
  stations, which the drain is not, so they may not offer it. [manual] [todo]

## Disposal fee
A fixed fee per 1,000 liters for each liquid, by how harsh it is, not by what it is worth: every chemical costs more
to dump than every food, on every map and in every season. A full 30,000 L tanker is shown for each tier.

- **DRAIN-040** The fee is the same on every map and in every season; the price of the liquid plays no part in it.
- **DRAIN-041** Clean: WATER costs $10 per 1,000 L (30,000 L = $300).
- **DRAIN-042** Farm waste: LIQUIDMANURE and DIGESTATE cost $20 per 1,000 L (30,000 L = $600).
- **DRAIN-043** Food: MILK, GOATMILK, BUFFALOMILK and GRAPEJUICE cost $30 per 1,000 L (30,000 L = $900).
- **DRAIN-044** Oils: SUNFLOWER_OIL, CANOLA_OIL, OLIVE_OIL and RICE_OIL cost $50 per 1,000 L (30,000 L = $1,500).
- **DRAIN-045** Mild chemicals: DEF, SILAGE_ADDITIVE and LIQUIDSEEDTREATMENT cost $80 per 1,000 L
  (30,000 L = $2,400).
- **DRAIN-046** Liquids from other mods (any accepted liquid not named in DRAIN-041 to DRAIN-048) cost $50 per
  1,000 L (30,000 L = $1,500).
- **DRAIN-047** Fertilizer: LIQUIDFERTILIZER costs $100 per 1,000 L (30,000 L = $3,000).
- **DRAIN-048** Harsh chemicals: HERBICIDE and DIESEL cost $150 per 1,000 L (30,000 L = $4,500).
- **DRAIN-049** The fee is charged to the farm whose vehicle unloads, as the liquid goes in, in proportion to the
  liters unloaded (an unload stopped halfway pays for what went in). In multiplayer the server charges it. Which
  farms may unload follows the game's access rules for the owner's buildings; each pays its own fee.
- **DRAIN-050** The fee shows in the farm's finances as an expense in the "Other" column (the game has no way to add
  a new column), and the money popup when it is charged shows the name in PKG-012.
- **DRAIN-051** Before unloading, the player can see the fee per 1,000 L of the liquid in their tanker at the
  drain, in the F1 help (PKG-012).
