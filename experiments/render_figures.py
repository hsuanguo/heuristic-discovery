"""Render published studies from local measurements, using only Python 3.10+."""
import argparse
from collections import defaultdict
from html import escape
import json
from math import log
from pathlib import Path
from statistics import mean
import subprocess
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
HPATCHES = ROOT / "homography/round2/results"
HIERARCHY = "eiv-pose-nestedTrue-balance0"
PROJECTIVE = "eiv-pose-nestedFalse-balance0"
INK, MUTED, GRID = "#142d44", "#4d657b", "#dce5ec"
TEAL, ORANGE, SLATE = "#00766b", "#b84818", "#627f98"


class Figure:
    """Fixed-width SVG with a solid background for both GitHub themes."""

    def __init__(self, height, title, subtitle):
        self.nodes = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" '
            f'viewBox="0 0 960 {height}" role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(subtitle)}</desc>',
            '<rect width="100%" height="100%" fill="white"/>',
            '<g font-family="Arial, Helvetica, sans-serif">',
        ]
        self.text(32, 42, title, 27, bold=True)
        self.text(32, 74, subtitle, 18, MUTED)

    def text(self, x, y, value, size=18, color=INK, anchor="start", bold=False):
        self.nodes.append(
            f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" fill="{color}" '
            f'font-size="{size}" font-weight="{700 if bold else 400}">{escape(str(value))}</text>')

    def line(self, x, y, x2, y2, color=GRID):
        self.nodes.append(f'<path d="M{x:.2f} {y:.2f} L{x2:.2f} {y2:.2f}" stroke="{color}"/>')

    def dot(self, x, y, color, radius=6):
        self.nodes.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius}" fill="{color}" '
                          'stroke="white" stroke-width="1.5"/>')

    def diamond(self, x, y):
        self.nodes.append(f'<path d="M{x:.2f} {y:.2f} m0 -8 l8 8 -8 8 -8 -8 Z" '
                          f'fill="{ORANGE}" stroke="white" stroke-width="1.5"/>')

    def svg(self):
        return "\n".join([*self.nodes, "</g></svg>", ""])


def location():
    data = ROOT / "robust-location/results"
    dev, holdout = [json.loads((data / name).read_bytes()) for name in ("dev.json", "holdout.json")]
    trials = dev["trials_per_regime"]
    if holdout["trials_per_regime"] != trials or (dev["split"], holdout["split"]) != ("dev", "holdout"):
        raise ValueError("Expected matching development and public holdout panels")
    plot = Figure(572, "Estimation error by outlier probability",
                  f"Mean squared error on a log scale  ·  Lower is better  ·  {trials} trials per regime and split")

    def x(mse):
        return 290 + 350 * log(mse / .02) / log(1.2 / .02)

    plot.text(32, 120, "Outliers", 17, MUTED, bold=True)
    plot.text(140, 120, "Estimator", 17, MUTED, bold=True)
    plot.dot(663, 114, TEAL, 7)
    plot.text(677, 120, "Development", 16, TEAL, bold=True)
    plot.diamond(804, 114)
    plot.text(818, 120, "Public holdout", 16, ORANGE, bold=True)
    for tick in (.02, .05, .1, .2, .5, 1):
        plot.line(x(tick), 133, x(tick), 520)
        plot.text(x(tick), 112, tick, 16, MUTED, "middle")
        plot.text(x(tick), 547, tick, 16, MUTED, "middle")
    methods = [("mean", "Mean"), ("clipped_mean", "Clipped mean"), ("median", "Median")]
    for i, (regime, rate) in enumerate([("clean", "0%"), ("mild", "5%"), ("contaminated", "20%")]):
        y = 133 + 129 * i
        plot.line(32, y, 928, y)
        plot.text(32, y + 72, rate, 24, bold=True)
        for j, (method, label) in enumerate(methods):
            cy = y + 28 + 36 * j
            a, b = (split["results"][regime][method] for split in (dev, holdout))
            plot.text(140, cy + 6, label, 17, bold=method == "clipped_mean")
            plot.line(x(a), cy - 6, x(b), cy + 6, SLATE)
            plot.dot(x(a), cy - 6, TEAL, 7)
            plot.diamond(x(b), cy + 6)
            plot.text(785, cy + 6, f"{a:.5f}", 18, TEAL, "end")
            plot.text(912, cy + 6, f"{b:.5f}", 18, ORANGE, "end")
    plot.line(32, 520, 928, 520)
    return plot.svg()


