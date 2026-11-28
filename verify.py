"""Verify table arithmetic, frame order and application boundaries without image data."""
import csv
import json
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


data = Path(__file__).resolve().parent / "data"
with (data / "frames.tsv").open(newline="") as source:
    frames = list(csv.DictReader(source, delimiter="\t"))
with (data / "per_application.csv").open(newline="") as source:
    groups = list(csv.DictReader(source))
metadata = json.loads((data / "stream_hashes.json").read_text())
require(len(frames) == metadata["screens"] == 256 and len(groups) == metadata["groups"] == 13, "Corpus membership")
require(len({r["source_member"] for r in frames}) == len(frames), "Duplicate source member")
require([int(g["app_index"]) for g in groups] == list(range(1, len(groups) + 1)), "Application order")
expected_order = [(g["app_index"], g["application"], seq)
                  for g in groups for seq in range(1, int(g["screens"]) + 1)]
observed_order = [(r["app_index"], r["app"], int(r["sequence"])) for r in frames]
require(observed_order == expected_order, "Frame order or application boundary mismatch")
for g in groups:
    chosen = [r for r in frames if r["app_index"] == g["app_index"]]
    require(sum(int(r["png_bytes"]) for r in chosen) == int(g["png_bytes"]), "PNG ledger")
    # Each group has 19 or 20 frames, hence a one-byte P4 frame-count field.
    require(sum(int(r["record_bytes"]) for r in chosen) + 1 == int(g["p4_group_bytes"]), "P4 ledger")
    require(int(g["zstd_group_bytes"]) < int(g["p4_group_bytes"]), "Application comparison")
png = sum(int(r["png_bytes"]) for r in frames)
p4 = metadata["p4_global_header_bytes"] + sum(int(g["p4_group_bytes"]) for g in groups)
zstd = metadata["zstd_global_header_bytes"] + sum(int(g["zstd_group_bytes"]) for g in groups)
require((png, p4, zstd) == (52_870_926, 28_677_463, 25_126_784), "Aggregate totals")
with (data / "paparazzi_results.csv").open(newline="") as source:
    extra = list(csv.DictReader(source))
with (data / "paparazzi_inputs.csv").open(newline="") as source:
    inputs = list(csv.DictReader(source))
require(sum(int(row["frames"]) for row in extra) == len(inputs) == 12, "Snapshot transfer set")
for suite in extra:
    require(sum(row["suite"] == suite["suite"] for row in inputs) == int(suite["frames"]),
            "Snapshot suite membership")
    require(suite["all_opaque"] == suite["rgb_exact"] == "True", "Snapshot scope and recovery")
require(sum(int(r["grouped_zstd_bytes"]) - int(r["p4_bytes"]) for r in extra) == 30,
        "Combined snapshot archive difference")
print(f"Verified the 256-frame archive ledger and both additional snapshot suites. PNG minus P4: {png-p4:,} B.")
