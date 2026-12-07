"""WoWSims WotLK native CLI runner & protojson request builder."""

import json
from copy import deepcopy
import os
import re
import subprocess
import tempfile
import urllib.request
import zipfile

WOWSIMCLI_URL = (
    "https://github.com/wowsims/wotlk/releases/download/v0.1.92/wowsimcli-windows.exe.zip"
)

RACE_MAP = {
    "BloodElf": "RaceBloodElf",
    "Blood Elf": "RaceBloodElf",
    "Draenei": "RaceDraenei",
    "Dwarf": "RaceDwarf",
    "Gnome": "RaceGnome",
    "Human": "RaceHuman",
    "NightElf": "RaceNightElf",
    "Night Elf": "RaceNightElf",
    "Orc": "RaceOrc",
    "Tauren": "RaceTauren",
    "Troll": "RaceTroll",
    "Undead": "RaceUndead",
    "Scourge": "RaceUndead",
}

CLASS_MAP = {
    "DEATHKNIGHT": "ClassDeathknight",
    "DRUID": "ClassDruid",
    "HUNTER": "ClassHunter",
    "MAGE": "ClassMage",
    "PALADIN": "ClassPaladin",
    "PRIEST": "ClassPriest",
    "ROGUE": "ClassRogue",
    "SHAMAN": "ClassShaman",
    "WARLOCK": "ClassWarlock",
    "WARRIOR": "ClassWarrior",
}

# Maps (CLASS, spec) -> (proto oneof json field, default spec payload)
SPEC_MAP = {
    ("WARRIOR", "arms"): ("warrior", {"options": {"startingRage": 50, "useRecklessness": True, "useShatteringThrow": True, "shout": "WarriorShoutBattle"}}),
    ("WARRIOR", "fury"): ("warrior", {"options": {"startingRage": 50, "useRecklessness": True, "useShatteringThrow": True, "shout": "WarriorShoutBattle"}}),
    ("WARRIOR", "protection"): ("protectionWarrior", {"options": {"startingRage": 50, "shout": "WarriorShoutCommanding"}}),
    ("PALADIN", "retribution"): ("retributionPaladin", {"options": {"judgement": "JudgementOfWisdom", "seal": "Vengeance", "aura": "RetributionAura"}}),
    ("PALADIN", "protection"): ("protectionPaladin", {"options": {"judgement": "JudgementOfWisdom", "seal": "Vengeance", "aura": "RetributionAura"}}),
    ("PALADIN", "holy"): ("holyPaladin", {"options": {"judgement": "JudgementOfWisdom", "aura": "DevotionAura"}}),
    ("DEATHKNIGHT", "blood"): ("deathknight", {"options": {"startingRunicPower": 0}}),
    ("DEATHKNIGHT", "frost"): ("deathknight", {"options": {"startingRunicPower": 0}}),
    ("DEATHKNIGHT", "unholy"): ("deathknight", {"options": {"startingRunicPower": 0}}),
    ("DRUID", "balance"): ("balanceDruid", {"options": {"innervateTarget": {}}}),
    ("DRUID", "feral"): ("feralDruid", {"options": {"innervateTarget": {}, "latencyMs": 100}}),
    ("DRUID", "restoration"): ("restorationDruid", {"options": {"innervateTarget": {}}}),
    ("HUNTER", "beast_mastery"): ("hunter", {"options": {"ammo": "SaroniteRazorheads", "petType": "Wolf"}}),
    ("HUNTER", "marksmanship"): ("hunter", {"options": {"ammo": "SaroniteRazorheads", "petType": "Wolf"}}),
    ("HUNTER", "survival"): ("hunter", {"options": {"ammo": "SaroniteRazorheads", "petType": "Wolf"}}),
    ("MAGE", "arcane"): ("mage", {"options": {"armor": "MoltenArmor"}}),
    ("MAGE", "fire"): ("mage", {"options": {"armor": "MoltenArmor"}}),
    ("MAGE", "frost"): ("mage", {"options": {"armor": "MoltenArmor"}}),
    ("PRIEST", "shadow"): ("shadowPriest", {"options": {"armor": "InnerFire"}}),
    ("PRIEST", "discipline"): ("healingPriest", {"options": {}}),
    ("PRIEST", "holy"): ("healingPriest", {"options": {}}),
    ("ROGUE", "assassination"): ("rogue", {"options": {"mhImbue": "InstantPoison", "ohImbue": "DeadlyPoison"}}),
    ("ROGUE", "combat"): ("rogue", {"options": {"mhImbue": "InstantPoison", "ohImbue": "DeadlyPoison"}}),
    ("ROGUE", "subtlety"): ("rogue", {"options": {"mhImbue": "InstantPoison", "ohImbue": "DeadlyPoison"}}),
    ("SHAMAN", "elemental"): ("elementalShaman", {"options": {"shield": "WaterShield"}}),
    ("SHAMAN", "enhancement"): ("enhancementShaman", {"options": {"shield": "LightningShield", "imbueMh": "WindfuryWeapon", "imbueOh": "FlametongueWeapon"}}),
    ("SHAMAN", "restoration"): ("restorationShaman", {"options": {"shield": "WaterShield"}}),
    ("WARLOCK", "affliction"): ("warlock", {"options": {"armor": "FelArmor", "summon": "Felhunter"}}),
    ("WARLOCK", "demonology"): ("warlock", {"options": {"armor": "FelArmor", "summon": "Felguard"}}),
    ("WARLOCK", "destruction"): ("warlock", {"options": {"armor": "FelArmor", "summon": "Imp"}}),
}

