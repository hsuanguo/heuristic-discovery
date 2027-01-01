"""Show the first waveform in the paired diagnostic, with one Fourier bin for scale."""
from cmath import exp
import json
from math import pi
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "sample-study/first_record.json"
TARGET = ROOT / "figures/resolution.svg"


def replay():
    """Optional numerical replay. Run with PYTHONPATH=sample-study after the build."""
    import numpy as np
    from bench import synth
    import diskq

    # Preserve run.py's generator batch length and solve the entire first batch.
    seed = 2210030000
    y, f, *_ = synth(np.random.default_rng(seed), 512, 55, "200")
    predicted = diskq.estimate(y)
    return dict(seed=seed, row=0, sample_rate_hz=100000000,
                true_hz=(f[0]*1e8).tolist(), diskq_hz=(predicted[0]*1e8).tolist(),
                iq=[[z.real, z.imag] for z in y[0]])


def render():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    signal = [complex(*pair) for pair in data["iq"]]
    fs = data["sample_rate_hz"]
    width = fs/len(signal)
    f1, f2 = data["true_hz"]
    p1, p2 = data["diskq_hz"]
    k = int(f1/width)
    assert k*width < f1 < f2 < (k+1)*width and len(signal) == 55
    assert abs((f2-f1)/width-.11) < 1e-12

    def amp(f):
        return abs(sum(z*exp(-2j*pi*f*i/fs) for i, z in enumerate(signal)))

    def pos(f):
        return 184 + (f/width-k)*300

    freq = [(k-.5+i/300)*width for i in range(601)]
    magnitudes = [amp(f) for f in freq]
    heights = [191-122*a/max(magnitudes) for a in magnitudes]
    pts = " ".join(f"{pos(f):.1f},{h:.2f}" for f,h in zip(freq,heights))
    ink, slate, green = "#142f45", "#445f73", "#007361"
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="304" viewBox="0 0 1080 304">',
           '<title>Two tones just 0.11 DFT bin apart</title>',
           '<desc>The first 55-sample disk-noise record has one broad Fourier peak. '
           'DiskQ estimates both tones with errors below 5 kHz on this example.</desc>',
           '<rect width="1080" height="304" fill="white"/>',
           '<g font-family="DejaVu Sans, Arial, sans-serif">']

    def text(x,y,msg,size=18,col=ink,weight=400,align="start"):
        svg.append(f'<text x="{x:.1f}" y="{y}" font-size="{size}" fill="{col}" '
                   f'font-weight="{weight}" text-anchor="{align}">{escape(msg)}</text>')

    def line(x1,y1,x2,y2,col,w=1):
        svg.append(f'<path d="M{x1:.2f} {y1} L{x2:.2f} {y2}" stroke="{col}" stroke-width="{w}"/>')

    text(28,32,"A 200 kHz gap within one Fourier peak",24,ink,700)
    svg += [f'<polygon points="34,191 {pts} 634,191" fill="#f0f5fa"/>',
            f'<polyline points="{pts}" stroke="#567896" fill="none" stroke-width="3"/>']
    line(34,191,634,191,"#a6bac7",1.5)
    for f in (f1,f2):
        line(pos(f),60,pos(f),191,green,3.2)
    for j in (150,450):
        x,y = pos(freq[j]),heights[j]
        line(x,f"{y:.2f}",x,191,slate,1.6)
        svg.append(f'<circle cx="{x:.1f}" cy="{y:.2f}" r="5.4" fill="{ink}"/>')
        text(x,216,f"{freq[j]/1e6:.3f} MHz",16,slate,400,"middle")
        line(x,227,x,239,slate,1.6)
    line(184,233,484,233,slate,1.6)
    text(334,261,f"1 DFT bin = {width/1e6:.3f} MHz",19,ink,700,"middle")
    line(652,18,652,271,"#cedce4",1.5)
    text(678,32,"DiskQ on the first test record",23,green,700)
    for j,(col,v1,v2) in enumerate([("True frequency",f"{f1/1e6:.5f}",f"{f2/1e6:.5f}"),
                                     ("Our estimate",f"{p1/1e6:.5f}",f"{p2/1e6:.5f}"),
                                     ("Error (kHz)",f"{(p1-f1)/1000:+.2f}",f"{(p2-f2)/1000:+.2f}")]):
        y=113+j*48
        line(677,y-31,1055,y-31,"#cedce4")
        text(680,y,col,17,slate)
        for x,v in ((946,v1),(1051,v2)):
            text(x,y,v.replace("-","−"),18,green if j else ink,700 if j else 400,"end")
    text(681,69,"MHz",16,slate)
    for x,name in ((946,"Lower"),(1051,"Upper")):
        text(x,69,name,17,slate,700,"end")
    text(680,258,"True spacing = 0.11 bin",22,green,700)
    line(30,287,56,287,"#567896",3)
    text(65,293,"Fourier magnitude",16,slate)
    svg.append(f'<circle cx="290" cy="287" r="5" fill="{ink}"/>')
    text(305,293,"DFT samples",16,slate)
    line(467,279,467,295,green,3)
    text(480,293,"True frequencies",16,slate)
    return "\n".join(svg+["</g></svg>",""])


def update(check):
    if check:
        if TARGET.read_text(encoding="utf-8") != render():
            raise SystemExit("Regenerate figures/resolution.svg")
    else:
        TARGET.write_text(render(), encoding="utf-8")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    if args.replay:
        import numpy as np
        stored = json.loads(SOURCE.read_text(encoding="utf-8"))
        for key, value in replay().items():
            np.testing.assert_allclose(stored[key], value, rtol=0,
                                       atol=.1 if key == "diskq_hz" else 1e-10)
    update(check=True)
