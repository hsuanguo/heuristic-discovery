"""Rebuild the English technical brief and its vector figures from archived results."""
import gzip
import json
from pathlib import Path

import reportlab
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output/pdf/adaptive-filter-output-correction-en.pdf"
TITLE = "Causal output correction for adaptive filters with a cumulative squared-error guarantee"
W, H = A4
L, R = 43, W - 43
B = R - L
INK, TEAL, BLUE = "#152F42", "#006E64", "#305F9A"
MUTED, GRID, PALE = "#4F6575", "#CDDADF", "#EFF4F6"
RED, MINT, ROSE = "#A83D25", "#E6F4F0", "#FCEDE7"
FONT = Path(reportlab.__file__).parent / "fonts"
for face, name in (("reg", "Vera.ttf"), ("bold", "VeraBd.ttf")):
    pdfmetrics.registerFont(TTFont(face, str(FONT / name)))


def read(name):
    return json.loads((ROOT / "results" / (name + ".json")).read_bytes())


p = read("prefix-final")
d = read("dynamic")
paired = read("paired-baselines")
tv = read("accounting")["TV"]
voice = read("voice.accounting")["cases"]
timing = read("timing")
ordinary = p["panel"]["full.ordinary"]


def put(x, y, s, size=10, color=INK, bold=False, align="left", room=None):
    face = "bold" if bold else "reg"
    s = str(s)
    width = pdfmetrics.stringWidth(s, face, size)
    x -= width * {"left": 0, "center": .5, "right": 1}[align]
    if x < L - 1 or x + width > R + 1 or (room is not None and width > room + .1):
        raise ValueError((page, y, s, width, room))
    if any(ord(ch) not in pdfmetrics.getFont(face).face.charWidths for ch in s):
        raise ValueError(f"Missing glyph on page {page}: {s}")
    c.setFont(face, size)
    c.setFillColor(HexColor(color))
    c.drawString(x, H - y, s)
    return width


def line(x, y, x2, y2, color=GRID, thickness=.6):
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(thickness)
    c.line(x, H - y, x2, H - y2)


def rect(x, y, w, h, color):
    c.setFillColor(HexColor(color))
    c.rect(x, H - y - h, w, h, fill=1, stroke=0)


def dot(x, y, color, radius=2.5):
    c.setFillColor(HexColor(color))
    c.circle(x, H - y, radius, fill=1, stroke=0)


def para(y, text, bottom, size=10.4, color=INK, lead=15.5, x=L, width=B, bold=False):
    rows = simpleSplit(text, "bold" if bold else "reg", size, width)
    last = y + (len(rows) - 1) * lead
    if last > bottom:
        raise ValueError((page, y, last, bottom, text[:50]))
    for i, s in enumerate(rows):
        put(x, y + i * lead, s, size, color, bold, room=width)


def box(y, h, text, warn=False):
    color = RED if warn else TEAL
    rect(L, y, B, h, ROSE if warn else MINT)
    rect(L, y, 3, h, color)
    rows = simpleSplit(text, "bold", 10, B - 25)
    first = y + (h - (len(rows) - 1) * 14) / 2 + 3.5
    para(first, text, y + h - 8, 10, color, 14, L + 13, B - 25, True)


def section(y, title):
    put(L, y, title, 14, INK, True)


def note(y, text, bottom=772):
    para(y, text, bottom, 9, MUTED, 13.5)


def start(n, topic, title, subtitle=None):
    global page
    page = n
    if page > 1:
        c.showPage()
    c.bookmarkPage(f"p{n}")
    c.addOutlineEntry(topic, f"p{n}")
    rect(L, 29, 13, 9, TEAL)
    put(L + 21, 37, "ADAPTIVE FILTERING     /     TECHNICAL REPORT", 8.4, MUTED, True)
    put(R, 37, topic.upper(), 8.4, TEAL, True, "right")
    line(L, 52, R, 52, INK, .85)
    line(L, 791, R, 791)
    put(L, 811, "1 January 2027     /     Heuristic Discovery     /     English edition", 8.4, MUTED)
    put(R, 811, f"{n:02d}   /   10", 9, INK, True, "right")
    if title:
        put(L, 94, title, 21, INK, True)
        para(119, subtitle, 135, 10, MUTED, 14.5)


