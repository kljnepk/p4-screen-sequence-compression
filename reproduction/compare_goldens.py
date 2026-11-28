"""Compare P4 and grouped Zstandard on the pinned opaque PNGs of two Android snapshot tests."""
import argparse
import contextlib
import csv
import hashlib
import sys
import tempfile
from pathlib import Path

from PIL import Image

import compare_zstd
from historical_reader import iter_p4
from rebuild_p4 import rebuild


def digest(data):
    return hashlib.sha256(data).hexdigest()


def measure(root, suite, fixtures, work):
    paths = [root / f["repository_path"] for f in fixtures]
    rows = []
    for sequence, (path, fixture) in enumerate(zip(paths, fixtures), 1):
        if digest(path.read_bytes()) != fixture["png_sha256"]:
            raise ValueError(f"PNG input mismatch for {path}")
        with Image.open(path) as source:
            if source.convert("RGBA").getchannel("A").getextrema() != (255, 255):
                raise ValueError(f"RGB-only codec cannot preserve transparent input {path}")
            rgb = source.convert("RGB")
        rows.append(dict(app_index=1, sequence=sequence, source_member=path.name,
                         width=rgb.width, height=rgb.height, rgb_sha256=digest(rgb.tobytes())))
    def images():
        for path in paths:
            with Image.open(path) as source:
                yield source.convert("RGB")
    manifest = work / "frames.tsv"
    with manifest.open("w", newline="") as sink:
        writer = csv.DictWriter(sink, fieldnames=rows[0], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    p4, zsc = work / "candidate.p4", work / "control.zsc"
    rebuild(images(), rows, p4)
    decoded = [(f["w"], f["h"], digest(f["image"].tobytes())) for f in iter_p4(p4.read_bytes())]
    if decoded != [(r["width"], r["height"], r["rgb_sha256"]) for r in rows]:
        raise ValueError("P4 reconstruction mismatch")
    with contextlib.redirect_stdout(sys.stderr):
        compare_zstd.encode(zsc, p4, manifest)
    control = compare_zstd.verify(zsc, manifest)
    if control["verified_frames"] != len(rows):
        raise ValueError("incomplete Zstandard reconstruction")
    return dict(suite=suite, frames=len(rows), sum_png_bytes=sum(p.stat().st_size for p in paths),
                p4_bytes=p4.stat().st_size, grouped_zstd_bytes=control["zstd_bytes"],
                all_opaque=True, rgb_exact=True, p4_sha256=digest(p4.read_bytes()),
                zstd_sha256=control["zstd_sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path, help="Root of the pinned Paparazzi checkout")
    args = parser.parse_args()
    index = Path(__file__).resolve().parents[1] / "data/paparazzi_inputs.csv"
    with index.open(newline="") as source:
        fixtures = list(csv.DictReader(source))
    rows = []
    for suite in sorted({f["suite"] for f in fixtures}):
        with tempfile.TemporaryDirectory() as work:
            rows.append(measure(args.repository, suite, [f for f in fixtures if f["suite"] == suite], Path(work)))
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