def tradeoff():
    scores = json.loads((HPATCHES / "summary.json").read_bytes())["results"]
    if len(scores) != 14 or any(s["all"]["pairs"] != 560 for s in scores.values()):
        raise ValueError("Expected 14 HPatches configurations with 560 pairs each")
    plot = Figure(520, "Accuracy and estimation time on HPatches",
                  "Fixed RootSIFT matches  ·  560 pairs per configuration  ·  Higher and farther left is better")

    def x(ms):
        return 85 + 835 * log(ms / .5) / log(200 / .5)

    def y(auc_percent):
        return 434 - 18 * (auc_percent - 58)

    plot.text(32, 110, "AUC@5 (%)", 16, MUTED, bold=True)
    for tick in (60, 63, 66, 69, 72, 75):
        plot.text(69, y(tick) + 6, tick, 17, MUTED, "end")
        plot.line(85, y(tick), 920, y(tick))
    for tick in (.5, 1, 2, 5, 10, 20, 50, 100, 200):
        plot.line(x(tick), 434, x(tick), 440, SLATE)
        plot.text(x(tick), 463, tick, 17, MUTED, "middle")
    plot.line(85, 434, 920, 434, SLATE)
    plot.text(503, 497, "Median time per pair (ms, log scale)", 18, INK, "middle")

    # Label offsets are for the archived configurations. Positions come from the data.
    labels = {
        HIERARCHY: ("EIV hierarchy", -19, -7),
        PROJECTIVE: ("Projective EIV", 19, -18),
        "PoseLib@8": ("PoseLib@8", 24, -61),
        "PoseLib@12": ("PoseLib@12", -35, 69),
        "PROSAC@8": ("PROSAC@8", -12, -36),
        "SupeRANSAC@5": ("SupeRANSAC@5", -17, -26),
        "R1-Graph-only": ("Round 1 graph", 16, 62),
        "DEGENSAC@5": ("DEGENSAC@5", 22, -20),
    }
    for name in sorted(scores, key=lambda n: n in labels):
        row = scores[name]["all"]
        cx, cy = x(row["median_ms"]), y(100 * row["auc@5"])
        color = {HIERARCHY: TEAL, PROJECTIVE: ORANGE}.get(name, INK)
        if name in labels:
            label, dx, dy = labels[name]
            anchor = "end" if dx < 0 and name != "PROSAC@8" else "start"
            plot.line(cx, cy, cx + dx, cy + dy + (7 if dy < 0 else -18), SLATE)
            plot.text(cx + dx, cy + dy, label, 17, color, anchor, color != INK)
        if name == PROJECTIVE:
            plot.diamond(cx, cy)
        else:
            plot.dot(cx, cy, SLATE if color == INK else color, 9 if name == HIERARCHY else 6)
    return plot.svg()


def ablation():
    with ZipFile(HPATCHES / "raw-results.zip") as archive:
        rows = json.loads(archive.read("combined_hpatches.json"))["rows"]
    scores = defaultdict(lambda: defaultdict(dict))
    for row in rows:
        if row["method"] in (HIERARCHY, PROJECTIVE):
            pairs = scores[row["scene"]][row["method"]]
            if row["pair"] in pairs:
                raise ValueError(f"Duplicate image pair in {row['scene']}")
            pairs[row["pair"]] = max(0, 1 - row["corner_error"] / 5)
    deltas = {}
    for scene, methods in scores.items():
        full, control = methods[HIERARCHY], methods[PROJECTIVE]
        if len(full) != 5 or full.keys() != control.keys():
            raise ValueError(f"Expected five matched image pairs in {scene}")
        deltas[scene] = 100 * (mean(full.values()) - mean(control.values()))

    plot = Figure(348, "How often did nested model selection help?",
                  "HPatches  ·  Each mark represents one sequence of five pairs  ·  Higher AUC@5 is better")
    plot.text(928, 114, "Mean change", 16, MUTED, "end", True)
    for i, (prefix, label, count) in enumerate([("i_", "Illumination", 57), ("v_", "Viewpoint", 55)]):
        changes = [d for scene, d in deltas.items() if scene.startswith(prefix)]
        if len(changes) != count:
            raise ValueError(f"Expected {count} {label.lower()} sequences")
        y = 144 + 108 * i
        plot.text(32, y, label, 21, bold=True)
        plot.text(928, y, f"{mean(changes):+.2f} pp".replace("-", "−"), 22, INK, "end", True)
        for j, (count, outcome, color) in enumerate([
            (sum(d > 0 for d in changes), "higher", TEAL),
            (changes.count(0), "tied", SLATE),
            (sum(d < 0 for d in changes), "lower", ORANGE),
        ]):
            plot.text(243 + 143 * j, y, f"{count} {outcome}", 18, color, bold=True)
        for j, delta in enumerate(sorted(changes, reverse=True)):
            color = TEAL if delta > 0 else ORANGE if delta < 0 else GRID
            plot.nodes.append(f'<rect x="{32 + j*15.75:.2f}" y="{y+15}" width="12.5" '
                              f'height="28" rx="2" fill="{color}"/>')
    plot.text(32, 330, "Change in percentage points (pp) relative to projective-only EIV.", 17, MUTED)
    return plot.svg()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    standalone = ("iq-magnitude", "two-tone-super-resolution-estimation")
    parser.add_argument("task", nargs="?", choices=("robust-location", "homography", *standalone),
                        help="Limit rendering to one study (default: all)")
    parser.add_argument("--check", action="store_true", help="Check saved charts without writing files")
    args = parser.parse_args()
    for path, draw in [("robust-location/figures/error.svg", location),
                       ("homography/figures/tradeoff.svg", tradeoff),
                       ("homography/figures/ablation.svg", ablation)]:
        if args.task and Path(path).parts[0] != args.task:
            continue
        target = ROOT / path
        svg = draw()
        if args.check:
            if not target.is_file() or target.read_text(encoding="utf-8") != svg:
                parser.error(f"Missing or stale {path}. Run python experiments/render_figures.py")
        else:
            target.parent.mkdir(exist_ok=True)
            target.write_text(svg, encoding="utf-8", newline="\n")
    for task in standalone:
        if args.task is None or args.task == task:
            command = [sys.executable, ROOT / task / "src/figure.py"]
            if args.check:
                command.append("--check")
            subprocess.run(command, check=True)


if __name__ == "__main__":
    main()