def table(top, headings, rows, widths, rh=27, size=9.2, left=(0,), highlight=None):
    assert abs(sum(widths) - B) < .1
    for i, row in enumerate([headings] + rows):
        assert len(row) == len(widths)
        y = top + i * rh
        key = i > 0 and i - 1 == highlight
        if not i or key:
            rect(L, y, B, rh, MINT if key else PALE)
        x = L
        for j, (value, span) in enumerate(zip(row, widths)):
            pos = x + 6 if j in left else x + span - 6
            put(pos, y + rh / 2 + 3, value, size if i else size - .4,
                TEAL if key else (INK if i else MUTED), key or not i,
                "left" if j in left else "right", span - 11)
            x += span
        line(L, y + rh, R, y + rh)


def interval(stat, scale=1, digits=2):
    return f"[{scale*stat['low']:.{digits}f}, {scale*stat['high']:.{digits}f}]"


def comparison(key):
    if key == "mid":
        mid = paired["weak_midpoint"]
        assert paired["any_losing_prefix"]["weak"]["count"] == 0
        return mid["gain_db"], mid["mean_group_rms"], 0, 0
    return (paired["gain_db"][key], paired["mean_group_rms"][key],
            paired["any_losing_prefix"][key]["count"],
            paired["prefix_details"][key]["any_energy_shortfall"])


def summary():
    start(1, "Summary", None)
    put(L, 93, "Causal output correction for adaptive filters", 20.3, INK, True)
    put(L, 121, "with a cumulative squared-error guarantee", 20.3, INK, True)
    para(153, "We correct an adaptive filter’s output before observing the target, leaving the learning rule unchanged. A calibrated set of finite impulse responses (FIRs) limits each correction. If the set contains the initial channel and the drift and modeling error stay within bounds, the cumulative reduction in squared error covers the energy of all corrections after every sample. The same test gives a lower bound on the original filter’s error.", 229)
    section(258, "Fixed-channel comparison")
    para(281, "All 512 synthetic systems used 8,192 calibration and 2,048 test samples. Gain is relative to normalized least mean squares (NLMS) with step 0.35. Across systems, its root mean squared error (RMS) averaged 0.08536. Lower RMS and higher gain are better.", 318, 9.8, MUTED, 14)
    rows = []
    for k, label in [("rls", "Recursive least squares (RLS)"), ("weak", "Weaker constraint"),
                     ("guard", "Proposed correction"), ("mid", "Midpoint of weak rule and NLMS"),
                     ("clip", "Pointwise projection")]:
        stat, rms, losses, missed = comparison(k)
        n = 3 if k == "mid" else 2
        rows.append([label, f"{rms:.5f}", f"{stat['mean']:.{n}f}  {interval(stat, digits=n)}",
                     losses, missed])
    table(333, ["Method", "Mean RMS", "Gain in dB [95% interval]", "G < 0", "G < E"],
          rows, [167, 71, 154, 59, B - 451], 25.5, 9.1, highlight=2)
    note(505, "The last columns count systems where cumulative savings G fell below zero or below correction energy E at least once. We check every prefix, from the first sample alone to the full sequence of 2,048 samples.", 537)
    section(570, "The choice depends on the error constraint")
    para(595, "RLS had the lowest full-sequence error of the methods tested. It beat the proposed rule in all 512 systems by a mean of 3.23 dB [3.17, 3.30]. The weaker rule requires only G ≥ 0 and gained 2.71 dB over the proposed rule. With G ≥ E required, the proposed rule gained 10.61 dB over the midpoint and 14.41 dB over pointwise projection.", 658)
    box(676, 57, "Underestimating drift can reverse the gain. With a channel jump of 0.50 and a declared limit of zero, the proposed rule lost 14.13 dB on average. All 512 systems had higher full-sequence error than NLMS.", True)
    note(753, "Independently Tested. NLMS and pointwise projection were the planned controls. The common-reference ranking, midpoint and extra prefix diagnostics are retrospective analyses of the same systems.")


