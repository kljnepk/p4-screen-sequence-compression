"""Isolated decoding routines from the ERC R001 pilot. Input is an ERCP4 v1 stream."""
import zlib

import numpy as np

P4_MAGIC = b"ERCP4\x01"
BLOCK = 16


class Reader:
    def __init__(self, data):
        self.data, self.pos = data, 0

    def take(self, n):
        if n < 0 or self.pos + n > len(self.data):
            raise ValueError("truncated input")
        b = self.data[self.pos:self.pos + n]
        self.pos += n
        return b

    def number(self):
        n = 0
        for shift in range(0, 63, 7):
            b = self.take(1)[0]
            n |= (b & 127) << shift
            if b < 128:
                return n
        raise ValueError("oversized integer")

    def blob(self):
        return self.take(self.number())

    def finish(self):
        if self.pos != len(self.data):
            raise ValueError("trailing bytes")


def inflate(data):
    d = zlib.decompressobj()
    out = d.decompress(data) + d.flush()
    if not d.eof or d.unused_data or d.unconsumed_tail:
        raise ValueError("invalid compressed stream")
    return out


def grid(w, h):
    for y in range(0, h, BLOCK):
        for x in range(0, w, BLOCK):
            yield x, y, min(BLOCK, w - x), min(BLOCK, h - y)


def decode_p4_record(reader, dictionary, app, seq):
    w, h = reader.number(), reader.number()
    if not 0 < w * h <= 50_000_000:
        raise ValueError("invalid geometry")
    mz, lz = reader.blob(), reader.blob()
    meta, literal = inflate(mz), inflate(lz)
    layout = list(grid(w, h))
    nt = (len(layout) + 7) // 8
    if len(meta) < nt:
        raise ValueError("missing tags")
    refs = Reader(meta[nt:])
    lp = 0
    image = np.empty((h, w, 3), dtype=np.uint8)
    new = []
    for i, (x, y, bw, bh) in enumerate(layout):
        if (meta[i // 8] >> (i % 8)) & 1:
            ident = refs.number()
            if ident >= len(dictionary):
                raise ValueError("future dictionary reference")
            ew, eh, block = dictionary[ident]
            if (ew, eh) != (bw, bh):
                raise ValueError("wrong reference geometry")
        else:
            size = bw * bh * 3
            block = literal[lp:lp + size]
            if len(block) != size:
                raise ValueError("missing literal")
            lp += size
            dictionary.append((bw, bh, block))
            new.append((x, y, bw, bh))
        image[y:y + bh, x:x + bw] = np.frombuffer(block, np.uint8).reshape(bh, bw, 3)
    refs.finish()
    if lp != len(literal):
        raise ValueError("unused literal")
    return {"app": app, "seq": seq, "w": w, "h": h, "image": image,
            "mz": mz, "lz": lz, "literal": literal, "new": new}


def iter_p4(data):
    r = Reader(data)
    if r.take(len(P4_MAGIC)) != P4_MAGIC or r.number() != BLOCK:
        raise ValueError("not the P4 profile")
    apps = r.number()
    for app in range(1, apps + 1):
        count = r.number()
        dictionary = []
        for seq in range(1, count + 1):
            f = decode_p4_record(r, dictionary, app, seq)
            f["app_count"], f["screen_count"] = apps, count
            yield f
    r.finish()
