"""Range of the printed carriers with real records: version 1 against the three-layer version 2.

Uses the camera model of v2_study.py and the reference readers the scanner uses. Run from optical/.
"""
import argparse
import csv
from multiprocessing import Pool
from pathlib import Path
import sys
from uuid import UUID
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from caseqr import encode_pair
from caseqr.v2 import encode_label
from distance import K, locate, marked
import layered
from probe import candidates, read_rect
from tools.vectors import examples
from v2_study import PHONE, STILL_WIDTHS, capture

WIDTHS = (30, 34, 38, 43.78, 50, 58, 65.13, 76, 87.57, 100, 120, 148, 180, 222, 260, 296, 350)
VIEWS = ("flat", "tilted", "motion", "still", "glare")


def record(trial):
    """One of the five published example records with a fresh UUID."""
    rng = np.random.default_rng(5000 + trial)
    fields = dict(list(examples().values())[trial % 5])
    fields["uuid"] = str(UUID(bytes=rng.bytes(16), version=4))
    fields.pop("links", None)
    fields.pop("group", None)
    return fields


def job(task):
    view, width, trials = task
    score = {1: [0, 0, 0, 0], 2: [0, 0, 0, 0]}
    for trial in range(trials):
        fields = record(trial)
        for version in (1, 2):
            truth = encode_pair(**fields) if version == 1 else encode_label(**fields)
            frame = marked(truth) if version == 1 else layered.marker(truth)
            image = capture(frame, width, np.random.default_rng(6000 + trial), view)
            result = (None,)*len(truth)
            for corners, rect in candidates(image):
                result = read_rect(rect, K, locate, retry=True) if version == 1 else layered.read(image, corners)
                if result[0] is not None:
                    break
            tally = score[version]
            tally[0] += result[0] == truth[0]
            if version == 1:
                tally[2] += result[1] == truth[1]
            else:
                tally[1] += result[1] == truth[1]
                tally[2] += result[2] == truth[2]
            tally[3] += any(a is not None and a != b for a, b in zip(result, truth))
    return [(view, width, version, trials, *score[version]) for version in (1, 2)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=30)
    args = parser.parse_args()
    tasks = [(view, width, args.trials) for view in VIEWS for width in (STILL_WIDTHS if view in PHONE else WIDTHS)]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("view active_px version trials identity middle detail wrong".split())
    with Pool() as pool:
        for rows in pool.imap(job, tasks):
            writer.writerows(rows)
            sys.stdout.flush()


if __name__ == "__main__":
    main()