def curves(x, y, title, traces, xticks, yticks, xlabel, ymin=None, markers=False):
    """One of two aligned panels. Each trace is (label, color, xy pairs)."""
    put(x, y, title, 10.3, INK, True)
    left, right, top, bottom = x + 27, x + 232, y + 44, y + 155
    lo = min(yticks) if ymin is None else ymin

    def fx(t):
        return left + (right - left) * (t - xticks[0]) / (xticks[-1] - xticks[0])

    def fy(v):
        return bottom - (bottom - top) * (v - lo) / (max(yticks) - lo)

    for v in yticks:
        line(left, fy(v), right, fy(v), GRID if v else "#93A9B3")
        put(left - 5, fy(v) + 2.6, f"{v:g}", 7.6, MUTED, align="right")
    for t in xticks:
        put(fx(t), bottom + 15, t, 7.8, MUTED, align="center")
    put((left + right) / 2, bottom + 31, xlabel, 8.3, MUTED, align="center")
    key_x = x
    for label, color, points in traces:
        line(key_x, y + 19, key_x + 12, y + 19, color, 2)
        key_x += 31 + put(key_x + 16, y + 22, label, 8.1, color)
        path = c.beginPath()
        for i, (t, v) in enumerate(points):
            xp, yp = fx(t), fy(v)
            assert top - .01 <= yp <= bottom + .01
            (path.lineTo if i else path.moveTo)(xp, H - yp)
            if markers or i == len(points) - 1:
                dot(xp, yp, color, 2.6 if markers else 1.9)
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(1.45)
        c.drawPath(path, stroke=1, fill=0)


def geometry():
    start(2, "Identifiability", "Detection and correction can diverge",
          "A positive lower bound on error can coexist with zero guaranteed improvement, even when the entire observation window is available.")
    para(168, "Let S be the set of clean responses compatible with the available information. The smallest possible error norm is the distance from baseline b to S. The largest guaranteed reduction in squared error is the squared distance to the closed convex hull of S. Projection onto that hull attains the bound because a difference of squared losses is affine in the clean response.", 233)
    section(269, "A three-sample counterexample")
    para(292, "Use unit input, one unknown tap, at most one switch and total variation at most 2. Arbitrary additive noise can make responses A and B yield identical observations.", 325, 10, MUTED)
    curves(L, 354, "Two responses and their midpoint",
           [(label, col, list(enumerate(seq, 1))) for label, col, seq in
            [("A", TEAL, (0, 2, 2)), ("B", BLUE, (0, 0, -2)), ("Baseline", INK, (0, 1, 0))]],
           [1, 2, 3], [-2, -1, 0, 1, 2], "Sample", markers=True)
    curves(L + 261, 354, "Squared-error savings",
           [(label, col, [(t / 100, sign * 4 * t / 100 - (t / 100)**2) for t in range(-100, 101)])
            for label, col, sign in [("Under A", TEAL, 1), ("Under B", BLUE, -1)]],
           [-1, 0, 1], [-4, -2, 0, 2, 4], "Change to the third output", ymin=-5)
    para(576, "An adjacent pair must have equal values. Fitting that pair to 0 and 1 costs at least 1/2 in squared error, so the RMS error is at least 1/√6. Yet the baseline is the midpoint of A and B. For any output z, the average saving over the two responses is -||z - b||². Every nonzero correction therefore hurts at least one of them.", 630)
    section(665, "Earliest separation and required lookahead")
    para(690, "With m free initial taps, full column rank, a positive variation budget and at most K switches (K ≥ 1), distances to S and to its hull agree through m + K rows. Separation is possible at m + K + 1 rows. For whole-block protection, minimum lookahead equals the length of the shortest contiguous segment outside its local convex hull minus one. Protecting every prefix also requires the first edit to start outside the current feasible interval.", 773, 10.1, lead=15)


