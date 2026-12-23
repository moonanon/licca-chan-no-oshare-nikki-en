#!/usr/bin/python3
"""Speaker name plates and the town map's place-name tooltips: OBJ sprite sets in the master resource table's group 1.
Each is blanked, widened (plates 48 -> 64 px keeping the left edge,
tooltips 72 -> 80 px keeping the centre) and lettered in the chunky pixel letters, at build time from the player's ROM.

  plates.py preview     reference/gfx/en/plates.png (every plate and tooltip, x3)
  from plates import apply; apply(rom)     (build.py)

The group is rebuilt in free ROM at AT (the master table's 24-bit offset reaches it); dialogue stops below it."""
import struct
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / 'text')]
import game  # noqa: E402
import sprites  # noqa: E402
from letter import chunky, notches, paint, shift  # noqa: E402
from bpe_pack import pack, unpack  # noqa: E402

# table address -> (end of its span, new width, keep 'left' or 'centre', {entry: English})
PLATE, PLACE = (64, 'left'), (96, 'centre')       # the widest each may grow
TABLES = {
    0x6f8d48: (0x6f9c7c, *PLATE, {1: 'Izumi', 2: 'Moe', 3: 'Nanami', 4: 'Mii', 5: 'Kakeru', 6: 'Isamu', 7: 'Charles',
                                  8: 'Mama', 9: 'Papa', 10: 'Helene', 11: 'Alice', 12: 'Ogata', 13: 'Hina', 14: 'Clerk',
                                  15: 'Clerk'}),
    0x6f9c7c: (0x6facac, *PLATE, {0: 'Clerk', 1: 'Clerk', 2: 'Clerk', 3: 'Desk', 4: 'Passerby', 5: 'Passerby',
                                  6: 'Passerby', 7: 'Passerby', 8: 'Passerby', 9: 'Teacher', 10: 'Teacher', 11: 'Teacher',
                                  12: 'Teacher', 13: 'Teacher', 14: 'Instructor', 15: 'Waitress'}),
    0x6facac: (0x6fb31c, *PLATE, {0: 'Attendant', 1: 'Everyone', 2: '???', 3: 'Camera', 4: 'Hatena', 5: 'Munakata'}),
    0x6fb31c: (0x6fc668, *PLACE, {0: 'Beauty Salon', 1: 'Idol Cafe', 3: 'Bookshop', 4: 'CD Shop', 5: 'Mini Mart',
                                  6: 'White Angel', 7: 'Cooking Class', 8: 'Central Park', 9: 'Library',
                                  11: 'JEWEL', 12: 'Sweet Bambini', 13: 'Flower Class', 14: 'Piano Class'}),
    0x6fc668: (0x6fd2f0, *PLACE, {0: 'Dance Class', 1: 'St. Michael', 2: 'Fitness Gym', 3: 'Sunflower',
                                  4: 'Phone Box', 5: 'Station', 6: 'Tennis Court', 7: 'Miracle★Machine', 8: 'Kiosk'}),
}
EDGE, TOP, ROWS = 4, 3, (3, 13)        # frame columns each side; first ink row; the interior rows


def stream(rom, a):
    n, size = struct.unpack_from('<II', rom, a)
    return bytes(sprites.expand(rom, a + 8, n)[0][:size])


def entries(rom, table, end):
    """[stream address] of each entry. The slot count is the first entry's offset in words, times two; a slot that
    does not hold a stream inside the table's span (padding) is left out."""
    out = []
    for k in range(struct.unpack_from('<H', rom, table)[0] * 2):
        a = table + 4 * struct.unpack_from('<H', rom, table + 2 * k)[0]
        n, size = struct.unpack_from('<II', rom, a)
        if not (a + 8 + n <= end and 0 < n < 0x4000 and 0 < size < 0x10000):
            break
        out.append(a)
    return out


