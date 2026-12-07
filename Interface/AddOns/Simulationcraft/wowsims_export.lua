-- WoWSims / WoWLegacySims JSON exporter for WoW 3.3.5a
-- Produces the standard WoWSimsExporter JSON format for Import -> Addon and Bulk Sim.
local _, Simulationcraft = ...

-- Minimal JSON encoder (Lua 5.1, UTF-8 safe)
local function escapeJSONString(s)
  return '"' .. tostring(s)
    :gsub('\\', '\\\\')
    :gsub('"', '\\"')
    :gsub('\b', '\\b')
    :gsub('\f', '\\f')
    :gsub('\n', '\\n')
    :gsub('\r', '\\r')
    :gsub('\t', '\\t') .. '"'
end

local function isArray(t)
  local maxIdx = 0
  local count = 0
  for k, _ in pairs(t) do
    if type(k) ~= 'number' or k < 1 or math.floor(k) ~= k then
      return false
    end
    if k > maxIdx then maxIdx = k end
    count = count + 1
  end
  return maxIdx == count
end

function Simulationcraft:ToJSON(val)
  local tv = type(val)
  if val == nil then
    return 'null'
  elseif tv == 'boolean' then
    return val and 'true' or 'false'
  elseif tv == 'number' then
    if val ~= val or val == math.huge or val == -math.huge then
      return 'null'
    end
    return tostring(val)
  elseif tv == 'string' then
    return escapeJSONString(val)
  elseif tv == 'table' then
    if val.__json_null then
      return 'null'
    end
    if isArray(val) then
      local parts = {}
      for i = 1, #val do
        parts[i] = self:ToJSON(val[i])
      end
      return '[' .. table.concat(parts, ',') .. ']'
    else
      local keys = {}
      for k in pairs(val) do
        keys[#keys + 1] = k
      end
      table.sort(keys, function(a, b) return tostring(a) < tostring(b) end)
      local parts = {}
      for _, k in ipairs(keys) do
        parts[#parts + 1] = escapeJSONString(tostring(k)) .. ':' .. self:ToJSON(val[k])
      end
      return '{' .. table.concat(parts, ',') .. '}'
    end
  end
  return 'null'
end

local JSON_NULL = { __json_null = true }

-- Exact 17-slot order expected by WoWSims WotLK proto.EquipmentSpec
local WOWSIMS_SLOTS = {
  'HeadSlot',
  'NeckSlot',
  'ShoulderSlot',
  'BackSlot',
  'ChestSlot',
  'WristSlot',
  'HandsSlot',
  'WaistSlot',
  'LegsSlot',
  'FeetSlot',
  'Finger0Slot',
  'Finger1Slot',
  'Trinket0Slot',
  'Trinket1Slot',
  'MainHandSlot',
  'SecondaryHandSlot',
  'RangedSlot',
}

local function getItemSpec(itemLink)
  if not itemLink then return JSON_NULL end
  local itemString = string.match(itemLink, 'item:([%-?%d:]+)')
  if not itemString then return JSON_NULL end
  local parts = { strsplit(':', itemString) }
  local id = tonumber(parts[1]) or 0
  if id <= 0 then return JSON_NULL end
  local enchant = tonumber(parts[2]) or 0

  local gems = {}
  if GetItemGem then
    for i = 1, 4 do
      local _, gemLink = GetItemGem(itemLink, i)
      local gemId = gemLink and tonumber(string.match(gemLink, 'item:(%d+)')) or 0
      gems[i] = gemId
    end
    while #gems > 0 and gems[#gems] == 0 do
      table.remove(gems, #gems)
    end
  end

  local spec = { id = id }
  if enchant > 0 then
    spec.enchant = enchant
  end
  if #gems > 0 then
    spec.gems = gems
  end
  return spec
end

local function getTalentsAndSpec(playerClass)
  local activeGroup = GetActiveTalentGroup and GetActiveTalentGroup() or 1
  local trees = {}
  local bestTab, bestPoints = 1, -1
  for tab = 1, (GetNumTalentTabs and GetNumTalentTabs() or 3) do
    local _, _, pointsSpent = GetTalentTabInfo(tab, false, false, activeGroup)
    if pointsSpent and pointsSpent > bestPoints then
      bestPoints = pointsSpent
      bestTab = tab
    end
    local talents = {}
    for i = 1, GetNumTalents(tab, false, false) do
      local _, _, tier, column, rank = GetTalentInfo(tab, i, false, false, activeGroup)
      if tier and column then
        talents[#talents + 1] = { tier = tier, column = column, rank = rank or 0 }
      end
    end
    table.sort(talents, function(a, b)
      if a.tier ~= b.tier then return a.tier < b.tier end
      return a.column < b.column
    end)
    local buf = {}
    for _, t in ipairs(talents) do
      buf[#buf + 1] = tostring(t.rank)
    end
    trees[#trees + 1] = table.concat(buf):gsub('0+$', '')
  end

  local specName = 'unknown'
  if bestPoints > 0 and Simulationcraft.WotlkSpecTable and Simulationcraft.WotlkSpecTable[playerClass] then
    local info = Simulationcraft.WotlkSpecTable[playerClass][bestTab]
    if info then specName = info.spec end
  end
  return table.concat(trees, '-'), specName
end

local function getGlyphs()
  local major, minor = {}, {}
  if not (GetNumGlyphSockets and GetGlyphSocketInfo) then
    return { major = major, minor = minor }
  end
  local activeGroup = GetActiveTalentGroup and GetActiveTalentGroup() or 1
  for i = 1, GetNumGlyphSockets() do
    local enabled, glyphType, glyphSpellID = GetGlyphSocketInfo(i, activeGroup)
    if enabled and glyphSpellID and glyphSpellID > 0 then
      local entry = { spellID = glyphSpellID }
      if glyphType == 1 then
        major[#major + 1] = entry
      else
        minor[#minor + 1] = entry
      end
    end
  end
  return { major = major, minor = minor }
end

local function getProfessions()
  local result = {}
  if not (GetNumSkillLines and GetSkillLineInfo) then return result end
  local localizedToEnglish = {}
  for spellId, engName in pairs(Simulationcraft.WotlkProfessionSpells or {}) do
    local locName = GetSpellInfo(spellId)
    if locName then
      localizedToEnglish[locName] = engName
    end
  end
  for i = 1, GetNumSkillLines() do
    local skillName, isHeader, _, skillRank, _, _, _, isAbandonable = GetSkillLineInfo(i)
    if skillName and not isHeader and isAbandonable then
      local eng = localizedToEnglish[skillName]
      if eng then
        -- Capitalize first letter to match WoWSims profession enum names
        local cap = eng:sub(1, 1):upper() .. eng:sub(2)
        result[#result + 1] = { name = cap, level = skillRank or 0 }
      end
    end
  end
  return result
end

function Simulationcraft:BuildWoWSimsCharacter()
  local playerName = UnitName('player') or 'Player'
  local _, playerClass = UnitClass('player')
  local _, playerRace = UnitRace('player')
  if playerRace == 'Scourge' then
    playerRace = 'Undead'
  end
  local talentsStr, specName = getTalentsAndSpec(playerClass)

  local items = {}
  for i, slotName in ipairs(WOWSIMS_SLOTS) do
    local slotId = GetInventorySlotInfo(slotName)
    local itemLink = slotId and GetInventoryItemLink('player', slotId)
    items[i] = getItemSpec(itemLink)
  end

  return {
    version = '3.3.5a',
    name = playerName,
    realm = GetRealmName() or '',
    race = playerRace or 'Human',
    class = playerClass or 'WARRIOR',
    spec = specName,
    level = UnitLevel('player') or 80,
    talents = talentsStr,
    glyphs = getGlyphs(),
    professions = getProfessions(),
    gear = {
      version = '3.3.5a',
      items = items,
    },
  }
end