def causal():
    start(3, "Causal method", "A decision before each noisy observation",
          "The filter issues its prediction before receiving the noisy target. Its own prediction error drives learning, even when the delivered value changes.")
    para(166, "The correction moves the prediction toward the calibrated center. It first tests the full step, then uses up to 14 bisections to find a feasible shorter step. If none is available, the prediction stays unchanged.", 206)
    box(228, 55, "Accept a step only if cumulative savings G cover correction energy E for every admissible channel. Equivalently, doubling all displacements would still leave cumulative error no higher than the baseline's.")
    with gzip.open(ROOT / "results/prefix-final.jsonl.gz") as stream:
        path = json.loads(next(stream))["full"]["ordinary"]["path"]
    path = [v for v in path if v[0] >= 16]
    assert [v[0] for v in path] == list(range(16, 2049, 16))

    def series(i):
        return [(v[0], v[i]) for v in path]

    ticks = [0, 512, 1024, 1536, 2048]
    curves(L, 317, "Running RMS error",
           [("Baseline", INK, series(1)), ("Lower bound", TEAL, series(4)),
            ("Corrected", BLUE, series(2))], ticks, [0, .03, .06, .09, .12, .15], "Samples delivered")
    curves(L + 261, 317, "Cumulative squared-error savings",
           [("Realized", INK, series(5)), ("Lower bound", TEAL, series(6))],
           ticks, [0, 4, 8, 12, 16], "Samples delivered")
    note(532, f"First prespecified fixed channel, sampled every 16 steps. At sample 2,048 the saving was {path[-1][5]:.2f} and its lower bound was {path[-1][6]:.2f}. A single sample or a segment with a different starting point can still have higher error.", 562)
    section(597, "Two bounds from the same calculation")
    para(618, "Through sample t, let X be the input matrix, z the delivered outputs and u the changes from baseline. Use initial taps c + Av with ||v|| ≤ 1. Set E = ||u||², H = u' (Xc - z) and p = X'u, where a prime denotes transpose. Let B bound the largest norm of any suffix sum of input rows weighted by u. With tap variation at most V and modeling error norm at most D, use the following test.", 682, 10, lead=14.5)
    put(L, 710, "C = ||A'p|| + VB + D√E.     If H ≥ C, then G ≥ E + 2(H - C) ≥ E.", 11.5, TEAL, True)
    para(738, "For positive E the baseline RMS is at least (E + H - C) / √(t × E). With no change, use zero as the lower bound. Both statements hold simultaneously over prefixes.", 773, 10.1)


def grid(x, x2, top, bottom, ticks):
    def scale(a):
        return x + (x2 - x) * (a - ticks[0]) / (ticks[-1] - ticks[0])

    for t in ticks:
        line(scale(t), top, scale(t), bottom, GRID if t else "#89A2B0")
        put(scale(t), top - 9, t, 7.6, MUTED, align="center")
    return scale


def mark(scale, y, stat, color, multiple=1):
    lo, mean, hi = (scale(stat[k] * multiple) for k in ("low", "mean", "high"))
    line(scale(0), y, mean, y, color, 3.5)
    dot(mean, y, color, 3.6)
    line(lo, y, hi, y, INK, .9)
    for x in (lo, hi):
        line(x, y - 3, x, y + 3, INK, .85)


def heading(y, first, *columns):
    put(L, y, first, 8.4, MUTED, True)
    for x, name in columns:
        put(x, y, name, 8.4, MUTED, True, "right")


def fixed():
    start(4, "Comparative results", "Nine alternatives on fixed channels",
          "Each 32-tap system used the same starting estimate for all methods. Independent first-order autoregressive reference and noise had standard deviations of 1 and 0.15.")
    section(176, "Mean gain relative to NLMS at step 0.35")
    heading(214, "Output method", (381, "dB"), (494, "95% interval"), (R, "Excess"))
    scale = grid(194, 340, 223, 473, [0, 5, 10, 15, 20])
    methods = [("rls", "RLS, no forgetting"), ("center", "Fixed calibration center"),
               ("weak", "Weaker constraint"), ("guard", "Proposed correction"),
               ("nlms002", "NLMS, step 0.02"), ("mix", "History-weighted mix"),
               ("mid", "Midpoint of weak rule"), ("cap", "Proposed, cap 0.05"),
               ("clip", "Pointwise projection")]
    for i, (key, name) in enumerate(methods):
        stat, _, losses, _ = comparison(key)
        y = 238 + i * 27.5
        main = key == "guard"
        color = TEAL if main else BLUE if key == "rls" else MUTED
        put(L, y + 3, name, 9.2, TEAL if main else INK, main, room=147)
        mark(scale, y, stat, color)
        put(381, y + 3, f"{stat['mean']:.2f}", 9.1, color, True, "right")
        put(494, y + 3, interval(stat, digits=3 if key == "mid" else 2), 8.8, MUTED, align="right")
        put(R, y + 3, losses, 9.2, RED if losses else INK, True, "right")
    note(495, "Excess counts systems with any prefix exceeding baseline cumulative squared error by more than 1e-8. Each system contributes one log MSE ratio. Intervals use 10,000 paired system resamples.", 521)
    section(551, "Full-sequence error and early losses")
    para(574, "RLS led by 3.23 dB over the proposed rule. Its 47 losing prefixes across 39 systems all ended by sample 4. The median peak excess among those systems was 0.00000264 and the maximum was 0.00004321. At a tolerance of 0.0001, the count for RLS would also be zero.", 625, 10.1)
    section(653, "The cost of the stronger requirement")
    para(675, "The weak rule fell short of G ≥ E in 511 systems, including 503 at the endpoint. Halving its changes guarantees G ≥ E and yields 5.96 dB. The proposed rule gained 10.61 dB [10.55, 10.68] more. Its RMS lower bound averaged 95.34% of the true baseline RMS across systems.", 722, 10.1, lead=14.5)
    box(735, 45, "The rule changed 99.52% of outputs. Error rose on 6.38% of samples. Use pointwise projection if every individual sample must be protected.")


