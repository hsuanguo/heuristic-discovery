"""Unscored two-group intervention. Select two CPU-compatible OpenBLAS kernels."""
import json
import os
import platform
import subprocess
import sys

from portable import verify_inputs
from study import D, HERE, read


def calibration():
    from arena import cal
    import numpy as np

    seed = read(D / "prefix-final.seed.json")["seed"]
    config = np.show_config(mode="dicts")["Build Dependencies"]["blas"]
    print(np.__version__, config["name"], config["version"], file=sys.stderr)
    print(json.dumps([cal(seed, i)[0] for i in (341, 219)], allow_nan=False))


def compare(first, second):
    verify_inputs()
    print(platform.platform(), platform.python_version(), flush=True)
    inputs = []
    for core in (first, second):
        # Start a new process so the selection precedes the first NumPy import.
        print("Requested OpenBLAS core", core, flush=True)
        env = dict(os.environ, OPENBLAS_CORETYPE=core, OPENBLAS_VERBOSE="2")
        raw = subprocess.check_output([sys.executable, "-B", "-X", "utf8", __file__, "--calibrate"],
                                      env=env, cwd=HERE)
        inputs.append(json.loads(raw))
    subprocess.run(["node", "kernel_probe.mjs"], cwd=HERE, check=True,
                   input=json.dumps(inputs, allow_nan=False).encode())


if __name__ == "__main__":
    if sys.argv[1:] == ["--calibrate"]:
        calibration()
    elif len(sys.argv) == 3:
        compare(*sys.argv[1:])
    else:
        raise SystemExit("Supply two OpenBLAS kernel names supported by this CPU")
