-- Liquid Dumping: the drain placeable (specialization "liquidDrain").
-- The tip point is a game UnloadTrigger (exact fill node over the lane beside the manholes). Its target is a small
-- LiquidDrainTarget that takes any liquid without limit, charges the hush money and makes the pump run.
-- While liquid goes in the pump hums (base-game Jungheinrich EFG S50S motor loop, no audio shipped) and the gauge
-- needle swings up; both stop about half a second after the last liter.
-- Specs: docs/specs/drain.md (DRAIN-014, 016..018, 020..023, 030..031, 049). Author: PropaineX

PlaceableLiquidDrain = {}
PlaceableLiquidDrain.MOD_NAME = g_currentModName
PlaceableLiquidDrain.SPEC = "spec_" .. tostring(g_currentModName) .. ".liquidDrain"
PlaceableLiquidDrain.KEY = "placeable.liquidDrain"

-- the pump keeps running this long after the last liter went in (ms)
PlaceableLiquidDrain.PUMP_TIMEOUT = 500

local function getSpec(placeable)
    local spec = placeable[PlaceableLiquidDrain.SPEC]
    if spec == nil then
        for key, value in pairs(placeable) do
            if type(key) == "string" and key:sub(1, 5) == "spec_" and key:sub(-12) == ".liquidDrain" then
                PlaceableLiquidDrain.SPEC = key
                return value
            end
        end
    end
    return spec
end
PlaceableLiquidDrain.getSpec = getSpec

-- The unload trigger's target ----------------------------------------------------------------------------------

LiquidDrainTarget = {}
local LiquidDrainTarget_mt = {__index = LiquidDrainTarget}

function LiquidDrainTarget.new(placeable)
    return setmetatable({placeable = placeable}, LiquidDrainTarget_mt)
end

-- DRAIN-020..022: liquids only
function LiquidDrainTarget:getIsFillTypeAllowed(fillTypeIndex, extraAttributes)
    return LiquidDumping.getIsLiquid(fillTypeIndex)
end

function LiquidDrainTarget:getIsToolTypeAllowed(toolType)
    return true
end

-- DRAIN-023: it never fills up
function LiquidDrainTarget:getFreeCapacity(fillTypeIndex, farmId, extraAttributes)
    if not LiquidDumping.getIsLiquid(fillTypeIndex) then
        return 0
    end
    return math.huge
end

-- DRAIN-031/049: the liquid is gone, the unloading farm pays for what went in (server)
function LiquidDrainTarget:addFillLevelFromTool(farmId, deltaFillLevel, fillTypeIndex, fillPositionData, toolType, extraAttributes)
    if deltaFillLevel == nil or deltaFillLevel <= 0 or not LiquidDumping.getIsLiquid(fillTypeIndex) then
        return 0
    end
    LiquidDumping.chargeFee(farmId, fillTypeIndex, deltaFillLevel)
    PlaceableLiquidDrain.onLiquidReceived(self.placeable)
    return deltaFillLevel
end

function LiquidDrainTarget:getOwnerFarmId()
    return self.placeable:getOwnerFarmId()
end

-- Specialization -------------------------------------------------------------------------------------------------

function PlaceableLiquidDrain.prerequisitesPresent(specializations)
    return true
end

function PlaceableLiquidDrain.registerOverwrittenFunctions(placeableType)
    SpecializationUtil.registerOverwrittenFunction(placeableType, "collectPickObjects", PlaceableLiquidDrain.collectPickObjects)
end

function PlaceableLiquidDrain.registerEventListeners(placeableType)
    SpecializationUtil.registerEventListener(placeableType, "onLoad", PlaceableLiquidDrain)
    SpecializationUtil.registerEventListener(placeableType, "onDelete", PlaceableLiquidDrain)
    SpecializationUtil.registerEventListener(placeableType, "onFinalizePlacement", PlaceableLiquidDrain)
    SpecializationUtil.registerEventListener(placeableType, "onReadStream", PlaceableLiquidDrain)
    SpecializationUtil.registerEventListener(placeableType, "onWriteStream", PlaceableLiquidDrain)
    SpecializationUtil.registerEventListener(placeableType, "onReadUpdateStream", PlaceableLiquidDrain)
    SpecializationUtil.registerEventListener(placeableType, "onWriteUpdateStream", PlaceableLiquidDrain)
    SpecializationUtil.registerEventListener(placeableType, "onUpdate", PlaceableLiquidDrain)
end

