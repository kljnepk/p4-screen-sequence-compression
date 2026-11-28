"""Encode and recover three small RGB frames using the P4 reference format."""
import hashlib
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw
from historical_reader import iter_p4
from rebuild_p4 import rebuild


def example():
    frames = []
    rows = []
    for index, offset in enumerate((0, 16, 0)):
        image = Image.new('RGB', (35, 25), '#e2eceb')
        ImageDraw.Draw(image).rectangle((offset, 0, offset + 15, 15), fill='#137062')
        frames.append(image)
        rows.append({'app_index':'1', 'source_member':f'frame-{index}',
                     'width':image.width, 'height':image.height,
                     'rgb_sha256':hashlib.sha256(image.tobytes()).hexdigest()})
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / 'example.p4'
        rebuild(iter(frames), rows, path)
        decoded = list(iter_p4(path.read_bytes()))
        if len(decoded) != len(frames):
            raise ValueError('Unexpected frame count')
        for frame, record in zip(frames, decoded):
            if frame.size != (record['w'], record['h']) or frame.tobytes() != record['image'].tobytes():
                raise ValueError('Recovered image differs')
        print(f'{len(frames)} RGB frames recovered exactly from {path.stat().st_size} bytes')


if __name__ == '__main__':
    example()