def drift():
    start(5, "Model sensitivity", "Performance under channel drift",
          "Each row measures the incremental benefit of correcting its own baseline. These gains cannot rank the uncorrected learners against one another.")
    section(174, "Mean improvement over the corresponding baseline")
    heading(213, "Condition", (419, "Rule"), (483, "Cap 0.05"), (R, "Center"))
    scale = grid(200, 367, 222, 468, list(range(-15, 26, 5)))
    conditions = [("ordinary", "NLMS, step 0.35"), ("lowRate", "NLMS, step 0.02"),
                  ("rls", "RLS, no forgetting"), ("quiet", "Low noise"),
                  ("coupled", "Post-calibration crosstalk"), ("small", "Jump 0.06, declared"),
                  ("varying", "Gradual drift, declared"), ("declared", "Jump 0.50, declared"),
                  ("surprise", "Jump 0.50, undeclared")]
    for i, (k, name) in enumerate(conditions):
        stats = p["panel"]["full." + k]
        y = 237 + i * 27
        put(L, y + 3, name, 9.1, RED if k == "surprise" else INK, i in (0, 8), room=150)
        for x, method in ((419, "guard"), (483, "cap"), (R, "center")):
            value = stats[method]["mean"]
            color = TEAL if value >= .005 else RED if value <= -.005 else MUTED
            if method == "guard":
                mark(scale, y, stats[method], color)
            put(x, y + 3, f"{value:+.2f}" if abs(value) >= .005 else "0.00",
                9.1, color, method == "guard", "right")
    note(491, "Each condition uses 512 systems. All gains are in dB. Whiskers show 95% bootstrap intervals for the proposed rule. The other columns show the displacement-capped version and the fixed calibration center.", 526)
    section(553, "A paired test of the declared drift limit")
    para(577, "The final two rows use identical signals, disturbances and channels. Declaring the true jump size of 0.50 led the rule to keep the baseline in every system. When the declared limit was zero, all 512 systems triggered alarms and all had higher final error. The mean loss was 14.13 dB [14.06, 14.21]. Capping the displacement reduced this observed loss to 1.51 dB.", 641, 10.1)
    box(654, 57, "Capping each change at 0.05 limits the increase in RMS error to 0.05 on any interval, even if the model fails. When baseline error is small, the relative loss in decibels can still be large.", True)
    para(740, "With low noise the fixed center lost 10.68 dB. Correcting small-step NLMS added only 0.16 dB. RLS itself led on page 4, while correcting RLS added 0.00 dB here.", 774, 10, MUTED)


