-- A small stand-in for Farming Simulator 25, enough to load and run the mod's real scripts offline (tests/harness.py
-- loads this first, then the mod's scripts). What the scripts do to the game is recorded in the tables below so the
-- Python tests can check it. MOD_DIR and L10N (English texts) come from Python.

g_currentModName = "FS25_Liquid_Dumping"
g_currentModDirectory = MOD_DIR
g_time = 0

LOG = {}
Logging = {
    info = function(fmt, ...) table.insert(LOG, string.format(fmt, ...)) end,
    xmlError = function(xml, fmt, ...) table.insert(LOG, "ERROR " .. string.format(fmt, ...)) end,
    xmlWarning = function(xml, fmt, ...) table.insert(LOG, "WARNING " .. string.format(fmt, ...)) end,
}

Utils = {
    appendedFunction = function(oldFunc, newFunc)
        return function(...) oldFunc(...); newFunc(...) end
    end,
}

function bitAND(a, b)
    local result, bitValue = 0, 1
    while a > 0 and b > 0 do
        if a % 2 == 1 and b % 2 == 1 then result = result + bitValue end
        a, b, bitValue = math.floor(a / 2), math.floor(b / 2), bitValue * 2
    end
    return result
end

MISSING_TEXTS = {}
g_i18n = {
    getText = function(self, key, modName)
        local text = L10N[key]
        if text == nil then
            MISSING_TEXTS[#MISSING_TEXTS + 1] = key
            return "Missing '" .. key .. "' in l10n"
        end
        return text
    end,
    -- formatMoney(value, decimals, withCurrency, prefixCurrency): "$1,500"
    formatMoney = function(self, value, decimals, withCurrency, prefix)
        local s = tostring(math.floor(value + 0.5))
        local out = s:reverse():gsub("(%d%d%d)", "%1,"):reverse()
        if out:sub(1, 1) == "," then out = out:sub(2) end
        return "$" .. out
    end,
}

-- money ---------------------------------------------------------------------------------------------------------
MONEY_TYPES = {}
MoneyType = {
    OTHER = {statistic = "other", title = "finance_other"},
    register = function(statistic, title, modName)
        local t = {statistic = statistic, title = title, modName = modName}
        table.insert(MONEY_TYPES, t)
        return t
    end,
}
FarmManager = {SPECTATOR_FARM_ID = 0}

MONEY = {}
PRINT_TEXTS = {}
ACCESS = {}     -- ACCESS[farmId] = false blocks a farm
g_currentMission = {
    addMoney = function(self, amount, farmId, moneyType, addChange)
        table.insert(MONEY, {amount = amount, farmId = farmId, moneyType = moneyType, addChange = addChange})
    end,
    addExtraPrintText = function(self, text) table.insert(PRINT_TEXTS, text) end,
    accessHandler = {
        canFarmAccess = function(self, farmId, object) return ACCESS[farmId] ~= false end,
    },
    addNodeObject = function() end,
    removeNodeObject = function() end,
}

-- fill types ----------------------------------------------------------------------------------------------------
-- FILL_TYPES: list of {name, heap = nil | "tip" | "notip", categories = {...}, isBaleType, isBulkType}
g_fillTypeManager = {fillTypes = {}, byName = {}, categories = {}}
function g_fillTypeManager:getFillTypes() return self.fillTypes end
function g_fillTypeManager:getFillTypeNameByIndex(i) local f = self.fillTypes[i]; return f and f.name end
function g_fillTypeManager:getFillTypeTitleByIndex(i) local f = self.fillTypes[i]; return f and f.title end
function g_fillTypeManager:getFillTypeIndexByName(n) local f = self.byName[n]; return f and f.index end
function g_fillTypeManager:getIsFillTypeInCategory(i, category)
    local f = self.fillTypes[i]
    return f ~= nil and f.categories[category] == true
end

g_densityMapHeightManager = {byIndex = {}}
function g_densityMapHeightManager:getDensityMapHeightTypeByFillTypeIndex(i) return self.byIndex[i] end

function addFillType(name, heap, categories, title, isBaleType, isBulkType)
    local index = #g_fillTypeManager.fillTypes + 1
    local cats = {}
    for _, c in ipairs(categories or {}) do cats[c] = true end
    local f = {index = index, name = name, title = title or name:lower(), categories = cats,
        isBaleType = isBaleType or false, isBulkType = isBulkType ~= false}
    g_fillTypeManager.fillTypes[index] = f
    g_fillTypeManager.byName[name] = f
    if heap ~= nil then
        g_densityMapHeightManager.byIndex[index] = {canBeTipped = heap == "tip"}
    end
    return index
end

-- mod event listeners, mission ---------------------------------------------------------------------------------
MOD_EVENT_LISTENERS = {}
function addModEventListener(listener) table.insert(MOD_EVENT_LISTENERS, listener) end
Mission00 = {onStartMission = function() end}

-- scene graph ---------------------------------------------------------------------------------------------------
NODES = {}   -- NODES[id] = {x=, y=, z=, rx=, ry=, rz=}
function entityExists(node) return NODES[node] ~= nil end
function getWorldTranslation(node) local n = NODES[node]; return n.x, n.y, n.z end
function getRotation(node) local n = NODES[node]; return n.rx, n.ry, n.rz end
function setRotation(node, rx, ry, rz) local n = NODES[node]; n.rx, n.ry, n.rz = rx, ry, rz end

-- placeable framework -------------------------------------------------------------------------------------------
SPEC_CALLS = {}
SpecializationUtil = {
    registerOverwrittenFunction = function(t, name, fn) table.insert(SPEC_CALLS, "overwrite:" .. name) end,
    registerEventListener = function(t, name, spec) table.insert(SPEC_CALLS, "event:" .. name) end,
    registerFunction = function(t, name, fn) table.insert(SPEC_CALLS, "function:" .. name) end,
}
XMLValueType = {NODE_INDEX = "node", ANGLE = "angle", FLOAT = "float", STRING = "string", BOOL = "bool"}
AudioGroup = {ENVIRONMENT = 2, VEHICLE = 1}

UNLOAD_TRIGGERS = {}
UnloadTrigger = {}
UnloadTrigger.__index = UnloadTrigger
UnloadTrigger.registerXMLPaths = function(schema, basePath) end
function UnloadTrigger.new(isServer, isClient)
    local t = setmetatable({isServer = isServer, isClient = isClient, registered = false}, UnloadTrigger)
    table.insert(UNLOAD_TRIGGERS, t)
    return t
end
function UnloadTrigger:load(components, xmlFile, key, target, extra, i3dMappings)
    self.exactFillRootNode = xmlFile:getValue(key .. "#exactFillRootNode")
    if self.exactFillRootNode == nil then return false end
    self.target = target
    return true
end
function UnloadTrigger:register(alreadySent) self.registered = true end
function UnloadTrigger:delete() self.deleted = true end
function UnloadTrigger:readStream() end
function UnloadTrigger:writeStream() end
-- what Dischargeable does on the hit object, through the real UnloadTrigger code paths
function UnloadTrigger:getIsFillTypeAllowed(fillType) return self.target:getIsFillTypeAllowed(fillType) end
function UnloadTrigger:getFillUnitFreeCapacity(i, fillType, farmId) return self.target:getFreeCapacity(fillType, farmId) end
function UnloadTrigger:addFillUnitFillLevel(farmId, i, delta, fillType, toolType, pos, extra)
    return self.target:addFillLevelFromTool(farmId, delta, fillType, pos, toolType, extra)
end

SAMPLES = {}
SoundManager = {registerSampleXMLPaths = function() end}
g_soundManager = {
    loadSampleFromXML = function(self, xmlFile, key, name, baseDir, components, loops, group, i3d, target)
        local file = xmlFile:getValue(key .. "." .. name .. "#file")
        if file == nil then return nil end
        local s = {file = file, baseDir = baseDir, loops = loops, playing = false, soundSample = 1, rpm = nil}
        table.insert(SAMPLES, s)
        return s
    end,
    playSample = function(self, s) s.playing = true end,
    stopSample = function(self, s, delay, fade) s.playing = false; s.fadeOut = fade end,
    deleteSample = function(self, s) s.deleted = true end,
}
function getAppBasePath() return "GAME/" end
function setSampleLoopSynthesisRPM(sample, rpm, normalized) for _, s in ipairs(SAMPLES) do s.rpm = rpm; s.rpmNormalized = normalized end end
function setSampleLoopSynthesisLoadFactor(sample, f) for _, s in ipairs(SAMPLES) do s.load = f end end

-- XML stand-in: a flat table of "key" -> value, with key(?) lists given as KEY_LIST[key] = {keys}
function newXml(values, lists)
    local x = {values = values, lists = lists or {}}
    function x:getValue(key, default) local v = self.values[key]; if v == nil then return default end; return v end
    function x:iterator(key)
        local list, i = self.lists[key] or {}, 0
        return function() i = i + 1; if list[i] then return i, list[i] end end
    end
    return x
end

-- network streams: one shared queue
STREAM = {}
function streamWriteBool(id, v) table.insert(STREAM, v); return v end
function streamReadBool(id) return table.remove(STREAM, 1) end
NetworkUtil = {
    getObjectId = function(o) return o end,
    writeNodeObjectId = function(id, o) table.insert(STREAM, o) end,
    readNodeObjectId = function(id) return table.remove(STREAM, 1) end,
}
g_server = {registerObjectInStream = function() end}
g_client = {finishRegisterObject = function(self, o, id) o.clientId = id end}

-- a placeable with the liquidDrain spec
function newDrain(isServer, isClient, ownerFarmId, x, z)
    local rootNode = #NODES + 1
    NODES[rootNode] = {x = x or 0, y = 0, z = z or 0, rx = 0, ry = 0, rz = 0}
    local needle = #NODES + 1
    NODES[needle] = {x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0.1}
    local p = {isServer = isServer, isClient = isClient, rootNode = rootNode, components = {}, i3dMappings = {},
        dirty = 0, active = 0, needle = needle}
    p["spec_FS25_Liquid_Dumping.liquidDrain"] = {}
    p.xmlFile = newXml({
        ["placeable.liquidDrain.unloadTrigger(0)#exactFillRootNode"] = 77,
        ["placeable.liquidDrain.gauge#needleNode"] = needle,
        ["placeable.liquidDrain.gauge#workingAngle"] = math.rad(160),
        ["placeable.liquidDrain.sounds.pump#file"] = "$data/vehicles/jungheinrich/efgS50S/sounds/efgS50S_loop.gls",
    }, {["placeable.liquidDrain.unloadTrigger"] = {"placeable.liquidDrain.unloadTrigger(0)"}})
    function p:getOwnerFarmId() return ownerFarmId or 1 end
    function p:getNextDirtyFlag() return 4 end
    function p:raiseDirtyFlags(f) self.dirty = self.dirty + 1 end
    function p:raiseActive() self.active = self.active + 1 end
    return p
end
