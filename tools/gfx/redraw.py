#!/usr/bin/python3
"""Redraw the Japanese lettering in the game's pictures as English, at build time (nothing of the game's art is committed:
SPEC says where to clear and what to write; the picture comes from the player's own ROM).

  redraw.py preview [ID...]   draw the SPEC pictures -> reference/gfx/en/ID.png (+ ID-x4.png to look at)
  from redraw import apply; apply(rom)   used by tools/build.py: repack the redrawn pictures into free ROM space

A picture keeps its size and uses only its own palette. Each SPEC entry clears a box to a flat colour and writes text in
the project's own font (src/font/en-vwf.*, proportional, black = ink):
  box    (x0, y0, x1, y1) pixels, x1/y1 exclusive            text   the English
  fill   RGB to clear to (nearest palette colour), or None   fg     text colour RGB      shadow  RGB or None, drawn at +1,+1
  align  'left' | 'center' | 'right'                          dx, dy nudge in pixels
  outline  RGB or None: a 1 px ring round the text (drawn before the shadow and the text); outline_at (x, y) takes it from a pixel
A SPEC item may also be a function img -> None (word art drawn with letter.py, in the game's spec.py). Sprite sets
(sprites.py, ids like b05-0259-0) are redrawn the same way and repacked into their nested container.
Pictures with lettering that is more than plain text can also be drawn by hand into reference/gfx/en/ID.png and
committed as src/gfx/ID.png (changed pixels only) with `images.py take`; apply() lays every src/gfx/ID.png over the
picture after its SPEC items."""
import json, struct, sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / 'text')]
import game  # noqa: E402
import images  # noqa: E402
import resources  # noqa: E402
import sprites  # noqa: E402
from bpe_pack import pack, unpack  # noqa: E402

FONT = json.loads((game.REPO / 'src/font/en-vwf.json').read_text())
SHEET = Image.open(game.REPO / 'src/font/en-vwf.png').convert('L')
CAP_TOP, CAP_BOTTOM = 3, 11               # cap line and baseline rows in a 16-row cell

import spec  # noqa: E402  (this game's SPEC and free ROM range)
SPEC, FREE, END = spec.SPEC, spec.FREE, spec.END
WHITE, YELLOW = spec.WHITE, spec.YELLOW


def text_width(text):
    return sum(FONT['widths'][c] for c in text)


def glyph(c):
    n = ord(c) - FONT['first']
    return n % 16 * 8, n // 16 * 16