function PlaceableLiquidDrain.registerXMLPaths(schema, basePath)
    schema:setXMLSpecializationType("LiquidDrain")
    local key = basePath .. ".liquidDrain"
    UnloadTrigger.registerXMLPaths(schema, key .. ".unloadTrigger(?)")
    schema:register(XMLValueType.NODE_INDEX, key .. ".gauge#needleNode", "Pressure gauge needle (turns about its local Z)")
    schema:register(XMLValueType.ANGLE, key .. ".gauge#workingAngle", "Needle angle at working pressure", 160)
    schema:register(XMLValueType.ANGLE, key .. ".gauge#trembleAngle", "How far the needle trembles at pressure", 3)
    schema:register(XMLValueType.FLOAT, key .. ".gauge#riseTime", "Seconds for the needle to reach working pressure", 1.2)
    schema:register(XMLValueType.FLOAT, key .. ".gauge#fallTime", "Seconds for the needle to sink back to zero", 1.0)
    schema:register(XMLValueType.FLOAT, key .. ".sounds#rpm", "Motor speed the hum is played at", 1800)
    schema:register(XMLValueType.FLOAT, key .. ".sounds#loadFactor", "Motor load the hum is played at", 0.5)
    SoundManager.registerSampleXMLPaths(schema, key .. ".sounds", "pump")
    schema:setXMLSpecializationType()
end

function PlaceableLiquidDrain:onLoad(savegame)
    local spec = getSpec(self)
    local xmlFile = self.xmlFile
    local key = PlaceableLiquidDrain.KEY

    spec.target = LiquidDrainTarget.new(self)
    spec.unloadTriggers = {}
    for _, triggerKey in xmlFile:iterator(key .. ".unloadTrigger") do
        local trigger = UnloadTrigger.new(self.isServer, self.isClient)
        if trigger:load(self.components, xmlFile, triggerKey, spec.target, nil, self.i3dMappings) then
            -- any farm that may use this farm's buildings may dump here, and pays its own fee
            trigger.getIsFillAllowedFromFarm = function(_, farmId)
                return g_currentMission.accessHandler:canFarmAccess(farmId, self)
            end
            table.insert(spec.unloadTriggers, trigger)
        else
            trigger:delete()
        end
    end
    if #spec.unloadTriggers == 0 then
        Logging.xmlError(xmlFile, "Liquid Dumping: the drain has no working unload trigger")
    end

    spec.needleNode = xmlFile:getValue(key .. ".gauge#needleNode", nil, self.components, self.i3dMappings)
    spec.workingAngle = xmlFile:getValue(key .. ".gauge#workingAngle", math.rad(160))
    spec.trembleAngle = xmlFile:getValue(key .. ".gauge#trembleAngle", math.rad(3))
    spec.riseTime = math.max(xmlFile:getValue(key .. ".gauge#riseTime", 1.2), 0.05)
    spec.fallTime = math.max(xmlFile:getValue(key .. ".gauge#fallTime", 1.0), 0.05)
    spec.needlePressure = 0 -- 0 = rest, 1 = working pressure
    spec.trembleTime = 0
    if spec.needleNode ~= nil then
        spec.needleRestRot = {getRotation(spec.needleNode)}
    end

    spec.rpm = xmlFile:getValue(key .. ".sounds#rpm", 1800)
    spec.loadFactor = xmlFile:getValue(key .. ".sounds#loadFactor", 0.5)
    if self.isClient then
        -- the hum is the game's own file: loaded relative to the game folder, nothing copied (DRAIN-017)
        spec.sample = g_soundManager:loadSampleFromXML(xmlFile, key .. ".sounds", "pump", getAppBasePath(),
            self.components, 0, AudioGroup.ENVIRONMENT, self.i3dMappings, self)
    end

    spec.isPumping = false
    spec.lastLiquidTime = -math.huge
    spec.soundPlaying = false
    spec.dirtyFlag = self:getNextDirtyFlag()
end

function PlaceableLiquidDrain:onFinalizePlacement()
    local spec = getSpec(self)
    for _, trigger in ipairs(spec.unloadTriggers) do
        trigger:register(true)
    end
    LiquidDumping.drains[self] = true
end

function PlaceableLiquidDrain:onDelete()
    LiquidDumping.drains[self] = nil
    local spec = getSpec(self)
    if spec == nil then
        return
    end
    if spec.unloadTriggers ~= nil then
        for _, trigger in ipairs(spec.unloadTriggers) do
            trigger:delete()
        end
        spec.unloadTriggers = {}
    end
    if spec.sample ~= nil then
        g_soundManager:stopSample(spec.sample, 0, 0)
        g_soundManager:deleteSample(spec.sample)
        spec.sample = nil
    end
end

function PlaceableLiquidDrain:onReadStream(streamId, connection)
    local spec = getSpec(self)
    for _, trigger in ipairs(spec.unloadTriggers) do
        local triggerId = NetworkUtil.readNodeObjectId(streamId)
        trigger:readStream(streamId, connection)
        g_client:finishRegisterObject(trigger, triggerId)
    end
    spec.isPumping = streamReadBool(streamId)
    self:raiseActive()