def calibration():
    start(6, "Calibration", "A shared confidence set for all prefixes",
          "A single calibration event supports the later comparisons. Its failure probability is at most 5% under the stated assumptions.")
    section(175, "1   Assumptions during calibration")
    para(201, "The reference is a stationary, zero-mean Gaussian AR(1) process with unknown correlation and innovation variance. The entire disturbance sequence must be independent of the reference. It may be temporally correlated or deterministic. The physical FIR coefficients must remain constant throughout calibration.", 256)
    para(280, "A mixture of fixed reference densities, evaluated on the normalized input direction, gives a confidence interval for the unknown correlation coefficient.", 319)
    section(349, "2   From the disturbance to an observable bound")
    para(375, "A thin QR factorization separates the disturbance into an observable residual and an unknown projection. Conditional on the disturbance, the direction of the whitened reference bounds that projection. The residual spectrum and a symmetric cross term then tighten the radius. Correlation estimation and projection control share the 5% error budget.", 443)
    rows = []
    for key, name, meaning in [("actual", "Actual center error", "Scoring only"),
                               ("simple", "Trace bound", "Initial conservative radius"),
                               ("tri", "Triangle inequality", "Uses residual spectrum"),
                               ("root", "Symmetric cross term", "Radius for online use")]:
        rows.append([name, f"{p['calibration'][key]['mean']:.5f}", meaning])
    table(459, ["Calibration quantity", "Mean RMS", "Interpretation"], rows,
          [183, 99, B - 282], 25, 9.5, left=(0, 2), highlight=3)
    section(622, "3   What the coverage statement permits")
    para(647, "If the initial channel lies in the set, the bounds hold for every subsequent path within budget and for all queries based on that set. The 95% statement concerns repeated calibration. Each new calibration needs its own risk allocation.", 700, 10.2)
    box(719, 57, "Adding 0.30 times the reference to the calibration noise excluded the true channel in all 512 systems. The same observations fit a first tap larger by 0.30, so the data alone cannot reveal this violation.", True)


def dynamic():
    start(7, "Delayed correction", "Detection without initial calibration",
          "A separate panel of 512 systems alternated between two 32-tap paths every 2,048 samples. We scored the last 4,065 rows of the eighth 4,096-sample window.")
    section(175, "Detection rate by information available")
    heading(213, "Assumption", (419, "Rate"), (R, "95% Wilson interval"))
    put(125, 213, "Method", 8.4, MUTED, True)
    scale = grid(248, 364, 222, 509, [0, 25, 50, 75, 100])
    rows = [("Original", "Full window", "C4096"), ("", "256 samples", "C256"),
            ("", "Spherical projection", "agnostic"), ("Extra data", "Finite memory", "fold"),
            ("", "Three-window history", "history"), ("TV ≤ 2", "256-row blocks", "local"),
            ("", "16 exchanges", "tv16"), ("", "64 exchanges", "tv"),
            ("Switch limit", "Drop one block", "trim"), ("", "At most one switch", "one"),
            ("", "Up to four switches", "k4")]
    for i, (model, name, key) in enumerate(rows):
        y = 236 + i * 26
        rec = d["rates"]["motion"][key]
        if model and i:
            line(L, y - 13, R, y - 13)
        accent = key in ("tv", "one")
        color = TEAL if accent else BLUE if key == "agnostic" else MUTED
        put(L, y + 3, model, 8.8, INK, True)
        put(125, y + 3, name, 8.8, color, accent, room=117)
        mark(scale, y, rec, color, 100)
        put(419, y + 3, f"{100*rec['mean']:.2f}%", 8.6, color, True, "right")
        put(R, y + 3, interval(rec, 100), 8.7, MUTED, align="right")
    note(531, "Rates are percentages of systems with a certified RMS lower bound above 0.05. All 512 actually exceeded 0.05. The rows use different physical assumptions. TV denotes total variation of the tap vector.", 561)
    section(598, "Separate decisions for separate assumptions")
    para(622, "Under the original independent-disturbance and Gaussian AR(1) assumptions, spherical projection detected 54 systems (10.55%). The lower confidence limit missed the 60% target. Finite memory and history methods require additional assumptions.", 662, 10.1, lead=14.5)
    para(682, "With TV at most 2, the 64-exchange solver detected 462 systems. Whole-window correction reduced mean RMS from 0.21864 to 0.18027, a gain of 1.87 dB [1.78, 1.95].", 715, 10.1, lead=14.5)
    para(741, "With at most one switch, checking every switch point detected all 512 systems. This identifies error but does not guarantee a useful edit. Both methods require the completed window.", 774, 10.1, lead=14.5)


