-- Liquid Dumping: which fill types count as liquids, what they cost to dump, the "Hush money" expense and the F1
-- help line at the drain. The placeable itself is PlaceableLiquidDrain.lua.
-- Specs: docs/specs/drain.md (DRAIN-020..023, DRAIN-040..051), docs/specs/package.md (PKG-012).
-- Author: PropaineX

LiquidDumping = {}
LiquidDumping.MOD_NAME = g_currentModName
LiquidDumping.MOD_DIR = g_currentModDirectory

-- DRAIN-041..048: fixed fee in $ per 1,000 L, by how harsh the liquid is (never by its price, DRAIN-040)
LiquidDumping.FEES = {
    WATER = 10,
    LIQUIDMANURE = 20, DIGESTATE = 20,
    MILK = 30, GOATMILK = 30, BUFFALOMILK = 30, GRAPEJUICE = 30,
    SUNFLOWER_OIL = 50, CANOLA_OIL = 50, OLIVE_OIL = 50, RICE_OIL = 50,
    DEF = 80, SILAGE_ADDITIVE = 80, LIQUIDSEEDTREATMENT = 80,
    LIQUIDFERTILIZER = 100,
    HERBICIDE = 150, DIESEL = 150,
}
-- DRAIN-046: any other accepted liquid (other mods)
LiquidDumping.FEE_OTHER = 50

-- DRAIN-021: never liquids, whatever their heap says
LiquidDumping.EXCLUDED_NAMES = {UNKNOWN = true, AIR = true, METHANE = true, ELECTRICCHARGE = true,
    WOOD = true, TREE = true, TREESAPLINGS = true, RICESAPLINGS = true}
LiquidDumping.EXCLUDED_CATEGORIES = {"ANIMAL", "HORSE", "PIECE", "PRODUCT_BGA"}

-- fillTypeIndex -> true for every accepted liquid (filled by LiquidDumping.buildLiquidTable)
LiquidDumping.liquids = {}
-- drains standing on the map (PlaceableLiquidDrain adds and removes itself)
LiquidDumping.drains = {}
-- how close (m) the player's vehicle must be to a drain to see the fee in the F1 help
LiquidDumping.HELP_RANGE = 15

---DRAIN-020/021: does this fill type go down the drain?
-- fillTypeManager and heightManager are passed in so the rule can be tested outside the game.
function LiquidDumping.isLiquid(fillType, fillTypeManager, heightManager)
    if fillType == nil or fillType.name == nil then
        return false
    end
    local name = fillType.name
    if LiquidDumping.FEES[name] ~= nil then
        return true -- the 17 named base liquids (DRAIN-020)
    end
    if LiquidDumping.EXCLUDED_NAMES[name] or name:find("SAPLING", 1, true) ~= nil then
        return false
    end
    if fillTypeManager ~= nil and fillTypeManager.getIsFillTypeInCategory ~= nil then
        for _, category in ipairs(LiquidDumping.EXCLUDED_CATEGORIES) do
            if fillTypeManager:getIsFillTypeInCategory(fillType.index, category) then
                return false
            end
        end
    end
    if fillType.isBaleType and not fillType.isBulkType then
        return false
    end
    -- the heap: a liquid has none, or one the game won't let you tip (slurry, digestate)
    local heightType = nil
    if heightManager ~= nil and heightManager.getDensityMapHeightTypeByFillTypeIndex ~= nil then
        heightType = heightManager:getDensityMapHeightTypeByFillTypeIndex(fillType.index)
    end
    return heightType == nil or heightType.canBeTipped == false
end

---Builds LiquidDumping.liquids from every fill type the game knows (base, map and mods).
function LiquidDumping.buildLiquidTable(fillTypeManager, heightManager)
    local liquids = {}
    if fillTypeManager ~= nil then
        for _, fillType in ipairs(fillTypeManager:getFillTypes()) do
            if LiquidDumping.isLiquid(fillType, fillTypeManager, heightManager) then
                liquids[fillType.index] = true
            end
        end
    end
    LiquidDumping.liquids = liquids
    return liquids
end

