-- In-game Droptimizer UI & AtlasLoot WotLK raid exporter for WoW 3.3.5a
local _, Simulationcraft = ...

local DropFrame = nil
local selectedRaidKey = 'Ulduar25'

local function factionSuffix()
  return UnitFactionGroup('player') == 'Horde' and '_H' or '_A'
end

local function makeNaxx(suffix)
  return {
    { name = 'Patchwerk',      keys = { 'Naxx80Patchwerk' .. suffix } },
    { name = 'Grobbulus',      keys = { 'Naxx80Grobbulus' .. suffix } },
    { name = 'Gluth',          keys = { 'Naxx80Gluth1' .. suffix, 'Naxx80Gluth2' .. suffix } },
    { name = 'Thaddius',       keys = { 'Naxx80Thaddius' .. suffix } },
    { name = "Anub'Rekhan",    keys = { 'Naxx80AnubRekhan' .. suffix } },
    { name = 'Faerlina',       keys = { 'Naxx80Faerlina' .. suffix } },
    { name = 'Maexxna',        keys = { 'Naxx80Maexxna' .. suffix } },
    { name = 'Razuvious',      keys = { 'Naxx80Razuvious' .. suffix } },
    { name = 'Gothik',         keys = { 'Naxx80Gothik' .. suffix } },
    { name = 'Four Horsemen',  keys = { 'Naxx80FourHorsemen' .. suffix } },
    { name = 'Noth',           keys = { 'Naxx80Noth' .. suffix } },
    { name = 'Heigan',         keys = { 'Naxx80Heigan' .. suffix } },
    { name = 'Loatheb',        keys = { 'Naxx80Loatheb' .. suffix } },
    { name = 'Sapphiron',      keys = { 'Naxx80Sapphiron' .. suffix } },
    { name = "Kel'Thuzad",     keys = { 'Naxx80KelThuzad' .. suffix } },
    { name = 'Trash',          keys = { 'Naxx80Trash' .. suffix } },
  }
end

local function makeUlduar(suffix)
  return {
    { name = 'Flame Leviathan', keys = { 'UlduarLeviathan' .. suffix } },
    { name = 'Razorscale',      keys = { 'UlduarRazorscale' .. suffix } },
    { name = 'Ignis',           keys = { 'UlduarIgnis' .. suffix } },
    { name = 'XT-002',          keys = { 'UlduarDeconstructor' .. suffix } },
    { name = 'Iron Council',    keys = { 'UlduarIronCouncil' .. suffix } },
    { name = 'Kologarn',        keys = { 'UlduarKologarn' .. suffix } },
    { name = 'Auriaya',         keys = { 'UlduarAuriaya' .. suffix } },
    { name = 'Hodir',           keys = { 'UlduarHodir' .. suffix } },
    { name = 'Thorim',          keys = { 'UlduarThorim' .. suffix } },
    { name = 'Freya',           keys = { 'UlduarFreya' .. suffix } },
    { name = 'Mimiron',         keys = { 'UlduarMimiron' .. suffix } },
    { name = 'General Vezax',   keys = { 'UlduarVezax' .. suffix } },
    { name = 'Yogg-Saron',      keys = { 'UlduarYoggSaron' .. suffix } },
    { name = 'Algalon',         keys = { 'UlduarAlgalon' .. suffix } },
    { name = 'Trash',           keys = { 'UlduarTrash' .. suffix } },
  }
end

