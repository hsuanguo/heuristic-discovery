"""Plot the fixed-sample two-tone study from the archived joint intervals."""
import argparse
import csv
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
INK, MUTED, TEAL, WARM = "#102d42", "#4b6272", "#006858", "#a34516"
GRID = "#d9e3e8"


def render() -> str:
    with (ROOT / "sample-study/joint.csv").open(encoding="utf-8", newline="") as f:
        data = {(int(r["N"]), r["source"]): r for r in csv.DictReader(f)}
    scan = sorted(n for n, source in data if source == "scan")
    if scan != [*range(36, 58), 64]:
        raise ValueError("Expected the 23 fixed lengths in the original scan")
    close = [data[53, "verify"], data[54, "verify"], data[55, "scan"]]
    if [r["status"] for r in close] != ["below", "open", "pass"]:
        raise ValueError("Revisit the figure title and interpretation for these intervals")

    title = "55 samples clear the 99% target. At 54, the result is uncertain."
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="708" '
        'viewBox="0 0 1080 708" role="img" aria-labelledby="title desc">',
        f'<title id="title">{title}</title>',
        '<desc id="desc">Blind two-tone estimation on simulated records. The upper panel '
        'shows the original scan of 23 fixed lengths. The lower panel uses independent '
        'follow-ups at 53 and 54 samples and the scan at 55. The simultaneous confidence '
        'interval lies below 99% at 53, crosses 99% at 54 and lies above 99% at 55.</desc>',
        '<rect width="1080" height="708" fill="white"/>',
        '<g font-family="DejaVu Sans, Arial, sans-serif">',
    ]

    def text(x, y, label, size=18, color=INK, weight=400, anchor="start"):
        svg.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{color}" '
                   f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(label))}</text>')

    def line(x1, y1, x2, y2, color=GRID, width=1, dashed=False):
        dash = ' stroke-dasharray="6 5"' if dashed else ""
        svg.append(f'<path d="M{x1:.2f} {y1:.2f} L{x2:.2f} {y2:.2f}" '
                   f'stroke="{color}" stroke-width="{width}"{dash}/>')

    def dot(x, y, r, color):
        svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{color}" '
                   'stroke="white" stroke-width="1.5"/>')

    text(26, 41, title, 27, INK, 700)
    text(26, 76, "Blind DiskQ estimator   /   100 MHz sampling   /   200 kHz separation   /   Both errors below 100 kHz", 19, MUTED)
    text(26, 123, "Two-tone hit rate in the original scan", 22, INK, 700)
    text(1039, 123, "Fixed number of complex samples", 18, MUTED, 400, "end")

    def sx(n):
        return 89 + (n - 36) * 33.75

    def sy(p):
        return 153 + (100 - p) * 33

    for p in (94, 96, 98, 99, 100):
        target = p == 99
        line(sx(36), sy(p), sx(64), sy(p), WARM if target else GRID, 2 if target else 1, target)
        text(74, sy(p) + 6, f"{p}%", 17, WARM if target else MUTED, 700 if target else 400, "end")
    for n in [*range(36, 53, 2), 55, 57, 64]:
        text(sx(n), 381, n, 18, MUTED, 400, "middle")
    text(sx(60.5), 243, "58–63 samples", 17, MUTED, 400, "middle")
    text(sx(60.5), 268, "not tested", 17, MUTED, 400, "middle")
    # Do not interpolate across the untested gap from 57 to 64.
    points = {n: sy(100 * float(data[n, "scan"]["rate"])) for n in scan}
    for n in scan:
        if n - 1 in points:
            line(sx(n - 1), points[n - 1], sx(n), points[n], TEAL, 3)
    for n in scan:
        dot(sx(n), points[n], 5.4, TEAL)

    line(26, 402, 1054, 402)
    text(26, 439, "Near the target", 22, INK, 700)
    text(1054, 439, "Simultaneous confidence intervals with at least 95% coverage", 18, MUTED, 400, "end")

    def cx(p):
        return 542 + (p - 99) * 1730

    svg.append('<rect x="16" y="592" width="1048" height="50" fill="#e2f4f1"/>')
    for x, label in [(26, "Samples"), (116, "Hit rate"), (940, "Result")]:
        text(x, 480, label, 17, MUTED)
    text(854, 480, "Interval (%)", 17, MUTED, 400, "middle")
    for p in (98.9, 99, 99.1):
        target = p == 99
        line(cx(p), 491, cx(p), 642, WARM if target else GRID, 1.6 if target else 1, target)
        text(cx(p), 480, f"{p:.1f}%", 17, WARM if target else MUTED, 700 if target else 400, "middle")

    for i, (row, color, result) in enumerate(zip(close, (MUTED, WARM, TEAL), ("Below", "Uncertain", "Confirmed"))):
        y = 513 + 52 * i
        lo, rate, hi = (100 * float(row[k]) for k in ("lo", "rate", "hi"))
        text(26, y + 7, row["N"], 21, color, 700)
        text(116, y + 7, f"{rate:.4f}%", 19, color, 700)
        line(cx(lo), y, cx(hi), y, color, 3)
        for x in (cx(lo), cx(hi)):
            line(x, y - 9, x, y + 9, color, 2)
        dot(cx(rate), y, 6.5, color)
        text(854, y + 6, f"{lo:.4f}–{hi:.4f}", 16, color, 400, "middle")
        text(940, y + 6, result, 18, color, 700)
    text(26, 681, "The close-up uses independent follow-ups at 53 and 54 samples and the original scan at 55.", 18, MUTED)
    return "\n".join([*svg, "</g></svg>", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if the stored figure is out of date.")
    args = parser.parse_args()
    target = ROOT / "figures/sample-counts.svg"
    if args.check:
        if not target.is_file() or target.read_text(encoding="utf-8") != render():
            raise SystemExit("Regenerate the sample-count figure")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(), encoding="utf-8")


if __name__ == "__main__":
    main()