def ambiguity():
    start(8, "Limits and stress tests", "Ambiguity limits the detection rate",
          "A feasible explanation with small error can rule out a guaranteed alarm, even when the unobserved response has high error.")
    section(170, "Outcomes under a total variation bound of 2")
    colors = [TEAL, "#D89D36", "#C8D9E4"]
    for i, (x, label) in enumerate([(L, "Certified above 0.05"), (213, "Unresolved"), (340, "Feasible error at most 0.05")]):
        rect(x, 193, 9, 9, colors[i])
        put(x + 15, 201, label, 8.9, INK)
    heading(234, "Scenario", (445, "Certified"), (494, "Open"), (R, "Feasible"))
    for i, (key, name) in enumerate([("motion", "Periodic switch"), ("random", "Random switch"),
                                    ("two", "Two half steps"), ("ramp", "Linear ramp"),
                                    ("shared", "Switch and crosstalk")]):
        y = 255 + 25 * i
        counts = [tv[key][k]["count"] for k in ("trigger", "gap", "blocked")]
        assert sum(counts) == 512
        x = 159
        put(L, y + 3, name, 9.1, room=109)
        for j, count in enumerate(counts):
            width = count * 228 / 512
            rect(x, y - 6, width, 12, colors[j])
            x += width
            put([445, 494, R][j], y + 3, count, 9, [TEAL, "#925F0D", INK][j], True, "right")
    note(384, "Each row contains 512 systems after 64 solver iterations at most. The last category already has an admissible low-error explanation, so further iterations cannot certify those cases under the same assumptions.", 417)
    para(441, "With random switching, only 31 of 512 systems triggered (6.05%). Another 337 had low-error explanations, leaving at most 175 certifiable systems in total. Adding a one-switch limit enabled detection in all 512. For the ramp, 511 systems admitted low-error explanations.", 487, 10.1)
    section(520, "Speech mixtures with measured room responses")
    rows = []
    for k, label in [("fixed", "Fixed, 32 taps"), ("declared", "Switch, TV limit 2"),
                     ("jump", "Undeclared switch"), ("tail", "2,048-tap channel")]:
        a = voice[k]
        rows.append([label, f"{a['guard']:+.2f}", a["worse"], a["negative"], a["bad"], a["overshoot"]])
    table(543, ["36 pairs per row", "dB", "Any loss", "Final loss", "Invalid bound", "Switch error"],
          rows, [141, 54, 65, 72, 91, B - 423], 24.5, 8.6)
    note(688, "Counts refer to pairs with a losing prefix, a final loss, a failed online certificate or an excessive one-switch lower bound. Replay on the same inputs recovered the final column after a field-name collision.", 722)
    para(743, "Six AIR rooms and six FSDD speakers shared six calibrations. The recordings were previously used. All 36 long-response pairs lost at some prefix despite a positive mean gain.", 776, 9.9, lead=14)


def precision():
    start(9, "Precision", "Output precision can prevent correction",
          "Consider a full-column-rank input matrix with m + 1 rows and m unrestricted initial taps. The delivered output must lie on a binary grid.")
    section(175, "An exact two-sample example")
    para(200, "Take a single fixed tap, inputs (100, 101) and baseline (1, 0). A change that never raises loss must be orthogonal to the input vector. Otherwise some large tap value makes it harmful. On a grid with p fractional bits, every admissible change is an integer multiple of (101, -100) divided by 2 to the power p.", 261)
    line(L, 288, R, 288)
    for x, number, label in [(L, "0.50248", "RMS floor in count units"),
                             (L + 178, "7 bits", "For strict improvement"),
                             (L + 351, "8 bits", "To cover edit energy")]:
        put(x, 327, number, 21, TEAL, True)
        put(x, 350, label, 9.2, MUTED)
    box(379, 56, "With eight fractional bits, the output (155, 100) / 256 guarantees savings of at least 20201 / 65536. If the tap magnitude is known to be at most 0.01, four fractional bits suffice. The two results use different parameter sets.")
    section(478, "Calibrated correction with integer inputs and outputs")
    para(501, "The first 128 fixed systems each supplied a separate 1,024-sample sequence. Calibration and NLMS updates still used floating point. These widths count all interface bits.", 537, 9.8, MUTED, 14)
    heading(565, "I/O width", (346, "Gain, dB"), (443, "Edited"), (R, "Peak product"))
    scale = grid(126, 279, 574, 665, [0, 5, 10, 15])
    for i, key in enumerate(("8", "12", "16")):
        a = p["adc"][key]
        stat = a["avg"]["gain"]
        y = 591 + 29 * i
        put(L, y + 3, key + " bits", 10, INK, True)
        mark(scale, y, stat, TEAL)
        for x, value in ((346, f"{stat['mean']:.2f}"), (443, f"{a['avg']['rate']['mean']*100:.2f}%"),
                         (R, str(a["bits"]) + " bits")):
            put(x, y + 3, value, 9.6, INK, align="right")
    note(688, "Whiskers show paired 95% intervals. Peak product is the largest observed width of the two comparison quantities. The 12-bit and 16-bit intervals overlap.", 716)
    para(743, "The output stage uses integer arithmetic and shifts without general division or square roots. It uses arbitrary-precision accumulators. Fixed-width overflow limits remain unverified.", 776, 10, lead=14.5)


