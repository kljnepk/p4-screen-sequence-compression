"""Test repeated tiles, edge tiles, group resets and the RGB contract."""
import contextlib
import csv
import hashlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reproduction"))
import compare_goldens
import compare_zstd
from historical_reader import iter_p4
from rebuild_p4 import rebuild


class Roundtrip(unittest.TestCase):
    def test_rebuild_from_zip_with_custom_manifest(self):
        image = Image.new("RGB", (19, 17), (25, 88, 143))
        member = "demo/states/screen.png"
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            source, manifest, output = work / "screens.zip", work / "frames.tsv", work / "out.p4"
            png = io.BytesIO()
            image.save(png, format="PNG")
            with ZipFile(source, "w") as zipped:
                zipped.writestr(member, png.getvalue())
            row = dict(app_index=1, sequence=1, source_member=member, width=image.width,
                       height=image.height, png_bytes=len(png.getvalue()),
                       rgb_sha256=hashlib.sha256(image.tobytes()).hexdigest())
            with manifest.open("w", newline="") as target:
                writer = csv.DictWriter(target, fieldnames=row, delimiter="\t")
                writer.writeheader()
                writer.writerow(row)
            subprocess.run([sys.executable, str(ROOT / "reproduction/rebuild_p4.py"), "--zip",
                            str(source), "--manifest", str(manifest), "--output", str(output)],
                           check=True, capture_output=True, text=True)
            frame, = iter_p4(output.read_bytes())
            self.assertEqual((frame["w"], frame["h"]), image.size)
            self.assertEqual(frame["image"].tobytes(), image.tobytes())

    def test_groups_and_non_aligned_geometry(self):
        first = Image.new("RGB", (35, 19), (32, 78, 90))
        changed = first.copy()
        ImageDraw.Draw(changed).rectangle((16, 0, 31, 15), fill=(210, 112, 39))
        images = [first, changed, first.copy(), first.copy()]
        rows = []
        for (group, order), image in zip(((1, 1), (1, 2), (1, 3), (2, 1)), images):
            rows.append(dict(app_index=group, sequence=order, width=image.width, height=image.height,
                             source_member=f"g{group}_{order}", rgb_sha256=hashlib.sha256(image.tobytes()).hexdigest()))
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            p4, zsc, manifest = work / "images.p4", work / "images.zsc", work / "frames.tsv"
            with manifest.open("w", newline="") as out:
                writer = csv.DictWriter(out, fieldnames=rows[0], delimiter="\t")
                writer.writeheader()
                writer.writerows(rows)
            rebuild(iter(images), rows, p4)
            decoded = list(iter_p4(p4.read_bytes()))
            self.assertEqual([(f["app"], f["seq"]) for f in decoded], [(1,1),(1,2),(1,3),(2,1)])
            self.assertEqual([f["image"].tobytes() for f in decoded], [im.tobytes() for im in images])
            self.assertFalse(decoded[2]["new"])
            self.assertTrue(decoded[3]["new"])
            with contextlib.redirect_stdout(io.StringIO()):
                compare_zstd.encode(zsc, p4, manifest)
            report = compare_zstd.verify(zsc, manifest)
            self.assertEqual(report["verified_frames"], len(images))
            self.assertEqual(len(report["groups"]), 2)

    def test_fixture_validator_detects_meaningful_alpha(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "alpha.png"
            Image.new("RGBA", (16, 16), (1, 2, 3, 100)).save(path)
            fixture = {"repository_path": path.name, "png_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            with self.assertRaisesRegex(ValueError, "transparent"):
                compare_goldens.measure(root, "alpha", [fixture], root)
