"""Render the English comparison from the locked and retrospective summaries. Requires Pillow 10.1+."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "online" / "results"
INK = "#17334a"
MUTED = "#506678"
TEAL = "#007668"
RED = "#b43a20"


def plot():
    dynamic = json.loads((DATA / "dynamic.json").read_text(encoding="utf8"))
    prefix = json.loads((DATA / "prefix-final.json").read_text(encoding="utf8"))
    paired = json.loads((DATA / "paired-baselines.json").read_text(encoding="utf8"))
    canvas = Image.new("RGB", (1560, 1128), "white")
    draw = ImageDraw.Draw(canvas)

    def label(x, y, value, size=26, color=INK, anchor="lm"):
        font = ImageFont.load_default(size=size)
        draw.text((x, y), value, fill=color, font=font, anchor=anchor)

    def axis(top, bottom, lo, hi, ticks):
        def scale(value):
            return 460 + (value - lo) * 650 / (hi - lo)

        for v in ticks:
            x = scale(v)
            draw.line((x, top, x, bottom), "#94aab5" if v == 0 else "#dce5ea", 2)
            label(x, top - 26, str(v), 22, MUTED, "mm")
        return scale

    def row(y, title, stats, scale, factor, right, color):
        assert stats["n"] == 512
        lo, mid, hi = (stats[k] * factor for k in ("low", "mean", "high"))
        left, x, end = map(scale, (lo, mid, hi))
        label(44, y, title)
        draw.line((scale(0), y, x, y), color, 7)
        draw.ellipse((x - 9, y - 9, x + 9, y + 9), color)
        draw.line((left, y, end, y), INK, 3)
        for p in (left, end):
            draw.line((p, y - 8, p, y + 8), INK, 3)
        label(1200, y, f"{mid:.2f}", 27, color, "rm")
        label(1510, y, right, 26, color, "rm")

    label(44, 48, "A   Detection under periodic and random switching", 38)
    label(44, 98, "D    /    Last-window alarm rate (%)    /    Higher is better", 26, MUTED)
    label(1510, 131, "Alarms", 24, MUTED, "rm")
    scale = axis(158, 390, 0, 100, [0, 20, 40, 60, 80, 100])
    for i, (title, scenario, rule) in enumerate([
        ("Original certificate", "motion", "C4096"),
        ("General challenger", "motion", "agnostic"),
        ("TV bound, periodic switch", "motion", "tv"),
        ("TV bound, random switch", "random", "tv"),
    ]):
        rate = dynamic["rates"][scenario][rule]
        row(185 + 60 * i, title, rate, scale, 100, f"{rate['count']} / 512",
            TEAL if rule == "tv" else INK)

    draw.line((44, 422, 1510, 422), "#beced7", 2)
    label(44, 467, "B   Full-sequence gain and cumulative excess loss", 38)
    label(44, 517, "P    /    Mean gain over NLMS at step 0.35 (dB)    /    Higher is better", 26, MUTED)
    label(1510, 550, "Any losing prefix", 24, MUTED, "rm")
    scale = axis(577, 1049, -16, 21, [-15, -10, -5, 0, 5, 10, 15, 20])
    for i, (title, scenario, rule) in enumerate([
        ("Fixed, RLS", "ordinary", "rls"),
        ("Fixed, frozen center", "ordinary", "center"),
        ("Fixed, weaker constraint", "ordinary", "weak"),
        ("Fixed, proposed correction", "ordinary", "guard"),
        ("Fixed, midpoint", "ordinary", "mid"),
        ("Fixed, pointwise projection", "ordinary", "clip"),
        ("Jump, declared", "declared", "guard"),
        ("Same jump, undeclared", "surprise", "guard"),
    ]):
        key = "full." + scenario
        if rule == "mid":
            stats = paired["weak_midpoint"]["gain_db"]
            # Halving the weak displacement preserves the prefix constraint.
            assert paired["any_losing_prefix"]["weak"]["count"] == 0
            losses = 0
        elif scenario == "ordinary":
            stats = paired["gain_db"][rule]
            losses = paired["any_losing_prefix"][rule]["count"]
        else:
            stats = prefix["panel"][key][rule]
            losses = prefix["occurrence"][key][rule]["count"]
        color = RED if stats["mean"] < 0 else TEAL if rule == "guard" else INK
        row(604 + 60 * i, title, stats, scale, 1, f"{losses} / 512", color)
    label(44, 1090, "Whiskers show 95% intervals. Each panel uses 512 systems. A losing prefix has higher cumulative squared error.", 23, MUTED)
    return canvas


if __name__ == "__main__":
    target = ROOT / "figures" / "comparison.png"
    target.parent.mkdir(exist_ok=True)
    plot().save(target)
