"""Render the signed relative errors of the two fixed-point envelopes."""
import argparse
from math import atan2, cos, radians, sin
from pathlib import Path
from verify import OPT, REF, S, peak

OUTPUT = Path(__file__).resolve().parents[1] / "figures" / "error.svg"
GREEN, BLUE = "#00695d", "#526b9f"


def curve(lines):
    # Include every change of active line and its stationary direction.
    angles = {radians(k / 2) for k in range(91)}
    angles.update(atan2(b, a) for a, b in lines)
    angles.update(atan2(a - c, d - b) for (a, b), (c, d) in zip(lines, lines[1:]))
    for t in sorted(angles):
        error = max(a * cos(t) + b * sin(t) for a, b in lines) / S - 1
        yield 80 + 760 * t / radians(45), 248 - 24000 * error


def render():
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="880" height="468" viewBox="0 0 880 468" role="img" aria-labelledby="title desc">',
             '<title id="title">IQ magnitude error by input angle</title>',
             '<desc id="desc">Textbook and optimized Q7 curves. Dots identify the largest absolute errors. '
             'The shaded band spans the optimized error bound.</desc>',
             '<rect width="880" height="468" fill="white"/>',
             '<g font-family="DejaVu Sans, sans-serif" fill="#193046" font-size="15">',
             '<text x="80" y="31" font-size="21" font-weight="bold">Signed relative error by input angle</text>']
    margin = 24000 * peak(OPT)
    parts.append(f'<rect x="80" y="{248-margin:.2f}" width="760" height="{2*margin:.2f}" fill="#e4f5ef"/>')
    for k in range(-2, 3):
        y = 248 - k * 72
        color = "#8493a3" if not k else "#d4dee6"
        parts.append(f'<path d="M80 {y}H840" stroke="{color}"/>')
        parts.append(f'<text x="67" y="{y+5}" text-anchor="end">{k*0.3:g}%</text>')
    for k in range(7):
        x = 80 + 760 * k / 6
        parts.append(f'<text x="{x:.1f}" y="418" text-anchor="middle">{k*7.5:g}°</text>')
    parts.append('<text x="460" y="450" text-anchor="middle">Angle after sorting magnitudes, arctan(Y / X)</text>')
    for label, lines, color, start in [('Textbook', REF, BLUE, 80), ('Proposed', OPT, GREEN, 480)]:
        points = list(curve(lines))
        x, y = max(points, key=lambda p: abs(p[1] - 248))
        d = ' '.join(f'{u:.1f},{v:.1f}' for u, v in points)
        dash = ' stroke-dasharray="7 4"' if lines == REF else ''
        parts += [f'<path d="M{start} 64h40" stroke="{color}" stroke-width="3"{dash}/>',
                  f'<text x="{start+50}" y="69" fill="{color}" font-weight="bold">'
                  f'{label}   ·   peak {peak(lines):.6%}</text>',
                  f'<polyline points="{d}" stroke="{color}" stroke-width="3" fill="none"{dash}/>',
                  f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{color}" stroke="white" stroke-width="2"/>']
    return '\n'.join(parts + ['</g>', '</svg>', ''])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    svg = render()
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != svg:
            raise SystemExit("Regenerate the error figure with src/figure.py")
    else:
        OUTPUT.parent.mkdir(exist_ok=True)
        OUTPUT.write_text(svg, encoding="utf-8")
