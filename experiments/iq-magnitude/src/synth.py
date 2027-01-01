"""Run in the project directory with pyosys 0.72 installed. No place/route."""
import json
from pathlib import Path
import tempfile
from collections import Counter
from pyosys import libyosys as ys


def synth(book, style_id, width=12):
    with tempfile.TemporaryDirectory() as temp:
        d = ys.Design()
        output = Path(temp)/'net.json'
        def run(cmd):
            ys.run_pass(cmd,d)
        run('read_verilog -sv rtl/iq_mag.sv')
        run(f'chparam -set W {width} -set BOOK {book} -set STYLE {style_id} iq_mag')
        run('synth_xilinx -family xc7 -nodsp -noiopad -noclkbuf -top iq_mag')
        run(f'write_json "{output}"')
        cells = json.loads(output.read_text())['modules']['iq_mag']['cells']
        count = Counter(c['type'] for c in cells.values())
        lut = sum(count[f'LUT{i}'] for i in range(1,7))
        return dict(input_bits=width, formula='book' if book else 'opt',
                    style=['direct','hinge','shared'][style_id],lut1_to_lut6=lut,
                    carry4=count['CARRY4'], dsp48e1=count['DSP48E1'], cells=dict(sorted(count.items())))


if __name__ == '__main__':
    Path('output').mkdir(exist_ok=True)
    rows=[synth(b,h) for h in (0,1,2) for b in (1,0)]
    Path('output/xc7.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(json.dumps(rows,indent=2))