end

function PlaceableLiquidDrain:onWriteStream(streamId, connection)
    local spec = getSpec(self)
    for _, trigger in ipairs(spec.unloadTriggers) do
        NetworkUtil.writeNodeObjectId(streamId, NetworkUtil.getObjectId(trigger))
        trigger:writeStream(streamId, connection)
        g_server:registerObjectInStream(connection, trigger)
    end
    streamWriteBool(streamId, spec.isPumping)
end

-- DRAIN-018: every player sees and hears the pump
function PlaceableLiquidDrain:onReadUpdateStream(streamId, timestamp, connection)
    if connection:getIsServer() then
        local spec = getSpec(self)
        if streamReadBool(streamId) then
            spec.isPumping = streamReadBool(streamId)
            self:raiseActive()
        end
    end
end

function PlaceableLiquidDrain:onWriteUpdateStream(streamId, connection, dirtyMask)
    if not connection:getIsServer() then
        local spec = getSpec(self)
        if streamWriteBool(streamId, bitAND(dirtyMask, spec.dirtyFlag) ~= 0) then
            streamWriteBool(streamId, spec.isPumping)
        end
    end
end

---Server: liquid went in this frame, so the pump runs.
function PlaceableLiquidDrain.onLiquidReceived(placeable)
    local spec = getSpec(placeable)
    if spec == nil then
        return
    end
    spec.lastLiquidTime = g_time
    if not spec.isPumping then
        PlaceableLiquidDrain.setPumping(placeable, true)
    end
    placeable:raiseActive()
end

function PlaceableLiquidDrain.setPumping(placeable, isPumping)
    local spec = getSpec(placeable)
    if spec.isPumping ~= isPumping then
        spec.isPumping = isPumping
        if placeable.isServer then
            placeable:raiseDirtyFlags(spec.dirtyFlag)
        end
    end
end

---Needle angle factor: rises to 1 while pumping, falls to 0 after; dt in ms. Pure, for the tests.
function PlaceableLiquidDrain.stepPressure(pressure, isPumping, dt, riseTime, fallTime)
    if isPumping then
        return math.min(1, pressure + dt / (riseTime * 1000))
    end
    return math.max(0, pressure - dt / (fallTime * 1000))
end

function PlaceableLiquidDrain:onUpdate(dt)
    local spec = getSpec(self)

    if self.isServer and spec.isPumping and g_time - spec.lastLiquidTime > PlaceableLiquidDrain.PUMP_TIMEOUT then
        PlaceableLiquidDrain.setPumping(self, false)
    end

    if self.isClient then
        -- DRAIN-016: the hum
        if spec.sample ~= nil then
            if spec.isPumping and not spec.soundPlaying then
                g_soundManager:playSample(spec.sample)
                spec.soundPlaying = true
            elseif not spec.isPumping and spec.soundPlaying then
                g_soundManager:stopSample(spec.sample, 0, 300)
                spec.soundPlaying = false
            end
            if spec.soundPlaying and spec.sample.soundSample ~= nil then
                -- false = real rpm, not the normalized Motorized value (as PowerPackSound in the SLT16S)
                setSampleLoopSynthesisRPM(spec.sample.soundSample, spec.rpm, false)
                setSampleLoopSynthesisLoadFactor(spec.sample.soundSample, spec.loadFactor)
            end
        end

        -- DRAIN-016: the needle swings up, trembles, sinks back
        if spec.needleNode ~= nil then
            spec.needlePressure = PlaceableLiquidDrain.stepPressure(spec.needlePressure, spec.isPumping, dt,
                spec.riseTime, spec.fallTime)
            spec.trembleTime = spec.trembleTime + dt
            local tremble = 0
            if spec.needlePressure > 0.95 then
                tremble = spec.trembleAngle * (0.6 * math.sin(spec.trembleTime * 0.023) + 0.4 * math.sin(spec.trembleTime * 0.061))
            end
            local eased = spec.needlePressure * spec.needlePressure * (3 - 2 * spec.needlePressure)
            local rx, ry, rz = unpack(spec.needleRestRot)
            setRotation(spec.needleNode, rx, ry, rz + eased * spec.workingAngle + tremble)
        end
    end

    if spec.isPumping or spec.needlePressure > 0 then
        self:raiseActive()
    end
end

-- the exact fill nodes belong to the triggers, not to the placeable's pick objects (as PlaceableSilo does)
function PlaceableLiquidDrain:collectPickObjects(superFunc, node)
    local spec = getSpec(self)
    if spec ~= nil and spec.unloadTriggers ~= nil then
        for _, trigger in ipairs(spec.unloadTriggers) do
            if node == trigger.exactFillRootNode then
                return
            end
        end
    end
    superFunc(self, node)
end
