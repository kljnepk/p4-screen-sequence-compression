"""Compare one Zstandard stream per application against the original P4 stream.

The encode entry point needs the historical pilot.py (here historical_reader.py).
The verify entry point uses only the comparison stream and the reference manifest.
"""
import argparse
import csv
import hashlib
import io
import json
import struct
from contextlib import closing, contextmanager
from itertools import groupby
from pathlib import Path

import zstandard as zstd

ROOT = Path(__file__).resolve().parent
FRAME = struct.Struct(">II")
GROUP = struct.Struct(">IQ")
FILE = struct.Struct(">4sH")


def frame_manifest(manifest):
    with manifest.open(newline="") as source:
        return list(csv.DictReader(source, delimiter="\t"))


@contextmanager
def new_output(path):
    with path.open("xb") as out:
        try:
            yield out
            out.flush()
        except BaseException:
            out.close()
            path.unlink(missing_ok=True)
            raise


def group_count(rows):
    ids = [int(ident) for ident, _ in groupby(rows, key=lambda row: row["app_index"])]
    if not ids or ids != list(range(1, len(ids) + 1)):
        raise ValueError("application groups must be numbered consecutively from one")
    return len(ids)


def encode(path, p4_path, manifest):
    from historical_reader import iter_p4

    source = p4_path.read_bytes()
    print(f"Input P4 SHA-256: {hashlib.sha256(source).hexdigest()}")
    rows = frame_manifest(manifest)
    parameters = zstd.ZstdCompressionParameters.from_level(
        9, window_log=27, enable_ldm=1, threads=0, write_checksum=1, write_content_size=0
    )
    compressor = zstd.ZstdCompressor(compression_params=parameters)
    seen = 0
    with new_output(path) as out:
        out.write(FILE.pack(b"ZSC1", group_count(rows)))
        for app, frames in groupby(iter_p4(source), key=lambda f: f["app"]):
            compressed = io.BytesIO()
            count = 0
            with compressor.stream_writer(compressed, closefd=False) as sink:
                for count, f in enumerate(frames, 1):
                    pixels = f["image"].tobytes()
                    row = rows[seen]
                    observed = (app, count, f["w"], f["h"], hashlib.sha256(pixels).hexdigest())
                    expected = tuple(int(row[k]) for k in ("app_index","sequence","width","height")) + (row["rgb_sha256"],)
                    if observed != expected or len(pixels) != 3 * f["w"] * f["h"]:
                        raise ValueError(f"P4 frame mismatch at {app}/{count}")
                    seen += 1
                    sink.write(FRAME.pack(f["w"], f["h"]))
                    sink.write(pixels)
            encoded = compressed.getvalue()
            out.write(GROUP.pack(count,len(encoded)))
            out.write(encoded)
        if seen != len(rows):
            raise ValueError("incomplete P4 decode")


def exact_read(reader, count):
    data = reader.read(count)
    if len(data) != count:
        raise ValueError("incomplete comparison stream")
    return data


def verify(path, manifest):
    rows = frame_manifest(manifest)
    groups = []
    expected_groups = group_count(rows)
    checked = 0
    with path.open("rb") as source:
        if FILE.unpack(exact_read(source, FILE.size)) != (b"ZSC1", expected_groups):
            raise ValueError("invalid stream header")
        for app in range(1, expected_groups + 1):
            count, size = GROUP.unpack(exact_read(source, GROUP.size))
            compressed = exact_read(source, size)
            if zstd.get_frame_parameters(compressed).window_size > 1 << 27:
                raise ValueError("unexpected Zstandard window")
            with closing(zstd.ZstdDecompressor(max_window_size=1 << 27).stream_reader(compressed)) as frames:
                for seq in range(1, count + 1):
                    w, h = FRAME.unpack(exact_read(frames, FRAME.size))
                    row = rows[checked]
                    expected = tuple(int(row[k]) for k in ("app_index","sequence","width","height"))
                    if (app, seq, w, h) != expected:
                        raise ValueError("reference geometry or order mismatch")
                    pixels = exact_read(frames, 3 * w * h)
                    if hashlib.sha256(pixels).hexdigest() != row["rgb_sha256"]:
                        raise ValueError("reference raster mismatch")
                    checked += 1
                if frames.read(1):
                    raise ValueError("trailing data in application")
            groups.append({"app_index":app,"screens":count,"zstd_group_bytes":size + GROUP.size})
        if source.read(1) or checked != len(rows):
            raise ValueError("incomplete comparison")
    report = {"zstd_bytes":path.stat().st_size, "verified_frames":checked,
              "global_header_bytes":FILE.size, "zstd_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
              "python_zstandard":zstd.__version__, "zstd_library":list(zstd.ZSTD_VERSION), "groups":groups}
    if manifest.resolve() == (ROOT.parent / "data/frames.tsv").resolve():
        report["historical_p4_bytes"] = 28677463
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("encode","verify"))
    parser.add_argument("path", type=Path)
    parser.add_argument("--p4", type=Path, help="Original or rebuilt P4 stream (encode only)")
    parser.add_argument("--manifest", type=Path, default=ROOT.parent / "data/frames.tsv")
    args = parser.parse_args()
    if args.action == "encode":
        if args.p4 is None:
            parser.error("encode requires --p4")
        encode(args.path, args.p4, args.manifest)
    else:
        print(json.dumps(verify(args.path, args.manifest), indent=2))
