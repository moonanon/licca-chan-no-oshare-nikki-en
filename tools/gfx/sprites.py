#!/usr/bin/python3 -I
"""The game's sprite sets (title logo, title menu, big lettered words drawn as OBJ sprites). They are not pictures:
they sit in *nested containers*, raw directory entries that hold their own list of compressed streams.

Nested container (a raw directory entry): u32 count, then count words (bits 0-23 offset from the container, bit 24 set =
compressed). Compressed entry: 8 unknown header bytes (kept as they are), u32 packed size, u32 size, BPE blocks.
Sprite set (expanded): u8 piece count, u8 palette count (1), u16 offset of the palette, then per piece 8 bytes
(u8 tile count, u8 unknown, u16 first tile, u8 unknown, u8 shape*4+size as in OAM, s8 x, s8 y), the 16-colour palette, then 4bpp tiles
(each piece's tiles in OAM 1D order).

  sprites.py dump        every sprite set -> reference/gfx/jp/<bank>-<entry>-<k>.png (indexed, 0 = transparent), sprites.tsv
  sprites.py check       every set re-encodes to its own bytes
  from sprites import sets, decode, encode     used by redraw.py
"""
import struct, sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / 'text')]
import game  # noqa: E402
import resources  # noqa: E402
from bpe import expand  # noqa: E402

DIMS = {0: (8, 8), 1: (16, 16), 2: (32, 32), 3: (64, 64), 4: (16, 8), 5: (32, 8), 6: (32, 16), 7: (64, 32),
        8: (8, 16), 9: (8, 32), 10: (16, 32), 11: (32, 64)}


def containers(rom):
    """(name, container ROM offset, [(k, word, entry ROM offset)]) for every raw directory entry that is a nested container."""
    out = []
    for bank in resources.banks(rom):
        es = resources.entries(rom, bank)
        for i, rel, start in es:
            if rel & 1:
                continue
            p = start + rel
            n = struct.unpack_from('<I', rom, p)[0]
            if not 1 <= n <= 64:
                continue
            words = struct.unpack_from(f'<{n}I', rom, p + 4)
            if not all(w >> 24 == 1 and 4 + 4 * n <= (w & 0xffffff) < 0x40000 for w in words):
                continue
            out.append((f'b{bank[0]:02d}-{i:04d}', p, [(k, w, p + (w & 0xffffff)) for k, w in enumerate(words)]))
    return out


def stream(rom, q):
    """(8-byte header, expanded bytes) of the compressed nested entry at q."""
    cs, ds = struct.unpack_from('<II', rom, q + 8)
    d, end = expand(rom, q + 16, cs)
    assert end == q + 16 + cs and len(d) >= ds
    return bytes(rom[q:q + 8]), d[:ds]


def parse(d):
    if len(d) < 4:
        return None
    n, npal, pal = d[0], d[1], d[2] | d[3] << 8
    if not n or npal != 1 or pal != 4 + 8 * n or len(d) < pal + 32:
        return None
    pieces = []
    for j in range(n):
        cnt, _, first, _, code, x, y = struct.unpack_from('<BBHBBbb', d, 4 + 8 * j)
        if code not in DIMS:
            return None
        w, h = DIMS[code]
        if cnt != w * h // 64:
            return None
        pieces.append((first, code, x, y))
    ntiles = max(f + DIMS[c][0] * DIMS[c][1] // 64 for f, c, _, _ in pieces)
    if len(d) != pal + 32 + 32 * ntiles:
        return None
    return pieces, pal


def sets(rom):
    """(id, container offset, k, word, header, expanded bytes) of every sprite set."""
    out = []
    for name, base, entries in containers(rom):
        for k, w, q in entries:
            try:
                hdr, d = stream(rom, q)
            except Exception:
                continue
            if parse(d):
                out.append((f'{name}-{k}', base, k, w, hdr, d))
    return out


def bounds(pieces):
    xs = [(x, x + DIMS[c][0]) for _, c, x, _ in pieces]
    ys = [(y, y + DIMS[c][1]) for _, c, _, y in pieces]
    return min(a for a, _ in xs), min(a for a, _ in ys), max(b for _, b in xs), max(b for _, b in ys)


def decode(d):
    pieces, pal = parse(d)
    x0, y0, x1, y1 = bounds(pieces)
    rgb = []
    for k in range(16):
        c = d[pal + 2 * k] | d[pal + 2 * k + 1] << 8
        rgb += [((c >> s & 31) * 255 + 15) // 31 for s in (0, 5, 10)]
    img = Image.new('P', (x1 - x0, y1 - y0))
    img.putpalette(rgb)
    img.info['transparency'] = 0
    px, tiles = img.load(), pal + 32
    for first, code, x, y in pieces:
        w, h = DIMS[code]
        for t in range(w * h // 64):
            p = tiles + 32 * (first + t)
            for yy in range(8):
                for xx in range(8):
                    px[x - x0 + (t % (w // 8)) * 8 + xx, y - y0 + (t // (w // 8)) * 8 + yy] = d[p + yy * 4 + xx // 2] >> (4 * (xx & 1)) & 15
    return img


def encode(img, original):
    """Sprite set bytes for an edited image, keeping the original's pieces and palette."""
    pieces, pal = parse(original)
    x0, y0, x1, y1 = bounds(pieces)
    assert img.size == (x1 - x0, y1 - y0) and img.mode == 'P', 'wrong size or not indexed'
    out, px = bytearray(original), img.load()
    for first, code, x, y in pieces:
        w, h = DIMS[code]
        for t in range(w * h // 64):
            p = pal + 32 + 32 * (first + t)
            for yy in range(8):
                for xx in range(0, 8, 2):
                    X, Y = x - x0 + (t % (w // 8)) * 8 + xx, y - y0 + (t // (w // 8)) * 8 + yy
                    out[p + yy * 4 + xx // 2] = px[X, Y] & 15 | (px[X + 1, Y] & 15) << 4
    return bytes(out)


def dump(rom):
    jp = game.REPO / 'reference/gfx/jp'
    jp.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, base, k, w, hdr, d in sets(rom):
        img = decode(d)
        img.save(jp / f'{name}.png', transparency=0)
        rows.append(f'{name}\t{base:#x}\t{img.width}x{img.height}\t{len(parse(d)[0])}\t{hdr.hex()}')
    (jp / 'sprites.tsv').write_text('id\tcontainer\tsize\tpieces\theader\n' + '\n'.join(rows) + '\n')
    print(len(rows), 'sprite sets -> reference/gfx/jp')


def check(rom):
    bad = [n for n, *_, d in sets(rom) if encode(decode(d), d) != d]
    print(len(sets(rom)), 'sprite sets,', len(bad), 'do not re-encode', bad[:10])
    sys.exit(bool(bad))


if __name__ == '__main__':
    {'dump': dump, 'check': check}[sys.argv[1]](game.ROM.read_bytes())