DEFAULT_RAID_BUFFS = {
    "giftOfTheWild": "TristateEffectImproved",
    "powerWordFortitude": "TristateEffectImproved",
    "abominationsMight": True,
    "swiftRetribution": True,
    "elementalOath": True,
    "sanctifiedRetribution": True,
    "leaderOfThePack": "TristateEffectImproved",
    "icyTalons": True,
    "totemOfWrath": True,
    "demonicPact": 400,
    "wrathOfAirTotem": True,
    "strengthOfEarthTotem": "TristateEffectImproved",
    "arcaneBrilliance": True,
    "divineSpirit": True,
    "bloodlust": True,
}

DEFAULT_DEBUFFS = {
    "bloodFrenzy": True,
    "faerieFire": "TristateEffectImproved",
    "sunderArmor": True,
    "curseOfElements": True,
    "ebonPlaguebringer": True,
    "heartOfTheCrusader": True,
    "judgementOfWisdom": True,
    "shadowMastery": True,
    "misery": True,
    "mangle": True,
}

DEFAULT_INDIVIDUAL_BUFFS = {
    "blessingOfKings": True,
    "blessingOfMight": "TristateEffectImproved",
    "blessingOfWisdom": "TristateEffectImproved",
}

DEFAULT_ENCOUNTER = {
    "duration": 180,
    "durationVariation": 15,
    "executeProportion20": 0.2,
    "executeProportion25": 0.25,
    "executeProportion35": 0.35,
    "targets": [
        {
            "id": 31146,
            "name": "Raid Boss",
            "level": 83,
            "mobType": "MobTypeGiant",
            "stats": [0] * 20 + [10643],  # StatArmor in WoWSims v0.1.92 common.proto
            "minBaseDamage": 65000,
            "swingSpeed": 1.5,
        }
    ],
}


