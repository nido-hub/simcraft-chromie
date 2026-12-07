"""Generates a Raidbots-style dark HTML Droptimizer report."""

import html
import os


def _bar_width(delta: float, max_delta: float) -> float:
    if max_delta <= 0 or delta <= 0:
        return 0.0
    return min(100.0, max(4.0, (delta / max_delta) * 100.0))


def generate_html_report(results: dict, output_path: str) -> str:
    raid_label = html.escape(str(results.get("raidLabel") or "Raid"))
    char_name = html.escape(str(results.get("characterName") or "Player"))
    spec = html.escape(str(results.get("spec") or ""))
    cls = html.escape(str(results.get("class") or ""))
    baseline = float(results.get("baselineDps") or 0.0)
    items = results.get("items") or []
    by_boss = results.get("byBoss") or []

    upgrades = [it for it in items if (it.get("deltaDps") or 0) > 0]
    max_delta = max((it["deltaDps"] for it in upgrades), default=1.0)

    def render_row(it: dict, show_boss: bool = False) -> str:
        name = html.escape(str(it.get("itemName") or ""))
        iid = int(it.get("itemId") or 0)
        slot = html.escape(str(it.get("slot") or ""))
        boss = html.escape(str(it.get("boss") or ""))
        delta = float(it.get("deltaDps") or 0.0)
        pct = float(it.get("deltaPct") or 0.0)
        dps = float(it.get("dps") or 0.0)
        sign = "+" if delta >= 0 else ""
        css = "pos" if delta > 0 else "neg"
        width = _bar_width(delta, max_delta)
        link = (
            f'<a href="https://www.wowhead.com/wotlk/item={iid}" target="_blank">{name}</a>'
            if iid > 0
            else name
        )
        boss_col = f'<td class="muted">{boss}</td>' if show_boss else ""
        return (
            f"<tr>"
            f"<td>{link}</td>"
            f'<td class="muted">{slot}</td>'
            f"{boss_col}"
            f'<td class="bar-cell"><div class="bar {css}" style="width:{width:.1f}%"></div></td>'
            f'<td class="num {css}">{sign}{delta:.1f} DPS</td>'
            f'<td class="num {css}">{sign}{pct:.2f}%</td>'
            f'<td class="num muted">{dps:.1f}</td>'
            f"</tr>"
        )

    top_rows = "\n".join(render_row(it, show_boss=True) for it in upgrades[:20])
    if not top_rows:
        top_rows = '<tr><td colspan="7" class="muted">Aucune upgrade DPS trouvee dans ce raid.</td></tr>'

    boss_sections = []
    for boss in by_boss:
        bname = html.escape(str(boss.get("name") or "Unknown"))
        bitems = boss.get("items") or []
        best = max((it.get("deltaDps", 0) for it in bitems), default=0)
        badge = f'<span class="badge pos">+{best:.1f} DPS</span>' if best > 0 else '<span class="badge muted">0 upgrade</span>'
        rows = "\n".join(render_row(it, show_boss=False) for it in bitems)
        boss_sections.append(
            f"""
            <section class="boss">
              <h2>{bname} {badge}</h2>
              <table>
                <thead><tr><th>Item</th><th>Slot</th><th>Gain</th><th class="num">Delta DPS</th><th class="num">%</th><th class="num">Total</th></tr></thead>
                <tbody>{rows}</tbody>
              </table>
            </section>
            """
        )

    doc = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>Droptimizer — {raid_label} ({char_name})</title>
<style>
  body {{ background:#111318; color:#e6e9ef; font-family:Segoe UI,Arial,sans-serif; margin:0; padding:24px; }}
  .wrap {{ max-width:1050px; margin:0 auto; }}
  header {{ display:flex; justify-content:space-between; align-items:baseline; border-bottom:1px solid #2b303b; padding-bottom:12px; margin-bottom:24px; }}
  h1 {{ margin:0; font-size:24px; color:#f4c542; }}
  .meta {{ color:#9aa4b2; font-size:14px; }}
  .baseline {{ font-size:18px; color:#69db7c; font-weight:600; }}
  section {{ background:#181c24; border:1px solid #252b36; border-radius:8px; padding:16px; margin-bottom:18px; }}
  h2 {{ margin:0 0 12px 0; font-size:17px; display:flex; justify-content:space-between; align-items:center; }}
  table {{ width:100%; border-collapse:collapse; font-size:14px; }}
  th, td {{ padding:6px 8px; text-align:left; border-bottom:1px solid #232833; }}
  th {{ color:#8b95a5; font-weight:600; font-size:12px; text-transform:uppercase; }}
  a {{ color:#a335ee; text-decoration:none; font-weight:600; }}
  a:hover {{ text-decoration:underline; }}
  .num {{ text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap; }}
  .muted {{ color:#8b95a5; }}
  .pos {{ color:#4ade80; }}
  .neg {{ color:#f87171; }}
  .bar-cell {{ width:180px; }}
  .bar {{ height:10px; border-radius:4px; }}
  .bar.pos {{ background:linear-gradient(90deg,#16a34a,#4ade80); }}
  .bar.neg {{ background:#4b2328; }}
  .badge {{ font-size:12px; padding:2px 8px; border-radius:12px; background:#232833; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>Droptimizer — {raid_label}</h1>
      <div class="meta">{char_name} • {cls} ({spec}) • Moteur WoWSims WotLK</div>
    </div>
    <div class="baseline">Baseline : {baseline:.1f} DPS</div>
  </header>

  <section>
    <h2>Top Upgrades du Raid</h2>
    <table>
      <thead><tr><th>Item</th><th>Slot</th><th>Boss</th><th>Gain</th><th class="num">Delta DPS</th><th class="num">%</th><th class="num">Total</th></tr></thead>
      <tbody>{top_rows}</tbody>
    </table>
  </section>

  {''.join(boss_sections)}
</div>
</body>
</html>
"""
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(doc)
    return output_path