function LiquidDumping.getIsLiquid(fillTypeIndex)
    if next(LiquidDumping.liquids) == nil and g_fillTypeManager ~= nil then
        -- asked before the mission started (a savegame's first unload frame): build it now
        LiquidDumping.buildLiquidTable(g_fillTypeManager, g_densityMapHeightManager)
    end
    return fillTypeIndex ~= nil and LiquidDumping.liquids[fillTypeIndex] == true
end

---Fee in $ per 1,000 L for a fill type name (DRAIN-041..046).
function LiquidDumping.getFeePer1000ByName(name)
    return LiquidDumping.FEES[name] or LiquidDumping.FEE_OTHER
end

function LiquidDumping.getFeePer1000(fillTypeIndex)
    local name = nil
    if g_fillTypeManager ~= nil then
        name = g_fillTypeManager:getFillTypeNameByIndex(fillTypeIndex)
    end
    return LiquidDumping.getFeePer1000ByName(name)
end

---DRAIN-049: the fee for `liters` of a liquid, in proportion to the liters.
function LiquidDumping.getFee(fillTypeIndex, liters)
    if liters == nil or liters <= 0 then
        return 0
    end
    return LiquidDumping.getFeePer1000(fillTypeIndex) * liters / 1000
end

---Server: charges the hush money to the unloading farm (DRAIN-049/050).
function LiquidDumping.chargeFee(farmId, fillTypeIndex, liters)
    local fee = LiquidDumping.getFee(fillTypeIndex, liters)
    if fee > 0 and farmId ~= nil and farmId ~= FarmManager.SPECTATOR_FARM_ID and g_currentMission ~= nil then
        g_currentMission:addMoney(-fee, farmId, LiquidDumping.moneyType or MoneyType.OTHER, true)
    end
    return fee
end

---The F1 line for one liquid (PKG-012).
function LiquidDumping.getHelpText(fillTypeIndex)
    local title = g_fillTypeManager:getFillTypeTitleByIndex(fillTypeIndex) or "?"
    local fee = g_i18n:formatMoney(LiquidDumping.getFeePer1000(fillTypeIndex), 0, true, true)
    return string.format(g_i18n:getText("ld_helpFee", LiquidDumping.MOD_NAME), title, fee)
end

---Liquids (fill type indices) carried by a vehicle and everything attached to it, each once.
function LiquidDumping.getVehicleLiquids(vehicle)
    local found, list = {}, {}
    local vehicles = {vehicle}
    if vehicle.getChildVehicles ~= nil then
        vehicles = vehicle:getChildVehicles()
    end
    for _, v in pairs(vehicles) do
        if v.getFillUnits ~= nil then
            for _, fillUnit in ipairs(v:getFillUnits()) do
                local fillTypeIndex = fillUnit.fillType
                if fillUnit.fillLevel ~= nil and fillUnit.fillLevel > 0 and LiquidDumping.getIsLiquid(fillTypeIndex)
                    and not found[fillTypeIndex] then
                    found[fillTypeIndex] = true
                    table.insert(list, fillTypeIndex)
                end
            end
        end
    end
    return list
end

function LiquidDumping.getIsNearDrain(x, z)
    local range2 = LiquidDumping.HELP_RANGE * LiquidDumping.HELP_RANGE
    for drain in pairs(LiquidDumping.drains) do
        local node = drain.rootNode
        if node ~= nil and node ~= 0 and entityExists(node) then
            local dx, _, dz = getWorldTranslation(node)
            if (dx - x) ^ 2 + (dz - z) ^ 2 < range2 then
                return true
            end
        end
    end
    return false
end

-- mod event listener -------------------------------------------------------------------------------------------

function LiquidDumping:loadMap(filename)
    LiquidDumping.moneyType = MoneyType.register("other", "ld_hushMoney", LiquidDumping.MOD_NAME)
end

function LiquidDumping:onStartMission()
    -- every fill type is loaded by now, the mods' too
    LiquidDumping.buildLiquidTable(g_fillTypeManager, g_densityMapHeightManager)
end

function LiquidDumping:deleteMap()
    LiquidDumping.drains = {}
    LiquidDumping.liquids = {}
end

-- DRAIN-051: the fee for each liquid on board, in the F1 help, while the player's vehicle is at a drain
function LiquidDumping:update(dt)
    if next(LiquidDumping.drains) == nil or g_localPlayer == nil or g_currentMission == nil then
        return
    end
    local vehicle = g_localPlayer:getCurrentVehicle()
    if vehicle == nil or vehicle.rootNode == nil then
        return
    end
    local x, _, z = getWorldTranslation(vehicle.rootNode)
    if not LiquidDumping.getIsNearDrain(x, z) then
        return
    end
    for _, fillTypeIndex in ipairs(LiquidDumping.getVehicleLiquids(vehicle)) do
        g_currentMission:addExtraPrintText(LiquidDumping.getHelpText(fillTypeIndex))
    end
end

if Mission00 ~= nil and Mission00.onStartMission ~= nil then
    Mission00.onStartMission = Utils.appendedFunction(Mission00.onStartMission, function()
        LiquidDumping:onStartMission()
    end)
end
addModEventListener(LiquidDumping)