local function makeToC(suffix)
  return function()
    local f = factionSuffix()
    local list = {
      { name = 'Northrend Beasts',  keys = { 'TrialoftheCrusaderNorthrendBeasts' .. suffix .. f } },
      { name = 'Lord Jaraxxus',     keys = { 'TrialoftheCrusaderLordJaraxxus' .. suffix .. f } },
      { name = 'Faction Champions', keys = { 'TrialoftheCrusaderFactionChampions' .. suffix .. f } },
      { name = "Twin Val'kyr",      keys = { 'TrialoftheCrusaderTwinValkyrs' .. suffix .. f } },
      { name = "Anub'arak",         keys = { 'TrialoftheCrusaderAnubarak' .. suffix .. f } },
    }
    if suffix:find('HEROIC') then
      list[#list + 1] = { name = 'Tribute Chest', keys = { 'TrialoftheCrusaderTribute' .. suffix .. f } }
    end
    return list
  end
end

local function makeICC(suffix)
  local list = {
    { name = 'Lord Marrowgar',  keys = { 'ICCLordMarrowgar' .. suffix } },
    { name = 'Lady Deathwhisper', keys = { 'ICCLadyDeathwhisper' .. suffix } },
    { name = 'Gunship Battle',  keys = { 'ICCGunshipBattle' .. suffix } },
    { name = 'Saurfang',        keys = { 'ICCSaurfang' .. suffix } },
    { name = 'Festergut',       keys = { 'ICCFestergut' .. suffix } },
    { name = 'Rotface',         keys = { 'ICCRotface' .. suffix } },
    { name = 'Putricide',       keys = { 'ICCPutricide' .. suffix } },
    { name = 'Blood Council',   keys = { 'ICCCouncil' .. suffix } },
    { name = "Lana'thel",       keys = { 'ICCLanathel' .. suffix } },
    { name = 'Valithria',       keys = { 'ICCValithria' .. suffix } },
    { name = 'Sindragosa',      keys = { 'ICCSindragosa' .. suffix } },
    { name = 'The Lich King',   keys = { 'ICCLichKing' .. suffix } },
  }
  if suffix == '25Man' then
    list[#list + 1] = { name = 'Trash', keys = { 'ICCTrash25Man' } }
  end
  return list
end

local RAID_CATALOG = {
  { key = 'Naxx10',   label = 'Naxxramas 10',      bosses = makeNaxx('') },
  { key = 'Naxx25',   label = 'Naxxramas 25',      bosses = makeNaxx('25Man') },
  { key = 'OSEoE10',  label = 'OS + EoE 10',       bosses = { { name = 'Sartharion', keys = { 'Sartharion' } }, { name = 'Malygos', keys = { 'Malygos' } } } },
  { key = 'OSEoE25',  label = 'OS + EoE 25',       bosses = { { name = 'Sartharion', keys = { 'Sartharion25Man' } }, { name = 'Malygos', keys = { 'Malygos25Man' } } } },
  { key = 'Ulduar10', label = 'Ulduar 10',         bosses = makeUlduar('') },
  { key = 'Ulduar25', label = 'Ulduar 25',         bosses = makeUlduar('25Man') },
  { key = 'ToC10',    label = 'ToC 10',            bosses = makeToC('') },
  { key = 'ToC25',    label = 'ToC 25',            bosses = makeToC('25Man') },
  { key = 'ToGC10',   label = 'ToGC 10H',          bosses = makeToC('HEROIC') },
  { key = 'ToGC25',   label = 'ToGC 25H',          bosses = makeToC('25ManHEROIC') },
  { key = 'Onyxia10', label = 'Onyxia 10',         bosses = { { name = 'Onyxia', keys = { 'Onyxia_1', 'Onyxia_2' } } } },
  { key = 'Onyxia25', label = 'Onyxia 25',         bosses = { { name = 'Onyxia', keys = { 'Onyxia_125Man', 'Onyxia_225Man' } } } },
  { key = 'ICC10',    label = 'ICC 10',            bosses = makeICC('') },
  { key = 'ICC25',    label = 'ICC 25',            bosses = makeICC('25Man') },
  { key = 'ICC10H',   label = 'ICC 10H',           bosses = makeICC('HEROIC') },
  { key = 'ICC25H',   label = 'ICC 25H',           bosses = makeICC('25ManHEROIC') },
  { key = 'RS10',     label = 'Ruby Sanctum 10',   bosses = { { name = 'Halion', keys = { 'Halion' } } } },
  { key = 'RS25',     label = 'Ruby Sanctum 25',   bosses = { { name = 'Halion', keys = { 'Halion25Man' } } } },
  { key = 'RS10H',    label = 'Ruby Sanctum 10H',  bosses = { { name = 'Halion', keys = { 'HalionHEROIC' } } } },
  { key = 'RS25H',    label = 'Ruby Sanctum 25H',  bosses = { { name = 'Halion', keys = { 'Halion25ManHEROIC' } } } },
}

local function findRaidDef(raidKey)
  for _, def in ipairs(RAID_CATALOG) do
    if def.key == raidKey then
      return def
    end
  end
  return RAID_CATALOG[6] -- Ulduar 25 default
end

local function cleanAtlasName(raw)
  if type(raw) ~= 'string' then return '' end
  -- Strip AtlasLoot color/quality prefixes like "=q4="
  local cleaned = raw:gsub('^=q%d+=', ''):gsub('^=[a-z]+=', '')
  return cleaned
end

local CLASS_ALLOWED_ARMOR = {
  WARRIOR     = { a4 = true, a3 = true, a2 = true },
  PALADIN     = { a4 = true, a3 = true, a2 = true, a1 = true },
  DEATHKNIGHT = { a4 = true, a3 = true, a2 = true },
  HUNTER      = { a3 = true, a2 = true },
  SHAMAN      = { a3 = true, a2 = true, a1 = true },
  ROGUE       = { a2 = true },
  DRUID       = { a2 = true, a1 = true },
  MAGE        = { a1 = true },
  PRIEST      = { a1 = true },
  WARLOCK     = { a1 = true },
}

local CLASS_ALLOWED_WEAPONS = {
  WARRIOR     = { w1=true, w2=true, w3=true, w4=true, w5=true, w6=true, w7=true, w8=true, w9=true, w10=true, w11=true, w13=true },
  PALADIN     = { w1=true, w6=true, w7=true, w8=true, w10=true, w16=true },
  DEATHKNIGHT = { w1=true, w6=true, w7=true, w10=true, w21=true },
  HUNTER      = { w1=true, w2=true, w3=true, w4=true, w5=true, w7=true, w9=true, w10=true, w13=true },
  SHAMAN      = { w1=true, w4=true, w6=true, w8=true, w9=true, w13=true, w15=true },
  ROGUE       = { w1=true, w2=true, w3=true, w4=true, w5=true, w6=true, w10=true, w11=true, w13=true },
  DRUID       = { w4=true, w6=true, w7=true, w9=true, w13=true, w14=true },
  MAGE        = { w4=true, w9=true, w10=true, w12=true },
  PRIEST      = { w4=true, w6=true, w9=true, w12=true },
  WARLOCK     = { w4=true, w9=true, w10=true, w12=true },
}

local CLASS_ATLAS_TAG = {
  DRUID = 'c1', HUNTER = 'c2', MAGE = 'c3', PALADIN = 'c4', PRIEST = 'c5',
  ROGUE = 'c6', SHAMAN = 'c7', WARLOCK = 'c8', WARRIOR = 'c9', DEATHKNIGHT = 'c10',
}

local function isItemUsableByClass(desc, playerClass)
  if type(desc) ~= 'string' or desc == '' then return false end
  -- Must be an actual equippable gear slot/weapon/armor (skips tokens, mounts, recipes, quest items)
  local hasGearTag = desc:find('#s%d+#') or desc:find('#h%d+#') or desc:find('#a[1-4]#') or desc:find('#w%d+#')
  if not hasGearTag then return false end
  -- Skip non-gear weapon tags (arrows, bullets, quivers, ammo pouches)
  if desc:find('#w17#') or desc:find('#w18#') or desc:find('#w19#') or desc:find('#w20#') then return false end

  -- Check class-specific restriction (#c1#..#c10#)
  if desc:find('#c%d+#') then
    local myTag = CLASS_ATLAS_TAG[playerClass]
    if not myTag or not desc:find('#' .. myTag .. '#') then
      return false
    end
  end

  -- Check armor type (#a1#..#a4#)
  local armor = desc:match('#(a[1-4])#')
  if armor then
    local allowed = CLASS_ALLOWED_ARMOR[playerClass]
    if allowed and not allowed[armor] then return false end
  end

  -- Check weapon/relic type (#w1#..#w21#)
  local weapon = desc:match('#(w%d+)#')
  if weapon then
    local allowed = CLASS_ALLOWED_WEAPONS[playerClass]
    if allowed and not allowed[weapon] then return false end
  end

  return true
end

local function getItemMetaAndStats(itemId)
  if not GetItemStats then
    return 0, 0, false, false
  end
  local stats = GetItemStats('item:' .. tostring(itemId))
  if type(stats) ~= 'table' then
    return 0, 0, false, false
  end
  local metaSockets = stats['EMPTY_SOCKET_META'] or 0
  local regSockets = (stats['EMPTY_SOCKET_RED'] or 0)
    + (stats['EMPTY_SOCKET_YELLOW'] or 0)
    + (stats['EMPTY_SOCKET_BLUE'] or 0)
    + (stats['EMPTY_SOCKET_PRISMATIC'] or 0)
  local isCaster = (stats['ITEM_MOD_SPELL_POWER_SHORT'] or 0) > 0
    or (stats['ITEM_MOD_INTELLECT_SHORT'] or 0) > 0
    or (stats['ITEM_MOD_SPIRIT_SHORT'] or 0) > 0
    or (stats['ITEM_MOD_MANA_REGENERATION_SHORT'] or 0) > 0
  local isMelee = (stats['ITEM_MOD_STRENGTH_SHORT'] or 0) > 0
    or (stats['ITEM_MOD_AGILITY_SHORT'] or 0) > 0
    or (stats['ITEM_MOD_ATTACK_POWER_SHORT'] or 0) > 0
    or (stats['ITEM_MOD_ARMOR_PENETRATION_RATING_SHORT'] or 0) > 0
    or (stats['ITEM_MOD_EXPERTISE_RATING_SHORT'] or 0) > 0
  return metaSockets, regSockets, isCaster, isMelee
end

local function extractRaidBossDrops(raidDef, playerClass)
  if LoadAddOn then
    LoadAddOn('AtlasLoot')
    LoadAddOn('AtlasLoot_WrathoftheLichKing')
  end
  if not AtlasLoot_Data then
    return nil, 'AtlasLoot_WrathoftheLichKing non charge.'
  end

  local bossList = type(raidDef.bosses) == 'function' and raidDef.bosses() or raidDef.bosses
  local outBosses = {}
  local totalItems = 0

  for _, bossDef in ipairs(bossList) do
    local seen = {}
    local items = {}
    for _, tableKey in ipairs(bossDef.keys) do
      local tbl = AtlasLoot_Data[tableKey]
      if type(tbl) == 'table' then
        for _, row in ipairs(tbl) do
          if type(row) == 'table' then
            local itemId = tonumber(row[2])
            if itemId and itemId > 0 and not seen[itemId] and isItemUsableByClass(row[5], playerClass) then
              seen[itemId] = true
              local itemName = cleanAtlasName(row[4])
              local metaSockets, regSockets, isCaster, isMelee = getItemMetaAndStats(itemId)
              items[#items + 1] = {
                id = itemId,
                name = itemName,
                tags = row[5] or '',
                metaSockets = metaSockets,
                regSockets = regSockets,
                isCaster = isCaster,
                isMelee = isMelee,
              }
              totalItems = totalItems + 1
            end
          end
        end
      end
    end
    if #items > 0 then
      outBosses[#outBosses + 1] = { name = bossDef.name, items = items }
    end
  end

  if totalItems == 0 then
    return nil, 'Aucun loot equipable trouve dans AtlasLoot pour ' .. raidDef.label
  end
  return outBosses, nil
end

function Simulationcraft:QueueDroptimizerRun(raidKey)
  local raidDef = findRaidDef(raidKey or selectedRaidKey)
  local charData = self:BuildWoWSimsCharacter()
  local bosses, err = extractRaidBossDrops(raidDef, charData.class)
  if not bosses then
    DEFAULT_CHAT_FRAME:AddMessage('|cffff5555SimulationCraft Droptimizer:|r ' .. tostring(err))
    return false, err
  end

  local totalItems = 0
  for _, b in ipairs(bosses) do totalItems = totalItems + #b.items end

  self.db.global.droptimizerRequest = {
    timestamp = time(),
    raidKey = raidDef.key,
    raidLabel = raidDef.label,
    character = charData,
    bosses = bosses,
  }

  local msg = string.format(
    'Export pret (%s - %s) pour %s : %d loots (%d boss). Fais /reload !',
    charData.name, charData.spec, raidDef.label, totalItems, #bosses
  )
  DEFAULT_CHAT_FRAME:AddMessage('|cff00ff99SimulationCraft Droptimizer:|r ' .. msg)
  return true, msg
end

local function formatResultsText(results)
  if type(results) ~= 'table' or not results.baselineDps then
    return 'Aucun resultat Droptimizer pour le moment.\n\n'
      .. '1. Lance Tools\\Droptimizer\\start_droptimizer.bat sur ton PC.\n'
      .. '2. Choisis un raid ci-dessus et clique sur "Exporter (/reload)".\n'
      .. '3. Fais /reload en jeu : le rapport HTML s\'ouvre automatiquement.\n'
      .. '4. Un second /reload affiche aussi le classement ici.'
  end

  local lines = {}
  lines[#lines + 1] = string.format(
    '=== %s (%s - %s) ===',
    results.raidLabel or 'Raid',
    results.characterName or '?',
    results.spec or '?'
  )
  lines[#lines + 1] = string.format('DPS actuel (baseline) : %.1f DPS', results.baselineDps)
  lines[#lines + 1] = ''

  if type(results.topUpgrades) == 'table' and #results.topUpgrades > 0 then
    lines[#lines + 1] = '--- Meilleures upgrades ---'
    for i, item in ipairs(results.topUpgrades) do
      if i > 25 then break end
      lines[#lines + 1] = string.format(
        '%2d. +%.1f DPS (+%.2f%%) | %s [%s] (%s)',
        i,
        item.deltaDps or 0,
        item.deltaPct or 0,
        item.itemName or ('Item #' .. tostring(item.itemId)),
        item.slot or '?',
        item.boss or '?'
      )
    end
  else
    lines[#lines + 1] = 'Aucune upgrade DPS trouvee dans ce raid.'
  end

  return table.concat(lines, '\n')
end

function Simulationcraft:ShowDroptimizerFrame()
  if not DropFrame then
    local f = CreateFrame('Frame', 'SimcDropFrame', UIParent, 'DialogBoxFrame')
    f:SetSize(720, 480)
    f:SetPoint('CENTER', 0, 0)
    f:SetBackdrop({
      bgFile = 'Interface\\DialogFrame\\UI-DialogBox-Background',
      edgeFile = 'Interface\\PVPFrame\\UI-Character-PVP-Highlight',
      edgeSize = 16,
      insets = { left = 8, right = 8, top = 8, bottom = 8 },
    })
    f:SetMovable(true)
    f:EnableMouse(true)
    f:SetClampedToScreen(true)
    f:SetScript('OnMouseDown', function(self, btn)
      if btn == 'LeftButton' then self:StartMoving() end
    end)
    f:SetScript('OnMouseUp', function(self)
      self:StopMovingOrSizing()
    end)

    local title = f:CreateFontString(nil, 'OVERLAY', 'GameFontNormalLarge')
    title:SetPoint('TOPLEFT', 16, -14)
    title:SetText('SimulationCraft — Droptimizer (WoWSims Local)')
    f.titleText = title

    -- Raid selector buttons (4 columns x 5 rows)
    local raidButtons = {}
    local function updateSelection()
      for _, b in ipairs(raidButtons) do
        if b.raidKey == selectedRaidKey then
          b:LockHighlight()
        else
          b:UnlockHighlight()
        end
      end
    end

    for idx, def in ipairs(RAID_CATALOG) do
      local col = (idx - 1) % 5
      local row = math.floor((idx - 1) / 5)
      local btn = CreateFrame('Button', nil, f, 'UIPanelButtonTemplate')
      btn:SetSize(130, 22)
      btn:SetPoint('TOPLEFT', 16 + col * 136, -42 - row * 25)
      btn:SetText(def.label)
      btn.raidKey = def.key
      btn:SetScript('OnClick', function(self)
        selectedRaidKey = self.raidKey
        updateSelection()
      end)
      raidButtons[#raidButtons + 1] = btn
    end
    updateSelection()

    local statusText = f:CreateFontString(nil, 'OVERLAY', 'GameFontHighlightSmall')
    statusText:SetPoint('TOPLEFT', 16, -150)
    statusText:SetPoint('RIGHT', -16, 0)
    statusText:SetJustifyH('LEFT')
    statusText:SetText('Selectionne un raid puis clique sur "Exporter pour Droptimizer".')
    f.statusText = statusText

    local exportBtn = CreateFrame('Button', nil, f, 'UIPanelButtonTemplate')
    exportBtn:SetSize(220, 26)
    exportBtn:SetPoint('TOPLEFT', 16, -172)
    exportBtn:SetText('Exporter pour Droptimizer')
    exportBtn:SetScript('OnClick', function()
      local ok, msg = Simulationcraft:QueueDroptimizerRun(selectedRaidKey)
      statusText:SetText(msg or '')
      if ok then
        statusText:SetTextColor(0.2, 1.0, 0.5)
      else
        statusText:SetTextColor(1.0, 0.3, 0.3)
      end
    end)

    local reloadBtn = CreateFrame('Button', nil, f, 'UIPanelButtonTemplate')
    reloadBtn:SetSize(130, 26)
    reloadBtn:SetPoint('LEFT', exportBtn, 'RIGHT', 10, 0)
    reloadBtn:SetText('Reload UI')
    reloadBtn:SetScript('OnClick', function()
      ReloadUI()
    end)

    local sf = CreateFrame('ScrollFrame', 'SimcDropScrollFrame', f, 'UIPanelScrollFrameTemplate')
    sf:SetPoint('TOPLEFT', 16, -208)
    sf:SetPoint('RIGHT', -34, 0)
    sf:SetPoint('BOTTOM', SimcDropFrameButton, 'TOP', 0, 6)

    local eb = CreateFrame('EditBox', 'SimcDropEditBox', sf)
    eb:SetSize(650, 220)
    eb:SetMultiLine(true)
    eb:SetAutoFocus(false)
    eb:SetFontObject('ChatFontNormal')
    eb:SetScript('OnEscapePressed', function() f:Hide() end)
    sf:SetScrollChild(eb)
    f.resultsBox = eb

    DropFrame = f
  end

  local cur = self:BuildWoWSimsCharacter()
  DropFrame.titleText:SetText(string.format('Droptimizer — %s (%s %s)', cur.name, cur.class, cur.spec))
  DropFrame.resultsBox:SetText(formatResultsText(self.db and self.db.global and self.db.global.droptimizerResults))
  DropFrame:Show()
end
