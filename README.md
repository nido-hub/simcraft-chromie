# SimulationCraft + Droptimizer Local (WoW 3.3.5a / ChromieCraft)

Backport de l'addon **SimulationCraft** pour **WoW WotLK 3.3.5a (`TOC 30300`)**, enrichi d'un **Droptimizer type Raidbots** qui s'appuie sur le vrai moteur de simulation Go **WoWSims WotLK (`wowsimcli.exe`)** en local.

## Fonctionnalités
- **Addon `Simulationcraft` 3.3.5a** :
  - `/simc` : export du profil au format SimulationCraft (spé, talents 3 arbres, glyphes, métiers, gemmes, sacs).
  - `/simc wse` : export JSON compatible **WoWSims / WoWLegacySims** (`Import -> Addon`).
  - `/simc drop` : fenêtre **Droptimizer** en jeu connectée aux tables de raids d'**AtlasLoot WotLK** (Naxxramas, OS/EoE, Ulduar 10/25 + HM, ToC/ToGC, Onyxia, ICC N/H, Ruby Sanctum).
- **Droptimizer local (`Tools/Droptimizer/`)** :
  - Télécharge automatiquement `wowsimcli.exe` (`wowsims/wotlk` v0.1.92) et l'APL officielle de ta spé au premier lancement.
  - Filtre les loots équipables par classe/spé (mêlée vs caster, armure, armes 2M Poigne du Titan, exclusion des objets déjà équipés).
  - Copie automatiquement l'enchantement du slot et auto-gemme selon le nombre exact de châsses (`GetItemStats`).
  - Génère un **rapport HTML sombre type Raidbots** par boss avec liens Wowhead WotLK et renvoie le classement directement dans le jeu après `/reload`.

## Prérequis
- **WoW 3.3.5a** (ChromieCraft ou autre serveur WotLK 3.3.5a).
- Addon **AtlasLoot** + **AtlasLoot_WrathoftheLichKing** installés dans `Interface\AddOns\`.
- **Python 3** (bibliothèque standard uniquement, aucune dépendance `pip` à installer).

## Installation
1. Télécharge l'archive de la release (`simcraft-chromie-v1.0.0.zip`) ou clone le dépôt.
2. Copie les deux dossiers à la racine de ton dossier WoW (`ChromieCraft_3.3.5a\`) :
   - `Interface\AddOns\Simulationcraft\` → dans `...\Interface\AddOns\Simulationcraft\`
   - `Tools\Droptimizer\` → dans `...\Tools\Droptimizer\`

## Comment démarrer le Droptimizer
1. Double-clique sur **`Tools\Droptimizer\start_droptimizer.bat`** (laisse la fenêtre ouverte à côté du jeu ; au 1er lancement il télécharge `wowsimcli.exe` une seule fois).
2. En jeu, tape **`/simc drop`** (ou clique sur le bouton **Droptimizer** dans `/simc`).
3. Choisis le raid voulu (ex. **Ulduar 25**), clique sur **Exporter pour Droptimizer**, puis sur **Reload UI** (`/reload`).
4. Le calcul se lance automatiquement en multithread et ouvre **`Tools\Droptimizer\report.html`** dans ton navigateur.
5. Fais un second **`/reload`** en jeu si tu veux aussi voir le classement directement dans la fenêtre `/simc drop`.

## Configuration (optionnelle)
- Chaman Amélioration : `enhancementMainHand` dans `Tools\Droptimizer\config.json` sélectionne `WindfuryWeapon` (par défaut) ou `FlametongueWeapon` (double Langue de feu). La main gauche utilise Langue de feu. Les deux rotations proviennent de [WoWSims WotLK v0.1.92](https://github.com/wowsims/wotlk/tree/v0.1.92/ui/enhancement_shaman/apls) et sont incluses ; un preset personnel reste prioritaire.
- `Tools\Droptimizer\config.json` : modifier `iterations` (défaut `1500`), `duration` (défaut `180` s), `fastMode`, `openBrowser`.
- `Tools\Droptimizer\presets\<classe>_<spe>.json` : déposer un `RaidSimRequest` exporté depuis WoWLegacySims pour utiliser des buffs/rotations personnalisés.