def ensure_wowsimcli(bin_dir: str) -> str:
    os.makedirs(bin_dir, exist_ok=True)
    exe_path = os.path.join(bin_dir, "wowsimcli.exe")
    if os.path.exists(exe_path):
        return exe_path

    zip_path = os.path.join(bin_dir, "wowsimcli-windows.exe.zip")
    print(f"[Droptimizer] Downloading wowsimcli-windows.exe from {WOWSIMCLI_URL} ...")
    req = urllib.request.Request(WOWSIMCLI_URL, headers={"User-Agent": "SimC-Droptimizer/1.0"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(zip_path, "wb") as out:
        out.write(resp.read())

    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.namelist():
            if member.lower().endswith(".exe"):
                with zf.open(member) as src, open(exe_path, "wb") as dst:
                    dst.write(src.read())
                break
    os.remove(zip_path)
    if not os.path.exists(exe_path):
        raise RuntimeError("wowsimcli.exe not found inside downloaded archive")
    print(f"[Droptimizer] Installed {exe_path}")
    return exe_path


def _normalize_gear_items(raw_items) -> list:
    items = []
    if isinstance(raw_items, dict):
        seq = [raw_items.get(i) for i in range(1, 18)]
    elif isinstance(raw_items, list):
        seq = list(raw_items)[:17]
    else:
        seq = []

    while len(seq) < 17:
        seq.append(None)

    for entry in seq:
        if not isinstance(entry, dict) or entry.get("__json_null") or not entry.get("id"):
            items.append({})
        else:
            spec = {"id": int(entry["id"])}
            if entry.get("enchant"):
                spec["enchant"] = int(entry["enchant"])
            gems = entry.get("gems")
            if isinstance(gems, list) and gems:
                spec["gems"] = [int(g) for g in gems]
            items.append(spec)
    return items


def _normalize_glyphs(raw_glyphs) -> dict:
    if not isinstance(raw_glyphs, dict):
        return {}
    out = {}
    majors = raw_glyphs.get("major") or []
    minors = raw_glyphs.get("minor") or []
    if isinstance(majors, list):
        for idx, g in enumerate(majors[:3], start=1):
            sid = g.get("spellID") if isinstance(g, dict) else g
            if sid:
                out[f"major{idx}"] = int(sid)
    if isinstance(minors, list):
        for idx, g in enumerate(minors[:3], start=1):
            sid = g.get("spellID") if isinstance(g, dict) else g
            if sid:
                out[f"minor{idx}"] = int(sid)
    return out


APL_BASE_URL = "https://raw.githubusercontent.com/wowsims/wotlk/master/ui/"

APL_PATH_MAP = {
    ("WARRIOR", "fury"): "warrior/apls/fury.apl.json",
    ("WARRIOR", "arms"): "warrior/apls/arms.apl.json",
    ("WARRIOR", "protection"): "protection_warrior/apls/default.apl.json",
    ("MAGE", "fire"): "mage/apls/fire.apl.json",
    ("MAGE", "arcane"): "mage/apls/arcane.apl.json",
    ("MAGE", "frost"): "mage/apls/frost.apl.json",
    ("PALADIN", "retribution"): "retribution_paladin/apls/default.apl.json",
    ("PALADIN", "protection"): "protection_paladin/apls/default.apl.json",
    ("DEATHKNIGHT", "unholy"): "deathknight/apls/uh_dw_ss.apl.json",
    ("DEATHKNIGHT", "frost"): "deathknight/apls/frost_bl_pesti.apl.json",
    ("DEATHKNIGHT", "blood"): "deathknight/apls/blood_dps.apl.json",
    ("DRUID", "balance"): "balance_druid/apls/basic_apl.apl.json",
    ("DRUID", "feral"): "feral_druid/apls/default.apl.json",
    ("HUNTER", "marksmanship"): "hunter/apls/mm.apl.json",
    ("HUNTER", "survival"): "hunter/apls/sv.apl.json",
    ("HUNTER", "beast_mastery"): "hunter/apls/bm.apl.json",
    ("PRIEST", "shadow"): "shadow_priest/apls/default.apl.json",
    ("ROGUE", "assassination"): "rogue/apls/mutilate.apl.json",
    ("ROGUE", "combat"): "rogue/apls/combat_expose.apl.json",
    ("ROGUE", "subtlety"): "rogue/apls/subtlety.apl.json",
    ("SHAMAN", "elemental"): "elemental_shaman/apls/default.apl.json",
    ("WARLOCK", "affliction"): "warlock/apls/affliction.apl.json",
    ("WARLOCK", "demonology"): "warlock/apls/demonology.apl.json",
    ("WARLOCK", "destruction"): "warlock/apls/destruction.apl.json",
}


def load_spec_apl(cls: str, spec: str) -> dict:
    apl_rel = APL_PATH_MAP.get((cls, spec))
    if not apl_rel:
        return {"type": "TypeAuto"}
    apl_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "apls")
    os.makedirs(apl_dir, exist_ok=True)
    cache_path = os.path.join(apl_dir, f"{cls.lower()}_{spec}.apl.json")
    if os.path.exists(cache_path):
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    try:
        url = APL_BASE_URL + apl_rel
        req = urllib.request.Request(url, headers={"User-Agent": "SimC-Droptimizer/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        print(f"[Droptimizer] Cached official APL for {cls} ({spec})")
        return data
    except Exception as e:
        print(f"[Droptimizer] Warning: could not fetch APL for {cls}/{spec} ({e}), using TypeAuto")
        return {"type": "TypeAuto"}


def build_raid_sim_request(character: dict, config: dict, presets_dir: str = None) -> dict:
    cls = str(character.get("class", "WARRIOR")).upper()
    spec = str(character.get("spec", "fury")).lower()
    race = RACE_MAP.get(character.get("race", "Human"), "RaceHuman")
    wow_class = CLASS_MAP.get(cls, "ClassWarrior")

    # Optional user preset override (full RaidSimRequest exported from WoWLegacySims UI)
    if presets_dir:
        preset_path = os.path.join(presets_dir, f"{cls.lower()}_{spec}.json")
        if os.path.exists(preset_path):
            with open(preset_path, "r", encoding="utf-8") as f:
                preset = json.load(f)
            player = preset["raid"]["parties"][0]["players"][0]
            player["equipment"] = {"items": _normalize_gear_items(character.get("gear", {}).get("items"))}
            if character.get("talents"):
                player["talentsString"] = character["talents"]
            return preset

    spec_key, spec_val = SPEC_MAP.get((cls, spec), ("warrior", {"options": {}}))
    if (cls, spec) == ("SHAMAN", "enhancement"):
        mh = config.get("enhancementMainHand", "WindfuryWeapon")
        rotations = {"WindfuryWeapon": "wf", "FlametongueWeapon": "ft"}
        if mh not in rotations:
            raise ValueError("enhancementMainHand : choisir WindfuryWeapon ou FlametongueWeapon")
        spec_val = {"options": dict(spec_val["options"], imbueMh=mh)}
        path = os.path.join(os.path.dirname(__file__), "rotations", f"default_{rotations[mh]}.apl.json")
        with open(path, encoding="utf-8") as f:
            rotation = json.load(f)
    else:
        rotation = load_spec_apl(cls, spec)

    profs = character.get("professions") or []
    prof1 = profs[0]["name"] if len(profs) >= 1 and isinstance(profs[0], dict) else "ProfessionUnknown"
    prof2 = profs[1]["name"] if len(profs) >= 2 and isinstance(profs[1], dict) else "ProfessionUnknown"

    player = {
        "name": character.get("name", "Player"),
        "race": race,
        "class": wow_class,
        "equipment": {"items": _normalize_gear_items(character.get("gear", {}).get("items"))},
        "talentsString": character.get("talents", ""),
        "glyphs": _normalize_glyphs(character.get("glyphs")),
        "profession1": prof1,
        "profession2": prof2,
        "buffs": DEFAULT_INDIVIDUAL_BUFFS,
        "rotation": rotation,
        spec_key: spec_val,
    }

    encounter = deepcopy(DEFAULT_ENCOUNTER)
    if config.get("duration"):
        encounter["duration"] = int(config["duration"])

    return {
        "raid": {
            "parties": [{"players": [player], "buffs": {}}],
            "numActiveParties": 5,
            "buffs": DEFAULT_RAID_BUFFS,
            "debuffs": DEFAULT_DEBUFFS,
        },
        "encounter": encounter,
        "simOptions": {
            "iterations": int(config.get("iterations", 1500)),
            "randomSeed": 101,
        },
    }


# Maps AtlasLoot slot tags to WoWSims 0-based gear slot index (for copying current slot enchant)
_ATLAS_TAG_TO_SLOT_IDX = {
    "#s1#": 0,   # Head
    "#s2#": 1,   # Neck
    "#s3#": 2,   # Shoulder
    "#s4#": 3,   # Back
    "#s5#": 4,   # Chest
    "#s8#": 5,   # Wrist
    "#s9#": 6,   # Hands
    "#s10#": 7,  # Waist
    "#s11#": 8,  # Legs
    "#s12#": 9,  # Feet
    "#s13#": 10, # Finger1
    "#s14#": 12, # Trinket1
    "#h1#": 14,  # 1H Weapon -> MainHand enchant
    "#h2#": 14,  # 2H Weapon -> MainHand enchant
    "#h3#": 14,  # MainHand Weapon
    "#h4#": 15,  # OffHand Weapon
    "#s15#": 15, # Held in Off-Hand
    "#w8#": 15,  # Shield
    "#w2#": 16, "#w3#": 16, "#w5#": 16, "#w11#": 16, "#w12#": 16, # Ranged
}


def _slot_enchant_for_tags(tags: str, gear_items: list) -> int:
    if not tags or not gear_items:
        return 0
    for tag, idx in _ATLAS_TAG_TO_SLOT_IDX.items():
        if tag in tags and idx < len(gear_items):
            ench = gear_items[idx].get("enchant", 0)
            if ench:
                return int(ench)
    return 0


# Jewelcrafting Dragon's Eye gem IDs (unique-equipped 3 max; avoid auto-filling new drops with them)
_JC_DRAGONS_EYE_IDS = set(range(42142, 42159))


def _detect_player_gems(gear_items: list) -> tuple:
    """Return (meta_gem_id, primary_gem_id) inferred from the player's currently equipped gear."""
    meta_gem = 0
    if gear_items and gear_items[0].get("gems"):
        meta_gem = int(gear_items[0]["gems"][0])

    counts = {}
    for idx, it in enumerate(gear_items):
        gems = it.get("gems") or []
        for g_idx, g in enumerate(gems):
            gid = int(g)
            if gid <= 0 or gid in _JC_DRAGONS_EYE_IDS:
                continue
            if idx == 0 and g_idx == 0 and gid == meta_gem:
                continue
            counts[gid] = counts.get(gid, 0) + 1

    primary_gem = max(counts, key=counts.get) if counts else 0
    return meta_gem, primary_gem


def build_replace_input(bosses: list, fast_mode: bool = True, character: dict = None) -> tuple:
    atlas_tags = _load_atlas_item_tags()
    gear_items = _normalize_gear_items((character or {}).get("gear", {}).get("items")) if character else []
    meta_gem, primary_gem = _detect_player_gems(gear_items)
    # Skip items already equipped in non-weapon slots (0..13, 16) to avoid double-trinket / double-ring bugs
    equipped_unique = set()
    for idx, it in enumerate(gear_items):
        if idx not in (14, 15) and it.get("id"):
            equipped_unique.add(int(it["id"]))

    seen = set()
    items = []
    boss_map = {}
    for boss in bosses or []:
        bname = boss.get("name", "Unknown")
        for it in boss.get("items") or []:
            iid = int(it.get("id", 0))
            if iid <= 0 or iid in equipped_unique:
                continue
            boss_map.setdefault(iid, [])
            if bname not in boss_map[iid]:
                boss_map[iid].append(bname)
            if iid not in seen:
                seen.add(iid)
                tags = it.get("tags") or atlas_tags.get(iid, "")
                spec = {"id": iid}
                ench = _slot_enchant_for_tags(tags, gear_items)
                if ench:
                    spec["enchant"] = ench
                meta_count = int(it.get("metaSockets") or 0)
                reg_count = int(it.get("regSockets") or 0)
                gems = []
                if meta_count > 0 and meta_gem:
                    gems.extend([meta_gem] * meta_count)
                if reg_count > 0 and primary_gem:
                    gems.extend([primary_gem] * reg_count)
                if gems:
                    spec["gems"] = gems
                items.append(spec)
    return {
        "combinations": False,
        "fast_mode": bool(fast_mode),
        "Items": items,
    }, boss_map


_CSV_LINE_RE = re.compile(r"^\[(.*)\],([0-9.]+)\s*$")


def parse_bulk_csv(
    csv_text: str,
    bosses: list,
    player_class: str = "",
    spec: str = "",
    mainhand_id: int = 0,
) -> dict:
    atlas_tags = _load_atlas_item_tags()
    allow_dw = can_dual_wield(player_class, spec) if player_class else True
    mh_tags = atlas_tags.get(int(mainhand_id or 0), "")
    # Polearms (#w7#) and Staves (#w9#) can never be dual-wielded with an OffHand (even with Titan's Grip)
    if "#w7#" in mh_tags or "#w9#" in mh_tags:
        allow_dw = False

    name_to_meta = {}
    for boss in bosses or []:
        bname = boss.get("name", "Unknown")
        for it in boss.get("items") or []:
            iname = (it.get("name") or "").strip()
            iid = int(it.get("id", 0))
            if iname:
                tags = it.get("tags") or atlas_tags.get(iid, "")
                name_to_meta.setdefault(iname.lower(), {"id": iid, "boss": bname, "name": iname, "tags": tags})

    baseline_dps = 0.0
    raw_entries = []

    for line in csv_text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = _CSV_LINE_RE.match(line)
        if not m:
            continue
        label, dps_str = m.group(1), m.group(2)
        dps = float(dps_str)
        if label == "BASE RESULT":
            baseline_dps = dps
            continue
        if "@" in label:
            # Handle multi-part swap lines like "NewRing@ItemSlotFinger1;OldRing@ItemSlotFinger2"
            first_part = label.split(";", 1)[0]
            if "@" in first_part:
                item_name, slot_raw = first_part.rsplit("@", 1)
                slot = slot_raw.replace("ItemSlot", "")
            else:
                item_name, slot = first_part, ""
        else:
            item_name, slot = label, ""
        raw_entries.append((item_name.strip(), slot, dps))

    # Deduplicate dual-slot items (Ring1/2, Trinket1/2, MainHand/OffHand) keeping best DPS slot
    best_by_name = {}
    for item_name, slot, dps in raw_entries:
        meta = name_to_meta.get(item_name.lower(), {})
        tags = meta.get("tags", "")
        # Guard against wowsimcli equipping a 1H weapon in OffHand on a non-dual-wield class (e.g. Mage + 2H Staff)
        if slot == "OffHand" and not allow_dw and "#s15#" not in tags and "#w8#" not in tags:
            continue
        prev = best_by_name.get(item_name)
        if prev is None or dps > prev["dps"]:
            delta_dps = dps - baseline_dps
            delta_pct = (delta_dps / baseline_dps * 100.0) if baseline_dps > 0 else 0.0
            best_by_name[item_name] = {
                "itemId": meta.get("id", 0),
                "itemName": item_name,
                "slot": slot,
                "boss": meta.get("boss", "Unknown"),
                "dps": round(dps, 1),
                "deltaDps": round(delta_dps, 1),
                "deltaPct": round(delta_pct, 2),
            }

    items = sorted(best_by_name.values(), key=lambda x: x["deltaDps"], reverse=True)

    # Group by boss preserving raid boss order
    boss_order = [b.get("name", "Unknown") for b in (bosses or [])]
    by_boss_dict = {}
    for item in items:
        by_boss_dict.setdefault(item["boss"], []).append(item)

    by_boss = []
    for bname in boss_order:
        if bname in by_boss_dict:
            by_boss.append({"name": bname, "items": by_boss_dict.pop(bname)})
    for bname, bitems in by_boss_dict.items():
        by_boss.append({"name": bname, "items": bitems})

    return {
        "baselineDps": round(baseline_dps, 1),
        "items": items,
        "byBoss": by_boss,
    }


_UNKNOWN_ITEM_RE = re.compile(r"unknown item with id (\d+)")
_ATLAS_ROW_RE = re.compile(r'\{\s*\d+\s*,\s*(\d+)\s*,\s*"[^"]*"\s*,\s*"[^"]*"\s*,\s*"([^"]*)"')

_CLASS_ALLOWED_ARMOR = {
    "WARRIOR": {"a4", "a3", "a2"},
    "PALADIN": {"a4", "a3", "a2", "a1"},
    "DEATHKNIGHT": {"a4", "a3", "a2"},
    "HUNTER": {"a3", "a2"},
    "SHAMAN": {"a3", "a2", "a1"},
    "ROGUE": {"a2"},
    "DRUID": {"a2", "a1"},
    "MAGE": {"a1"},
    "PRIEST": {"a1"},
    "WARLOCK": {"a1"},
}

_CLASS_ALLOWED_WEAPONS = {
    "WARRIOR": {"w1", "w2", "w3", "w4", "w5", "w6", "w7", "w8", "w9", "w10", "w11", "w13"},
    "PALADIN": {"w1", "w6", "w7", "w8", "w10", "w16"},
    "DEATHKNIGHT": {"w1", "w6", "w7", "w10", "w21"},
    "HUNTER": {"w1", "w2", "w3", "w4", "w5", "w7", "w9", "w10", "w13"},
    "SHAMAN": {"w1", "w4", "w6", "w8", "w9", "w13", "w15"},
    "ROGUE": {"w1", "w2", "w3", "w4", "w5", "w6", "w10", "w11", "w13"},
    "DRUID": {"w4", "w6", "w7", "w9", "w13", "w14"},
    "MAGE": {"w4", "w9", "w10", "w12"},
    "PRIEST": {"w4", "w6", "w9", "w12"},
    "WARLOCK": {"w4", "w9", "w10", "w12"},
}

_CLASS_ATLAS_TAG = {
    "DRUID": "c1", "HUNTER": "c2", "MAGE": "c3", "PALADIN": "c4", "PRIEST": "c5",
    "ROGUE": "c6", "SHAMAN": "c7", "WARLOCK": "c8", "WARRIOR": "c9", "DEATHKNIGHT": "c10",
}

_ATLAS_TAGS_CACHE = None


def _load_atlas_item_tags() -> dict:
    global _ATLAS_TAGS_CACHE
    if _ATLAS_TAGS_CACHE is not None:
        return _ATLAS_TAGS_CACHE
    _ATLAS_TAGS_CACHE = {}
    wow_root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    al_path = os.path.join(wow_root, "Interface", "AddOns", "AtlasLoot_WrathoftheLichKing", "wrathofthelichking.lua")
    if os.path.exists(al_path):
        with open(al_path, "r", encoding="utf-8", errors="replace") as f:
            for m in _ATLAS_ROW_RE.finditer(f.read()):
                iid = int(m.group(1))
                if iid not in _ATLAS_TAGS_CACHE:
                    _ATLAS_TAGS_CACHE[iid] = m.group(2)
    return _ATLAS_TAGS_CACHE


_DUAL_WIELD_SPECS = {
    ("ROGUE", "assassination"), ("ROGUE", "combat"), ("ROGUE", "subtlety"),
    ("WARRIOR", "fury"),
    ("DEATHKNIGHT", "frost"), ("DEATHKNIGHT", "unholy"), ("DEATHKNIGHT", "blood"),
    ("SHAMAN", "enhancement"),
    ("HUNTER", "beast_mastery"), ("HUNTER", "marksmanship"), ("HUNTER", "survival"),
}


def can_dual_wield(player_class: str, spec: str) -> bool:
    return (str(player_class or "").upper(), str(spec or "").lower()) in _DUAL_WIELD_SPECS


def is_item_usable_by_class(tags: str, player_class: str, spec: str = "") -> bool:
    if not tags:
        return True
    if not re.search(r"#(?:s\d+|h\d+|a[1-4]|w\d+)#", tags):
        return False
    if any(t in tags for t in ("#w17#", "#w18#", "#w19#", "#w20#")):
        return False
    cls = str(player_class or "").upper()
    sp = str(spec or "").lower()
    # Non-dual-wield classes can never equip Off-Hand melee weapons (#h4#)
    if "#h4#" in tags and cls in ("MAGE", "PRIEST", "WARLOCK", "DRUID", "PALADIN"):
        return False
    # Titan's Grip Fury Warrior: only 2H Axes/Maces/Swords (#h2# + #w1#/#w6#/#w10#) and ranged/thrown, no 1H/shields/polearms/staves
    if cls == "WARRIOR" and sp == "fury":
        if any(t in tags for t in ("#h1#", "#h3#", "#h4#", "#w4#", "#w7#", "#w8#", "#w9#", "#w13#")):
            return False
    if re.search(r"#c\d+#", tags):
        my_tag = _CLASS_ATLAS_TAG.get(cls)
        if not my_tag or f"#{my_tag}#" not in tags:
            return False
    m_armor = re.search(r"#(a[1-4])#", tags)
    if m_armor and cls in _CLASS_ALLOWED_ARMOR and m_armor.group(1) not in _CLASS_ALLOWED_ARMOR[cls]:
        return False
    m_weap = re.search(r"#(w\d+)#", tags)
    if m_weap and cls in _CLASS_ALLOWED_WEAPONS and m_weap.group(1) not in _CLASS_ALLOWED_WEAPONS[cls]:
        return False
    return True


_CASTER_SPECS = {
    ("MAGE", "arcane"), ("MAGE", "fire"), ("MAGE", "frost"),
    ("PRIEST", "shadow"), ("PRIEST", "discipline"), ("PRIEST", "holy"),
    ("WARLOCK", "affliction"), ("WARLOCK", "demonology"), ("WARLOCK", "destruction"),
    ("DRUID", "balance"), ("DRUID", "restoration"),
    ("SHAMAN", "elemental"), ("SHAMAN", "restoration"),
    ("PALADIN", "holy"),
}

# WotLK trinkets whose static stat is Crit/Haste/Hit so stat checks alone don't separate caster vs melee procs
_CASTER_ONLY_TRINKETS = {
    40255, 40432, 40682, 45308, 45466, 45490, 45518, 45535, 45866, 45929,
    47182, 47188, 47316, 47477, 47059, 47432, 47271, 47041,
    50348, 50353, 50357, 50358, 50360, 50365, 50366, 54572, 54588,
}
_MELEE_ONLY_TRINKETS = {
    40256, 40431, 40684, 42987, 45263, 45286, 45522, 45609, 45931, 46038,
    47115, 47131, 47303, 47464, 47214,
    50342, 50343, 50351, 50355, 50362, 50363, 50706, 54569, 54590,
}


def filter_bosses_for_class(bosses: list, player_class: str, spec: str = "") -> list:
    atlas_tags = _load_atlas_item_tags()
    is_caster_spec = (str(player_class or "").upper(), str(spec or "").lower()) in _CASTER_SPECS
    out = []
    for boss in bosses or []:
        kept = []
        for it in boss.get("items") or []:
            iid = int(it.get("id", 0))
            tags = it.get("tags") or atlas_tags.get(iid, "")
            if not is_item_usable_by_class(tags, player_class, spec):
                continue
            if (player_class.upper(), spec.lower()) == ("SHAMAN", "enhancement") and re.search(r"#w(?:1|4|6|9|13)#", tags):
                kept.append(it)  # Spell power contributes to Enhancement damage, even on a pure caster weapon.
                continue
            if is_caster_spec:
                if iid in _MELEE_ONLY_TRINKETS:
                    continue
                if it.get("isMelee") and not it.get("isCaster"):
                    continue
            else:
                if iid in _CASTER_ONLY_TRINKETS:
                    continue
                if it.get("isCaster") and not it.get("isMelee"):
                    continue
            kept.append(it)
        if kept:
            out.append({"name": boss.get("name", "Unknown"), "items": kept})
    return out


def run_droptimizer(request: dict, bin_dir: str, config: dict, presets_dir: str = None) -> dict:
    exe_path = ensure_wowsimcli(bin_dir)
    character = request.get("character") or {}
    player_class = character.get("class", "")
    spec = character.get("spec", "")
    bosses = filter_bosses_for_class(request.get("bosses") or [], player_class, spec)

    raid_sim_req = build_raid_sim_request(character, config, presets_dir=presets_dir)
    replace_input, _ = build_replace_input(bosses, fast_mode=config.get("fastMode", True), character=character)
    skipped_ids = []

    with tempfile.TemporaryDirectory(prefix="simc_drop_") as td:
        in_path = os.path.join(td, "input.json")
        rep_path = os.path.join(td, "replace.json")
        out_path = os.path.join(td, "results.csv")

        with open(in_path, "w", encoding="utf-8") as f:
            json.dump(raid_sim_req, f)

        csv_text = ""
        # Retry stripping any non-gear/token/custom item IDs rejected by wowsimcli
        for _ in range(len(replace_input["Items"]) + 1):
            if not replace_input["Items"]:
                break
            with open(rep_path, "w", encoding="utf-8") as f:
                json.dump(replace_input, f)

            cmd = [
                exe_path,
                "bulk",
                "--infile", in_path,
                "--replacefile", rep_path,
                "--output", out_path,
                "--verbose",
            ]
            print(f"[Droptimizer] Running wowsimcli bulk ({len(replace_input['Items'])} equippable items for {player_class})...")
            proc = subprocess.run(cmd, capture_output=True, text=True)
            combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
            bad_ids = [int(x) for x in _UNKNOWN_ITEM_RE.findall(combined)]
            if bad_ids:
                bad_set = set(bad_ids)
                skipped_ids.extend(bad_ids)
                replace_input["Items"] = [it for it in replace_input["Items"] if it["id"] not in bad_set]
                print(f"[Droptimizer] Skipped unknown/non-gear item ID(s): {bad_ids}, retrying...")
                continue

            if "Failed: simulation failed:" in combined:
                raise RuntimeError(combined.strip())
            if proc.stdout:
                print(proc.stdout.strip())
            if proc.returncode != 0:
                raise RuntimeError(f"wowsimcli failed (code {proc.returncode}): {proc.stderr or proc.stdout}")

            with open(out_path, "r", encoding="utf-8", errors="replace") as f:
                csv_text = f.read()
            break

    gear_items = _normalize_gear_items(character.get("gear", {}).get("items"))
    mh_id = gear_items[14].get("id", 0) if len(gear_items) > 14 else 0
    parsed = parse_bulk_csv(csv_text, bosses, player_class=player_class, spec=spec, mainhand_id=mh_id)
    parsed["skippedIds"] = skipped_ids
    parsed["timestamp"] = request.get("timestamp", 0)
    parsed["raidKey"] = request.get("raidKey", "")
    parsed["raidLabel"] = request.get("raidLabel", "")
    parsed["characterName"] = character.get("name", "Player")
    parsed["class"] = player_class
    parsed["spec"] = character.get("spec", "")
    return parsed