def nearest(img, rgb):
    pal = img.getpalette()
    return min(range(len(pal) // 3), key=lambda i: sum((pal[3 * i + k] - rgb[k]) ** 2 for k in range(3)))


def draw(img, item):
    px = img.load()
    x0, y0, x1, y1 = item['box']
    pal = img.getpalette()
    base = px[x1 - 3, (y0 + y1) // 2]
    if item.get('fill'):
        base = nearest(img, item['fill'])
    for y in range(y0, y1):
        for x in range(x0, x1):
            px[x, y] = base
    shadow = item.get('shadow')
    ring = nearest(img, item['outline']) if item.get('outline') else px[item['outline_at']] if item.get('outline_at') else None
    if shadow == 'dark':
        c = pal[3 * base:3 * base + 3]
        shadow = tuple(int(v * 0.82) for v in c)
    fg, sh = nearest(img, item['fg']), nearest(img, shadow) if shadow else None
    text = item['text']
    w = text_width(text)
    x = {'left': x0, 'center': x0 + (x1 - x0 - w) // 2, 'right': x1 - w}[item.get('align', 'left')] + item.get('dx', 0)
    top = y0 + (y1 - y0 - (CAP_BOTTOM - CAP_TOP + 1)) // 2 - CAP_TOP + item.get('dy', 0)
    for pass_, colour in (('ring', ring), (1, sh), (0, fg)):
        if colour is None:
            continue
        offs = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy] if pass_ == 'ring' else [(pass_, pass_)]
        pen = x
        for c in text:
            gx, gy = glyph(c)
            for yy in range(16):
                for xx in range(8):
                    if SHEET.getpixel((gx + xx, gy + yy)) < 128:
                        for ox, oy in offs:
                            X, Y = pen + xx + ox, top + yy + oy
                            if x0 <= X < x1 and y0 <= Y < y1:
                                px[X, Y] = colour
            pen += FONT['widths'][c]
        assert x <= x0 + (x1 - x0) and pen - 1 + (1 if sh is not None else 0) <= x1, f'{text!r} is wider than its box {item["box"]}'
    return img


def overlay(img, name):
    """Lay src/gfx/<name>.png (opaque pixels only) over img, each colour to the palette index that matches it."""
    f = game.REPO / 'src/gfx' / f'{name}.png'
    if not f.exists():
        return img
    over, px = Image.open(f).convert('RGBA'), img.load()
    assert over.size == img.size, f'{f.name} is not {img.size}'
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = over.getpixel((x, y))
            if a:
                px[x, y] = nearest(img, (r, g, b))
    return img


def is_sprite(name):
    return name.count('-') == 2


def sources(rom):
    """id -> original bytes, for pictures and sprite sets."""
    out = dict(images.pictures(rom))
    out.update({n: d for n, *_, d in sprites.sets(rom)})
    return out


def names():
    return list(SPEC) + [f.stem for f in sorted((game.REPO / 'src/gfx').glob('*.png')) if f.stem not in SPEC]


def redrawn(pic, name):
    img = (sprites if is_sprite(name) else images).decode(pic)
    for item in SPEC.get(name, ()):
        item(img) if callable(item) else draw(img, item)
    return overlay(img, name)


def preview(*ids):
    rom = game.ROM.read_bytes()
    pics = sources(rom)
    out = game.REPO / 'reference/gfx/en'
    out.mkdir(parents=True, exist_ok=True)
    for name in ids or names():
        img = redrawn(pics[name], name)
        img.save(out / f'{name}.png')
        img.convert('RGB').resize((img.width * 4, img.height * 4), Image.NEAREST).save(out / f'{name}-x4.png')
        print(name, '->', (out / f'{name}.png').relative_to(game.REPO))


def apply(rom: bytearray):
    """Repack every redrawn picture into free space and point its directory entry at it."""
    pics = sources(bytes(rom))
    nested = {n: (base, k, hdr) for n, base, k, _, hdr, _ in sprites.sets(bytes(rom))}
    where = {}
    for bank in resources.banks(rom):
        for i, rel, start in resources.entries(rom, bank):
            where[f'b{bank[0]:02d}-{i:04d}'] = (start, i, rel)
    free, todo = FREE, names()
    for name in todo:
        if is_sprite(name):
            data = sprites.encode(redrawn(pics[name], name), pics[name])
            base, k, hdr = nested[name]
            blob = hdr + pack(data)
            assert unpack(blob[8:]) == data
        else:
            data = images.encode(redrawn(pics[name], name), pics[name])
            blob = pack(data)
            assert unpack(blob) == data
        assert free + len(blob) <= END, f'{name} does not fit at {free:#x}'
        assert set(rom[free:free + len(blob)]) <= {0, 0xff}, f'{free:#x} is not free'
        rom[free:free + len(blob)] = blob
        if is_sprite(name):
            assert free - base < 1 << 24
            struct.pack_into('<I', rom, base + 4 + 4 * k, (free - base) | 1 << 24)
        else:
            start, i, rel = where[name]
            assert rel & 1, f'{name} is stored raw'
            struct.pack_into('<I', rom, start + 4 * i, (free - start) | 1)
        free = (free + len(blob) + 3) & ~3
    print(f'pictures: {len(todo)} redrawn, {free - FREE} bytes at {FREE:#x}')
    assert free <= END


if __name__ == '__main__':
    {'preview': preview}[sys.argv[1]](*sys.argv[2:])
