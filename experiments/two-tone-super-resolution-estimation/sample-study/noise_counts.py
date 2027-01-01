"""Reconstruct the ten paired seed blocks from run.py and check noise.csv."""
from run import test, ProcessPoolExecutor, np
import csv
import os


def main():
    with open("noise.csv", newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        expected = list(reader)
    assert [r[:2] for r in expected] == [["disk", "50000"], ["gaussian", "50000"]]
    with ProcessPoolExecutor(int(os.getenv("WORKERS", "6"))) as pool:
        values = list(pool.map(test, range(10)))
    assert np.array_equal(sum(values), np.asarray([r[2:] for r in expected], dtype=int))
    print("clean_and_disk_seed", "gaussian_seed", *header, sep=",")
    for i, block in enumerate(values):
        for noise, counts in zip(("disk", "gaussian"), block, strict=True):
            print(2210030000 + i, 2210090000 + i, noise, 5000, *counts, sep=",")


if __name__ == "__main__":
    main()