def scope():
    start(10, "Deployment and evidence", "Operating requirements and cost",
          "The two test panels used fresh synthetic data after the methods and decision rules were frozen. External replication remains open.")
    rows = []
    for label, action, key, unit in [
        ("Calibrated, bounded drift", "Causal output correction", "prefix_us", "µs / sample"),
        ("Fixed calibration segment", "Fit from 8,192 samples", "calibration_ms", "ms"),
        ("At most one switch", "Whole-window detection", "one_ms", "ms / window"),
        ("Bounded TV, delay allowed", "Up to 64 exchanges", "tv_ms", "ms / window"),
    ]:
        rows.append([label, action, f"{timing[key]['median']:.2f} {unit}"])
    rows.append(["No reliable bounds", "Retain the baseline", "No correction"])
    table(166, ["Available information", "Operation", "Median time"], rows,
          [177, 184, B - 361], 27, 9.6, left=(0, 1))
    note(354, "Core Ultra 7 265KF, 32 taps. The warm JavaScript correction loop used 10,240 bytes of numerical arrays. Other timings used Python and NumPy. Times exclude the base learner, data collection, file I/O and scoring. End-to-end latency, hardware area and power remain unmeasured.", 398)
    section(432, "Relation to prior work")
    para(457, "Offline projection maximizes worst-case savings under squared loss. Regret-optimal filtering compares a causal estimate with a smoother that sees future data. Robust feedback methods design a controller. Here an existing filter keeps learning while a second rule bounds realized loss at every prefix. The objectives differ, so published scores cannot be ranked against these measurements.", 531, 10.1)
    references = [
        ("Li et al. | Safe regression by projection", "https://www.lamda.nju.edu.cn/liyf/paper/aaai17-safer-supplemental-materials.pdf"),
        ("Sabag and Hassibi | Regret-optimal filtering", "https://proceedings.mlr.press/v130/sabag21a.html"),
        ("Zhang et al. | FIR feedback improvement", "https://arxiv.org/abs/2409.16041"),
        ("Campi and Weyer | Confidence sets", "https://marco-campi.unibs.it/pdf-pszip/TAC-confidence%20set-TF.pdf"),
    ]
    for i, (name, url) in enumerate(references):
        x, y = L + 254 * (i % 2), 565 + 25 * (i // 2)
        width = put(x, y, name, 8.7, BLUE, True, room=249)
        line(x, y + 3, x + width, y + 3, BLUE, .4)
        c.linkURL(url, (x, H - y - 5, x + width, H - y + 11), thickness=0)
    line(L, 615, R, 615)
    section(653, "Reproduction and remaining evidence")
    para(679, "The archive retains 26 plans, including three failed attempts. All 22 synthetic records and one speech record matched in local replay. The additional paired analysis checked 4,608 stored mean squared errors and 3,584 peak excesses. The report and reproduction guide document all comparisons and commands.", 737, 10.2)
    note(758, "The next validation requires new long-response recordings with independent measurements of channel drift and modeling error. The present comparisons establish neither global optimality nor priority.", 777)


def build():
    global c
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    c = Canvas(str(OUTPUT), pagesize=A4, pageCompression=1, invariant=True, lang="en")
    c.setTitle(TITLE)
    c.setAuthor("Heuristic Discovery")
    c.setSubject("Online error certification, fixed-channel comparisons and delayed FIR correction")
    for draw in (summary, geometry, causal, fixed, drift, calibration, dynamic, ambiguity, precision, scope):
        draw()
    c.save()
    print(OUTPUT.name, page, "pages", OUTPUT.stat().st_size, "bytes")


if __name__ == "__main__":
    build()
