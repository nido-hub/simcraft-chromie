"""Local watcher daemon bridging WoW 3.3.5a SavedVariables to wowsimcli.exe."""

import argparse
import json
import os
import sys
import time
import webbrowser

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
WOW_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
BIN_DIR = os.path.join(SCRIPT_DIR, "bin")
PRESETS_DIR = os.path.join(SCRIPT_DIR, "presets")
REPORT_PATH = os.path.join(SCRIPT_DIR, "report.html")
CONFIG_PATH = os.path.join(SCRIPT_DIR, "config.json")

from report import generate_html_report
from sim_runner import ensure_wowsimcli, run_droptimizer
from sv_io import (
    find_saved_variables_files,
    read_saved_variables,
    write_droptimizer_results,
)


def load_config() -> dict:
    defaults = {
        "iterations": 1500,
        "duration": 180,
        "fastMode": True,
        "openBrowser": True,
        "pollInterval": 1.0,
    }
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                defaults.update(json.load(f))
        except Exception as e:
            print(f"[Droptimizer] Warning: failed to read config.json: {e}")
    return defaults


def _compact_results_for_wow(results: dict) -> dict:
    upgrades = [it for it in (results.get("items") or []) if (it.get("deltaDps") or 0) > 0]
    return {
        "timestamp": results.get("timestamp", 0),
        "raidKey": results.get("raidKey", ""),
        "raidLabel": results.get("raidLabel", ""),
        "characterName": results.get("characterName", ""),
        "spec": results.get("spec", ""),
        "baselineDps": results.get("baselineDps", 0.0),
        "topUpgrades": upgrades[:30],
    }


def process_saved_variables_file(
    sv_path: str,
    bin_dir: str = BIN_DIR,
    report_path: str = REPORT_PATH,
    config: dict = None,
    last_timestamps: dict = None,
) -> bool:
    config = config or load_config()
    try:
        db = read_saved_variables(sv_path)
    except Exception as e:
        print(f"[Droptimizer] Could not parse {sv_path}: {e}")
        return False

    global_tbl = db.get("global") if isinstance(db, dict) else None
    if not isinstance(global_tbl, dict):
        return False
    req = global_tbl.get("droptimizerRequest")
    if not isinstance(req, dict) or not req.get("timestamp"):
        return False

    ts = req["timestamp"]
    prev_res = global_tbl.get("droptimizerResults")
    already_done_ts = prev_res.get("timestamp") if isinstance(prev_res, dict) else None
    if last_timestamps is not None and last_timestamps.get(sv_path) == ts:
        return False
    if already_done_ts == ts:
        if last_timestamps is not None:
            last_timestamps[sv_path] = ts
        return False

    print(
        f"\n[Droptimizer] New request from {req.get('character', {}).get('name', '?')} "
        f"for {req.get('raidLabel', '?')} ({sv_path})"
    )
    results = run_droptimizer(req, bin_dir=bin_dir, config=config, presets_dir=PRESETS_DIR)
    generate_html_report(results, report_path)
    write_droptimizer_results(sv_path, _compact_results_for_wow(results))

    if last_timestamps is not None:
        last_timestamps[sv_path] = ts

    print(f"[Droptimizer] Done! Baseline: {results['baselineDps']:.1f} DPS | Report: {report_path}")
    if config.get("openBrowser", True):
        webbrowser.open("file:///" + os.path.abspath(report_path).replace("\\", "/"))
    return True


def main():
    parser = argparse.ArgumentParser(description="Local WoWSims WotLK Droptimizer watcher")
    parser.add_argument("--wow-root", default=WOW_ROOT, help="Path to WoW 3.3.5a folder")
    parser.add_argument("--once", action="store_true", help="Process pending requests once and exit")
    args = parser.parse_args()

    config = load_config()
    ensure_wowsimcli(BIN_DIR)

    print(f"[Droptimizer] Watching {args.wow_root}\\WTF\\Account\\*\\SavedVariables\\Simulationcraft.lua")
    print("[Droptimizer] En jeu : tape /simc drop -> choisis un raid -> Exporter -> /reload")
    print("[Droptimizer] Appuie sur Ctrl+C pour quitter.\n")

    last_timestamps = {}
    poll = float(config.get("pollInterval", 1.0))

    try:
        while True:
            for sv_path in find_saved_variables_files(args.wow_root):
                try:
                    process_saved_variables_file(
                        sv_path,
                        bin_dir=BIN_DIR,
                        report_path=REPORT_PATH,
                        config=config,
                        last_timestamps=last_timestamps,
                    )
                except Exception as e:
                    print(f"[Droptimizer] Error processing {sv_path}: {e}")
            if args.once:
                break
            time.sleep(poll)
    except KeyboardInterrupt:
        print("\n[Droptimizer] Stopped.")


if __name__ == "__main__":
    main()
