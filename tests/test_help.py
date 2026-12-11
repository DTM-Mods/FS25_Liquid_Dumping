"""The fee in the F1 help at the drain: DRAIN-051, PKG-012."""
from harness import check, new_game, test


def setup(game, distance):
    game.run(f"""
        drain = newDrain(true, true, 1, 100, 100)
        PlaceableLiquidDrain.onLoad(drain); PlaceableLiquidDrain.onFinalizePlacement(drain)
        local truckNode = #NODES + 1
        NODES[truckNode] = {{x = 100 + {distance}, y = 0, z = 100}}
        local trailer = {{getFillUnits = function() return {{
            {{fillType = {game.index('DIESEL')}, fillLevel = 30000}},
            {{fillType = {game.index('WHEAT')}, fillLevel = 500}},
        }} end}}
        local truck = {{rootNode = truckNode, getFillUnits = function() return {{
            {{fillType = {game.index('WATER')}, fillLevel = 0}},
        }} end}}
        truck.getChildVehicles = function() return {{truck, trailer}} end
        g_localPlayer = {{getCurrentVehicle = function() return truck end}}
    """)
    game.run("for _, l in ipairs(MOD_EVENT_LISTENERS) do l:update(16) end")


@test
def f1_shows_the_fee_for_each_liquid_on_board():
    game = new_game()
    setup(game, 8)
    texts = list(game.ev("PRINT_TEXTS").values())
    check(texts == ["Hush money (Diesel): $150 / 1,000 L"],
          f"DRAIN-051/PKG-012: one line for the diesel on the trailer, none for wheat or an empty tank, got {texts}")
    check(game.ev("#MISSING_TEXTS") == 0, "PKG-012: every text is in modDesc l10n")


@test
def nothing_shown_away_from_the_drain():
    game = new_game()
    setup(game, 40)
    check(game.ev("#PRINT_TEXTS") == 0, "DRAIN-051: the fee only shows at the drain")
