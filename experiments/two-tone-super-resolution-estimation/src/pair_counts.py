"""Export the two discordant counts needed to audit each paired comparison."""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np


def export(folder):
    batches = []
    for label in ("A", "B", "D", "direct"):
        with np.load(folder / (label + ".npz")) as data:
            names = data["names"].tolist()
            batches.append((np.diff(data["f"], axis=1).ravel(), data["loss"]))
    gaps, losses = (np.concatenate(items) for items in zip(*batches))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["versus", "tol", "group", "wins", "losses"])
    for tol in (0.5, 0.25):
        for group, mask in (("A", gaps >= .075), ("B", (.03 <= gaps) & (gaps < .075)),
                            ("D", gaps < .03)):
            hits = losses[mask] < tol
            proposed = hits[:, names.index("Primary")]
            for name, other in zip(names, hits.T):
                writer.writerow([name, tol, group, (proposed & ~other).sum(),
                                 (other & ~proposed).sum()])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="est/out directory containing the four NPZ files")
    export(parser.parse_args().folder)
