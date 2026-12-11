"""The hush money: DRAIN-040 to DRAIN-050."""
from harness import check, near, new_game, test

TIERS = {
    "DRAIN-041": (["WATER"], 10),
    "DRAIN-042": (["LIQUIDMANURE", "DIGESTATE"], 20),
    "DRAIN-043": (["MILK", "GOATMILK", "BUFFALOMILK", "GRAPEJUICE"], 30),
    "DRAIN-044": (["SUNFLOWER_OIL", "CANOLA_OIL", "OLIVE_OIL", "RICE_OIL"], 50),
    "DRAIN-045": (["DEF", "SILAGE_ADDITIVE", "LIQUIDSEEDTREATMENT"], 80),
    "DRAIN-046": (["WHEY"], 50),
    "DRAIN-047": (["LIQUIDFERTILIZER"], 100),
    "DRAIN-048": (["HERBICIDE", "DIESEL"], 150),
}


@test
def fee_tiers_per_1000_liters():
    game = new_game()
    for req, (names, fee) in TIERS.items():
        for name in names:
            got = game.ev(f"LiquidDumping.getFeePer1000({game.index(name)})")
            check(got == fee, f"{req}: {name} must cost ${fee} per 1,000 L, got {got}")
            full = game.ev(f"LiquidDumping.getFee({game.index(name)}, 30000)")
            check(near(full, fee * 30), f"{req}: 30,000 L of {name} must cost ${fee * 30}, got {full}")


@test
def chemicals_cost_more_than_food():
    game = new_game()
    food = max(game.ev(f"LiquidDumping.getFeePer1000({game.index(n)})")
               for n in ["MILK", "GOATMILK", "BUFFALOMILK", "GRAPEJUICE", "OLIVE_OIL"])
    for n in ["DEF", "SILAGE_ADDITIVE", "LIQUIDSEEDTREATMENT", "LIQUIDFERTILIZER", "HERBICIDE", "DIESEL"]:
        check(game.ev(f"LiquidDumping.getFeePer1000({game.index(n)})") > food,
              f"DRAIN-040: {n} must cost more than every food")


@test
def fee_is_pro_rata_and_charged_to_the_unloading_farm():
    game = new_game()
    game.run(f"LiquidDumping.chargeFee(3, {game.index('DIESEL')}, 250)")
    money = game.ev("MONEY[1]")
    check(money is not None and near(money.amount, -37.5), "DRAIN-049: 250 L of diesel must cost $37.50")
    check(money.farmId == 3, "DRAIN-049: the unloading farm pays")
    check(money.addChange, "DRAIN-050: the charge shows in the money popup")


@test
def fee_is_booked_as_hush_money_under_other():
    game = new_game()
    t = game.ev("MONEY_TYPES[1]")
    check(t is not None and t.statistic == "other", "DRAIN-050: the fee is booked in the Other column")
    check(game.ev("L10N[MONEY_TYPES[1].title]") == "Hush money", "PKG-012: the expense is called Hush money")
    game.run(f"LiquidDumping.chargeFee(1, {game.index('WATER')}, 1000)")
    check(game.ev("MONEY[1].moneyType == MONEY_TYPES[1]"), "DRAIN-050: the charge uses the Hush money type")


@test
def spectators_and_nothing_cost_nothing():
    game = new_game()
    game.run(f"LiquidDumping.chargeFee(0, {game.index('WATER')}, 1000)")
    game.run(f"LiquidDumping.chargeFee(1, {game.index('WATER')}, 0)")
    check(game.ev("#MONEY") == 0, "DRAIN-049: no charge for zero liters or the spectator farm")
