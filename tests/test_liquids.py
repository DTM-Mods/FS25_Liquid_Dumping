"""What goes down the drain: DRAIN-020, DRAIN-021, DRAIN-022."""
from harness import BASE_LIQUIDS, check, new_game, test


def accepted(game, name):
    return game.ev(f"LiquidDumping.getIsLiquid(g_fillTypeManager:getFillTypeIndexByName('{name}'))")


@test
def every_base_liquid_is_accepted():
    game = new_game()
    for name in BASE_LIQUIDS:
        check(accepted(game, name), f"DRAIN-020: {name} must be accepted")


@test
def mod_liquid_is_accepted_by_the_blanket_rule():
    game = new_game()
    check(accepted(game, "WHEY"), "DRAIN-021: a mod fill type with no heap (WHEY) must be accepted")


@test
def slurry_counts_although_it_has_a_heap():
    game = new_game()
    check(accepted(game, "LIQUIDMANURE") and accepted(game, "DIGESTATE"),
          "DRAIN-021: slurry and digestate have a heap that can't be tipped and are liquids")


@test
def solids_gases_animals_and_wood_are_refused():
    game = new_game()
    for name in ["WHEAT", "MANURE", "FERTILIZER", "LIME", "GRAVEL"]:
        check(not accepted(game, name), f"DRAIN-022: solid {name} must be refused")
    for name in ["AIR", "METHANE", "ELECTRICCHARGE", "COW_ANGUS", "HORSE_BAY", "EGG", "WOOL", "TREESAPLINGS",
                 "WOOD", "UNKNOWN"]:
        check(not accepted(game, name), f"DRAIN-021: {name} must be refused")


@test
def table_is_built_on_first_use_before_the_mission_starts():
    game = new_game(start=False)
    check(accepted(game, "WATER"), "DRAIN-021: an unload before mission start must still find the liquids")
