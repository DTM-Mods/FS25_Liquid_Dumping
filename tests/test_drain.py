"""The placeable: unloading (DRAIN-023, DRAIN-030, DRAIN-031), hum and needle (DRAIN-016, DRAIN-017),
multiplayer (DRAIN-018)."""
import math

from harness import check, near, new_game, test


def placed_drain(game, is_server=True, is_client=True, name="drain"):
    game.run(f"{name} = newDrain({str(is_server).lower()}, {str(is_client).lower()}, 1, 0, 0); "
             f"PlaceableLiquidDrain.onLoad({name}); PlaceableLiquidDrain.onFinalizePlacement({name})")
    return game.ev(name)


def trigger(game, name="drain"):
    return game.ev(f"PlaceableLiquidDrain.getSpec({name}).unloadTriggers[1]")


@test
def unloads_any_amount_and_charges_for_it():
    game = new_game()
    placed_drain(game)
    t = trigger(game)
    check(t is not None and t.registered, "DRAIN-030: the drain has a registered unload trigger")
    water, wheat = game.index("WATER"), game.index("WHEAT")
    check(game.ev(f"PlaceableLiquidDrain.getSpec(drain).unloadTriggers[1]:getFillUnitFreeCapacity(1, {water}, 1)")
          > 1e12, "DRAIN-023: no limit")
    check(game.ev(f"PlaceableLiquidDrain.getSpec(drain).unloadTriggers[1]:getFillUnitFreeCapacity(1, {wheat}, 1)")
          == 0, "DRAIN-022: no room for solids")
    added = game.ev(f"PlaceableLiquidDrain.getSpec(drain).unloadTriggers[1]:addFillUnitFillLevel(2, 1, 5000, {water})")
    check(added == 5000, "DRAIN-031: everything unloaded goes in")
    check(near(game.ev("MONEY[1].amount"), -50) and game.ev("MONEY[1].farmId") == 2,
          "DRAIN-049: 5,000 L of water costs the unloading farm $50")
    refused = game.ev(f"PlaceableLiquidDrain.getSpec(drain).unloadTriggers[1]:addFillUnitFillLevel(2, 1, 500, {wheat})")
    check(refused == 0 and game.ev("#MONEY") == 1, "DRAIN-022: solids are refused and cost nothing")


@test
def farms_without_access_cannot_unload():
    game = new_game()
    placed_drain(game)
    game.run("ACCESS[5] = false")
    t = trigger(game)
    check(t.getIsFillAllowedFromFarm(t, 1) and not t.getIsFillAllowedFromFarm(t, 5),
          "DRAIN-049: the game's access rules decide which farms may unload")


@test
def pump_hums_while_liquid_goes_in_and_stops_after():
    game = new_game()
    placed_drain(game)
    sample = game.ev("SAMPLES[1]")
    check(sample is not None and sample.file.endswith("jungheinrich/efgS50S/sounds/efgS50S_loop.gls")
          and sample.baseDir == "GAME/", "DRAIN-017: the hum is the game's own EFG S50S loop, nothing copied")
    game.run(f"g_time = 1000; PlaceableLiquidDrain.getSpec(drain).unloadTriggers[1]:addFillUnitFillLevel(1, 1, 100, "
             f"{game.index('MILK')}); PlaceableLiquidDrain.onUpdate(drain, 16)")
    check(sample.playing, "DRAIN-016: the pump hums while liquid goes in")
    check(sample.rpm == 1800 and sample.rpmNormalized is False, "DRAIN-017: played at a fixed real motor speed")
    game.run("g_time = 1400; PlaceableLiquidDrain.onUpdate(drain, 16)")
    check(sample.playing, "DRAIN-016: no stutter between frames of unloading")
    game.run("g_time = 1600; PlaceableLiquidDrain.onUpdate(drain, 16)")
    check(not sample.playing and sample.fadeOut > 0, "DRAIN-016: the hum fades out when unloading stops")


@test
def needle_rises_trembles_and_falls():
    game = new_game()
    placed_drain(game)
    rest = 0.1
    game.run(f"g_time = 0; PlaceableLiquidDrain.onLiquidReceived(drain)")
    for i in range(1, 100):  # 1.6 s of pumping
        game.run(f"g_time = {i * 16}; PlaceableLiquidDrain.onLiquidReceived(drain); PlaceableLiquidDrain.onUpdate(drain, 16)")
    rz = game.ev("NODES[drain.needle].rz")
    check(abs(rz - rest - math.radians(160)) < math.radians(4), f"DRAIN-016: needle at working pressure, got {rz}")
    for i in range(100, 200):  # stop, 1.6 s later
        game.run(f"g_time = {i * 16}; PlaceableLiquidDrain.onUpdate(drain, 16)")
    check(near(game.ev("NODES[drain.needle].rz"), rest), "DRAIN-016: needle back at zero about a second after")


@test
def clients_follow_the_server():
    game = new_game()
    placed_drain(game, True, False, "server")
    placed_drain(game, False, True, "client")
    game.run(f"g_time = 0; PlaceableLiquidDrain.onLiquidReceived(server)")
    check(game.ev("server.dirty") == 1, "DRAIN-018: the server sends the pump state")
    game.run("STREAM = {}; local c = {getIsServer = function() return false end}; "
             "PlaceableLiquidDrain.onWriteUpdateStream(server, 1, c, 4)")
    game.run("local c = {getIsServer = function() return true end}; "
             "PlaceableLiquidDrain.onReadUpdateStream(client, 1, 0, c); PlaceableLiquidDrain.onUpdate(client, 16)")
    check(game.ev("SAMPLES[1].playing"), "DRAIN-018: other players hear the pump")
    # a player joining mid-unload
    game.run("STREAM = {}; PlaceableLiquidDrain.onWriteStream(server, 1, {}); "
             "joined = newDrain(false, true, 1); PlaceableLiquidDrain.onLoad(joined); "
             "PlaceableLiquidDrain.onReadStream(joined, 1, {})")
    check(game.ev("PlaceableLiquidDrain.getSpec(joined).isPumping"), "DRAIN-018: a joining player gets the state")


@test
def deleting_cleans_up():
    game = new_game()
    placed_drain(game)
    game.run("PlaceableLiquidDrain.onDelete(drain)")
    check(game.ev("next(LiquidDumping.drains) == nil"), "the drain leaves the list when sold")
    check(game.ev("SAMPLES[1].deleted and UNLOAD_TRIGGERS[1].deleted"), "the sound and trigger are deleted")