def redrawn(d, text, width, keep):
    """(new sprite set bytes, its picture)."""
    img = sprites.decode(d)
    old = img.width
    px = img.load()
    fill = px[EDGE, 8]
    for x in range(EDGE, old - EDGE):
        for y in range(*ROWS):
            px[x, y] = fill
    pal = img.getpalette()[:48]
    rgb = lambda i: pal[3 * i:3 * i + 3]  # noqa: E731
    near = lambda c: min(range(1, 16), key=lambda i: sum((a - b) ** 2 for a, b in zip(rgb(i), c)))  # noqa: E731
    # the narrowest plate that holds the name: as it is, widened, then (long names) with the letters closer together
    tries = [(old, 1)] + [(x, 1) for x in range(old + 8, width + 1, 8)] + [(x, 0) for x in range(old + 8, width + 1, 8)]
    for width, gap in tries:
        ink, w = chunky(text, gap=gap)
        if w <= width - 2 * EDGE - 2:
            break
    else:
        raise AssertionError(f'{text!r} is {w} px, too wide for {width}')
    big = Image.new('P', (width, 16))
    big.putpalette(img.getpalette())
    big.paste(img.crop((0, 0, old // 2, 16)), (0, 0))
    for x in range(old // 2, width - old // 2):
        big.paste(img.crop((old // 2 - 1, 0, old // 2, 16)), (x, 0))
    big.paste(img.crop((old // 2, 0, old, 16)), (width - old // 2, 0))

    ink = shift(ink, (width - w) // 2, TOP + (1 if not any(y > 7 for _, y in ink) else 0))
    base = rgb(fill)
    paint(big, shift(ink, 1, 1), near([v * 55 // 100 for v in base]))
    paint(big, notches(ink), near([(v + 255) // 2 for v in base]))
    paint(big, ink, near((255, 255, 255)))

    pieces, pal_at = sprites.parse(d)
    x0 = min(x for _, _, x, _ in pieces)
    y0 = min(y for _, _, _, y in pieces)
    left = x0 if keep == 'left' else x0 - (width - old) // 2
    cuts = [(32, 6)] * (width // 32) + [(16, 1)] * (width % 32 // 16) + [(8, 8)] * (width % 16 // 8)   # (px, OAM code)
    data = bytearray([len(cuts), 1]) + struct.pack('<H', 4 + 8 * len(cuts))
    x = tile = 0
    for w, code in cuts:
        data += struct.pack('<BBHBBbb', w // 4, 0, tile, 0, code, left + x, y0)
        x, tile = x + w, tile + w // 4
    data += d[pal_at:pal_at + 32]
    out, x = big.load(), 0
    for w, code in cuts:
        for t in range(w // 4):
            for y in range(8):
                for xx in range(0, 8, 2):
                    X, Y = x + t % (w // 8) * 8 + xx, t // (w // 8) * 8 + y
                    data.append(out[X, Y] & 15 | (out[X + 1, Y] & 15) << 4)
        x += w
    assert sprites.parse(bytes(data)), 'not a sprite set'
    return bytes(data), big


MASTER, GROUP, AT = 0x6f8bec, 1, 0xfe0000      # the master resource table, its group of plates, where the new copy goes


def apply(rom: bytearray):
    """Rebuild the whole group in free ROM: its header, each table's slots, then the entries (unchanged ones as they
    were, redrawn ones repacked), and point the master table's group entry at it. In place there is no room: our
    packer is a little worse than the original and wider plates take more tiles."""
    word = struct.unpack_from('<I', rom, MASTER + 4 + 4 * GROUP)[0]
    group, count = MASTER + (word & 0xffffff), word >> 24
    tables = [group + 4 * struct.unpack_from('<H', rom, group + 4 * j + 2)[0] for j in range(count)]
    assert sorted(tables) == sorted(TABLES), 'group 1 is not the plate tables'
    out = bytearray(rom[group:group + 4 * count])
    done = 0
    for j, table in enumerate(tables):
        end, width, keep, names = TABLES[table]
        ent = entries(bytes(rom), table, end)
        out += bytes(-len(out) % 4)
        struct.pack_into('<H', out, 4 * j + 2, len(out) // 4)
        start, slots = len(out), struct.unpack_from('<H', rom, table)[0] * 2
        out += bytes(rom[table:table + 2 * slots]) + bytes(-2 * slots % 4)
        at = {}
        for k, a in enumerate(ent):
            n = struct.unpack_from('<I', rom, a)[0]
            blob = bytes(rom[a:a + 8 + n])
            if k in names:
                data = redrawn(stream(bytes(rom), a), names[k], width, keep)[0]
                packed = pack(data)
                assert unpack(packed) == data
                blob = packed                       # pack() writes the [packed size][size] header itself
                done += 1
            if blob not in at:
                out += bytes(-len(out) % 4)
                at[blob] = len(out)
                out += blob
            struct.pack_into('<H', out, start + 2 * k, (at[blob] - start) // 4)
    assert len(rom) >= AT + len(out) and set(rom[AT:AT + len(out)]) <= {0, 0xff}, f'{AT:#x} is not free'
    rom[AT:AT + len(out)] = out
    struct.pack_into('<I', rom, MASTER + 4 + 4 * GROUP, count << 24 | (AT - MASTER))
    print(f'name plates and tooltips: {done} redrawn, group {GROUP} moved to {AT:#x} ({len(out)} bytes)')


def preview():
    rom = game.ROM.read_bytes()
    pics = []
    for table, (end, width, keep, names) in TABLES.items():
        ent = entries(rom, table, end)
        for k, text in names.items():
            pics.append(redrawn(stream(rom, ent[k]), text, width, keep)[1])
    cols = 4
    sheet = Image.new('RGB', (cols * 100, 20 * ((len(pics) + cols - 1) // cols)), (60, 60, 60))
    for i, p in enumerate(pics):
        sheet.paste(p.convert('RGB'), (i % cols * 100 + 2, i // cols * 20 + 2))
    out = game.REPO / 'reference/gfx/en/plates.png'
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(out)
    print('->', out)


if __name__ == '__main__':
    {'preview': preview}[sys.argv[1]]()
