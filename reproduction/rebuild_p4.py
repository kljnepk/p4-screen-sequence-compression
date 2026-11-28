"""Re-encode the selected DroidTask rasters in the historical P4 stream format."""
import argparse
import csv
import hashlib
import io
import shutil
import tempfile
import zlib
from itertools import groupby
from pathlib import Path
from zipfile import ZipFile

from PIL import Image


def uint(value):
    out = bytearray()
    while value >= 128:
        out.append((value & 127) | 128)
        value >>= 7
    out.append(value)
    return out


def record(image, dictionary):
    width, height = image.size
    blocks = ((width + 15) // 16) * ((height + 15) // 16)
    tags = bytearray((blocks + 7) // 8)
    references = bytearray()
    literals = bytearray()
    index = 0
    for top in range(0, height, 16):
        for left in range(0, width, 16):
            block = image.crop((left, top, min(left + 16, width), min(top + 16, height)))
            key = (block.width, block.height, block.tobytes())
            if key in dictionary:
                tags[index // 8] |= 1 << (index % 8)
                references.extend(uint(dictionary[key]))
            else:
                dictionary[key] = len(dictionary)
                literals.extend(key[2])
            index += 1
    metadata = zlib.compress(tags + references, level=9)
    values = zlib.compress(literals, level=9)
    return b"".join((uint(width), uint(height), uint(len(metadata)), metadata,
                     uint(len(values)), values))


def from_zip(source, rows):
    with ZipFile(source) as archive:
        for row in rows:
            info = archive.getinfo(row["source_member"])
            if info.file_size != int(row["png_bytes"]):
                raise ValueError(f"PNG size mismatch for {info.filename}")
            with Image.open(io.BytesIO(archive.read(info))) as original:
                yield original.convert("RGB")


def from_stream(source):
    from historical_reader import iter_p4
    for frame in iter_p4(source.read_bytes()):
        yield Image.fromarray(frame["image"])


def rebuild(ordered_frames, rows, output):
    groups = [list(g) for _, g in groupby(rows, key=lambda row: row["app_index"])]
    with output.open("xb") as stream:
        stream.write(b"ERCP4\x01" + uint(16) + uint(len(groups)))
        for group in groups:
            stream.write(uint(len(group)))
            dictionary = {}
            for row in group:
                frame = next(ordered_frames)
                digest = hashlib.sha256(frame.tobytes()).hexdigest()
                if frame.size != (int(row["width"]), int(row["height"])) or digest != row["rgb_sha256"]:
                    raise ValueError("reference raster mismatch for " + row["source_member"])
                stream.write(record(frame, dictionary))
    if next(ordered_frames, None) is not None:
        raise ValueError("unexpected frame after the last reference")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--zip", type=Path, help="Original DroidTask ZIP")
    inputs.add_argument("--p4", type=Path, help="An existing P4 stream as the RGB source")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, default=Path(__file__).resolve().parents[1] / "data/frames.tsv")
    args = parser.parse_args()
    with args.manifest.open(newline="") as source:
        entries = list(csv.DictReader(source, delimiter="\t"))
    frames = from_zip(args.zip, entries) if args.zip else from_stream(args.p4)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as work:
        temporary = Path(work) / "candidate.p4"
        rebuild(frames, entries, temporary)
        with args.output.open("xb") as published:
            try:
                with temporary.open("rb") as source:
                    shutil.copyfileobj(source, published)
                published.flush()
            except BaseException:
                published.close()
                args.output.unlink(missing_ok=True)
                raise
    print(f"{args.output.stat().st_size} bytes; SHA-256 {hashlib.sha256(args.output.read_bytes()).hexdigest()}")
