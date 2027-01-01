"""Render the score comparison from published measurements with the standard library."""
import argparse
import csv
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
INK, MUTED, TEAL, WARM = "#102d42", "#4b6272", "#006858", "#a34516"
METHODS = [
    ("UE", "Classical"), ("GridML", "Classical"), ("CML", "Classical"),
    ("Vote", "Ours, prior"), ("Analytic", "Ours, prior"),
    ("Original", "Ours, 3:2:1"), ("EqualAB", "Ours, variant"), ("Primary", "Ours, 9:8:4")
]


def render():
    with (ROOT / "results/scores.csv").open() as f:
        scores = {r["method"]: r for r in csv.DictReader(f) if r["tol"] == "0.5"}
    svg = [
        '<svg width="1080" height="588" viewBox="0 0 1080 588" xmlns="http://www.w3.org/2000/svg">',
        '<title>Two-tone hit rates on the 320,000-record evaluation</title>',
        '<desc>The proposed rule clears the point targets on B and C. Only B clears '
        'the simultaneous lower limit. Eight rules are shown with separate scales.</desc>',
        '<rect width="1080" height="588" fill="white"/>',
        '<g font-family="DejaVu Sans, Arial, sans-serif">',
    ]

    def text(x, y, s, size=16, color=INK, weight=400, anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                   f'font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>')

    text(24, 39, "How often did both tones land within half their separation?", 26, INK, 700)
    text(24, 70, "Hit rate (%)   /   Higher is better   /   Each column has its own scale", 17, MUTED)
    svg.append('<rect x="12" y="481" width="1056" height="45" fill="#e2f4f1"/>')
    for y in (157, 295, 387, 479):
        svg.append(f'<path d="M20 {y} H1060" stroke="#cedadc"/>')
    text(24, 143, "Method", 16, MUTED)
    text(148, 143, "Role", 16, MUTED)
    for j, (name, role) in enumerate(METHODS):
        y = 187 + 46*j
        text(24, y, name, 18, TEAL if name == "Primary" else INK, 700 if name == "Primary" else 400)
        text(148, y, role, 15, TEAL if name == "Primary" else MUTED)

    for i, (key, name, lo, hi, goal) in enumerate([
        ("A", "A · Wider", 68, 88, 84),
        ("B", "B · Narrow", 0, 40, 35),
        ("C", "C · All gaps", 42, 64, 61)
    ]):
        x = 264 + 267*i

        def pos(rate):
            return round(x + 160 * (rate-lo) / (hi-lo), 2)

        text(x, 112, name, 18, INK, 700)
        text(x+243, 112, f"≥{goal}%", 16, WARM, 700, "end")
        text(x, 143, str(lo), 14, MUTED, 400, "middle")
        text(x+160, 143, str(hi), 14, MUTED, 400, "middle")
        for j, (method, _) in enumerate(METHODS):
            y = 181 + 46*j
            rate = 100*float(scores[method][key])
            color = TEAL if method == "Primary" else MUTED
            svg.append(f'<path d="M{x} {y} h160" stroke="#d7e0e4" stroke-width="2"/>')
            svg.append(f'<circle cx="{pos(rate)}" cy="{y}" r="6" fill="{color}"/>')
            text(x+243, y+6, f"{rate:.3f}", 17, color, 700 if method == "Primary" else 400, "end")
        svg.append(f'<path d="M{pos(goal)} 157 V526" stroke="{WARM}" stroke-width="2" stroke-dasharray="5 5"/>')
    text(24, 562, "Dashed lines mark the targets. Only B clears its target after accounting for uncertainty.", 17, MUTED)
    return "\n".join(svg + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    from plot_budget import main as budget_main
    from plot_resolution import update as update_resolution
    budget_main()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    update_resolution(args.check)
    target = ROOT / "figures/hit-rates.svg"
    if args.check:
        if target.read_text(encoding="utf-8") != render():
            raise SystemExit("Regenerate the two-tone figure")
    else:
        target.write_text(render(), encoding="utf-8")
