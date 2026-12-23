"""This game's picture redraws: SPEC (picture or sprite-set id -> lettering to draw, see redraw.py) and the free ROM range
they are packed into. The only game-specific file of the redraw tool. Word art (title logo, title menu) is drawn here
with letter.py in each picture's own palette indices."""
from letter import chunky, grow, mask, notches, paint, pen, shift, size, stamp

FREE, END = 0x7e8000, 0x7f0000            # redrawn pictures go here (printer code 0x7e0000, label tables 0x7f0000)
WHITE, YELLOW = (255, 255, 255), (255, 247, 0)


# --- title screen (sprite sets in the nested container b05-0259) -----------------------------------------------------

def title_logo(img):
    """b05-0259-0, 136x72: the oval keeps its rim and flowers; the lettering is cleared to cream (10) and redrawn as the
    original is built: a big slanted "Licca's" whose strokes run red (1), pink (5), light pink (4) from left to right,
    over "Fashion Diary" in red (1), both on white (11) with a soft rose edge (15, 2)."""
    px = img.load()
    paint(img, {(x, y) for y in range(9, 61) for x in range(22, 113)
                if ((x - 67.5) / 62) ** 2 + ((y - 35.5) / 30.5) ** 2 < 1}, 10)
    big, faint = pen("Licca's", 2.0, 2.2, 5, 2, slant=0.2)
    low = chunky('Fashion Diary', 'big')[0]
    x0, x1 = min(x for x, _ in big), max(x for x, _ in big)
    dx = round(67.5 - (x0 + x1) / 2)
    big, faint = shift(big, dx, 14), shift(faint, dx, 14)
    low = shift(low, round(67.5 - size(low)[0] / 2), 44)
    both = big | low
    paint(img, grow(both, 4), 15)
    paint(img, grow(both, 3), 2)
    paint(img, grow(both, 2), 11)
    paint(img, faint, 15)
    for x, y in big:
        left = next(k for k in range(1, 60) if (x - k, y) not in big)
        right = next(k for k in range(1, 60) if (x + k, y) not in big)
        px[x, y] = 1 if left == 1 else 4 if right <= 2 else 5
    paint(img, notches(low), 6)
    paint(img, low, 1)


def word(text, fill, rings, sz=13, bands=None, stretch=1.0, spacing=0):
    """Sprite word art in Mali: clear the set to transparent (0) and draw text centred."""
    def draw(img):
        paint(img, {(x, y) for y in range(img.height) for x in range(img.width)}, 0)
        m = mask(text, sz, spacing, stretch)
        w, h = size(m)
        r = max((r for _, r in rings), default=0)
        assert w + 2 * r <= img.width and h + 2 * r <= img.height, f'{text!r} is {w}x{h} (+{r}) for {img.size}'
        stamp(img, m, (img.width - w) // 2, (img.height - h) // 2, fill, rings, bands)
    return draw


# home menu buttons: purple-outlined white words (Mali) over a blob, pink (0300-0303) or, when selected, orange (0304-0307).
# The lettering hides much of the blob, so it is redrawn whole: first row, then the first and last column of each row.
PINK = (4, [(30, 36), (28, 38), (26, 40), (24, 41), (23, 41), (22, 42), (22, 42), (21, 43), (21, 43), (20, 43), (20, 43),
            (20, 42), (19, 42), (19, 42), (19, 41), (19, 41), (19, 40), (20, 40), (20, 39), (21, 38), (22, 37), (23, 35),
            (25, 33)], 7, 6)                             # fill, softer fill at the edge
ORANGE = (1, [(32, 37), (28, 41), (26, 43), (24, 44), (23, 45), (21, 46), (20, 47), (19, 48), (19, 48), (18, 48), (17, 48),
              (17, 48), (16, 48), (16, 48), (16, 48), (16, 48), (15, 47), (15, 47), (15, 47), (15, 46), (15, 46), (15, 45),
              (16, 44), (16, 43), (17, 42), (18, 41), (19, 39), (21, 37), (22, 35), (25, 32)], 12, 13)


def button(blob, *lines):
    top, spans, fill, soft = blob

    def draw(img):
        area = {(x, top + k) for k, (x0, x1) in enumerate(spans) for x in range(x0, x1 + 1)}
        around = lambda p, s: sum((p[0] + dx, p[1] + dy) in s for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))  # noqa: E731
        body = {p for p in area if around(p, area) == 4}
        paint(img, {(x, y) for y in range(img.height) for x in range(img.width)}, 0)
        paint(img, area, 5)
        paint(img, body, fill)
        paint(img, {p for p in body if around(p, body) <= 2}, soft)
        ms = [mask(line, 12 if len(lines) > 1 else 14, spacing=1) for line in lines]
        y = round(14.5 - sum(size(m)[1] for m in ms) / 2)
        for m in ms:
            stamp(img, m, round((img.width - size(m)[0]) / 2), y, 15, [(10, 1), (9, 2)])
            y += size(m)[1]
    return draw


def oval(text, ring, soft, dark, light):
    """A friend's name oval (64x32): the lettering covers the top half. The outline there is the bottom half's mirror
    image, the light part inside is an ellipse set a little right and down, as below the lettering."""
    def draw(img):
        px, pal = img.load(), img.getpalette()
        near = lambda c: min(range(1, 16), key=lambda i: sum((pal[3 * i + k] - c[k]) ** 2 for k in range(3)))  # noqa: E731
        for y in range(17):
            row = [px[x, 31 - y] for x in range(64)]
            body = [x for x in range(64) if row[x]]
            for x in range(64):
                rim = x in (body[0], body[-1]) if body else False
                inner = ((x - 34.5) / 20.5) ** 2 + ((y - 18) / 13.0) ** 2 <= 1
                px[x, y] = 0 if not row[x] else row[body[0]] if rim else light if inner else dark
        pts, w = chunky(text)
        pts = shift(pts, (64 - w) // 2, 4)
        paint(img, grow(pts, 1), near(ring))
        paint(img, notches(pts), near(soft))
        paint(img, pts, near((255, 255, 255)))
    return draw


def label(text, at, clear, base, ring, soft, ink, face='small'):
    """Chunky label on a flat panel: clear the box to `base`, then the text (cap line at `at`), indices as given."""
    def draw(img):
        x0, y0, x1, y1 = clear
        paint(img, {(x, y) for y in range(y0, y1) for x in range(x0, x1)}, base)
        pts, w = chunky(text, face)
        pts = shift(pts, (img.width - w) // 2 if at[0] is None else at[0], at[1])
        ringed = grow(pts, 1)
        assert all(x0 <= x < x1 and y0 <= y < y1 for x, y in ringed), f'{text!r} leaves its panel'
        paint(img, ringed, ring)
        paint(img, notches(pts), soft)
        paint(img, pts, ink)
    return draw


def disc(text, cy, r, fill, edge):
    """Wardrobe tab (Casual/Special, 64x32): a round blob behind Mali words, like the home menu buttons. The blob is a
    disc centred at (31.5, cy); the words are chunky white (1) letters with a dark purple (8) then purple (7) ring
    (Mali at this size closes the counters: "Casual" read "Ca8ual")."""
    def draw(img):
        paint(img, {(x, y) for y in range(img.height) for x in range(img.width)}, 0)
        area = {(x, y) for y in range(img.height) for x in range(img.width) if (x - 31.5) ** 2 + (y - cy) ** 2 <= r * r}
        paint(img, area, edge)
        paint(img, {(x, y) for x, y in area if (x - 31.5) ** 2 + (y - cy) ** 2 <= (r - 1.2) ** 2}, fill)
        pts, w = chunky(text, gap=2)
        assert w + 4 <= img.width, f'{text!r} is {w} px'
        pts = shift(pts, (img.width - w) // 2, round(17 - size(pts)[1] / 2))
        paint(img, grow(pts, 2), 7)
        paint(img, grow(pts, 1), 8)
        paint(img, notches(pts), 5)
        paint(img, pts, 1)
    return draw


def strip(text, box, base, ink, ring=None, soft=None, drop=None, face='small', dy=0, gap=1):
    """A title strip drawn across joined 32 px pieces: `box` (x0, y0, x1, y1) is the lettering area on the joined strip.
    Returns draw(offset) for the piece whose left edge sits at `offset`; each piece clears its part of the box and draws
    its part of the words."""
    x0, y0, x1, y1 = box
    pts, w = chunky(text, face, gap)
    h = size(pts)[1]
    pts = shift(pts, x0 + (x1 - x0 - w) // 2, y0 + (y1 - y0 - h) // 2 + dy)
    inside = {p for p in grow(pts, 1)} if ring is not None else pts
    assert all(x0 <= x < x1 and y0 <= y < y1 for x, y in inside | (shift(pts, 1, 1) if drop else set())), f'{text!r}'

    def part(offset):
        def draw(img):
            mine = lambda s: shift(s, -offset, 0)  # noqa: E731
            paint(img, mine({(x, y) for y in range(y0, y1) for x in range(x0, x1)}), base)
            if drop is not None:
                paint(img, mine(shift(pts, 1, 1)), drop)
            if ring is not None:
                paint(img, mine(grow(pts, 1)), ring)
            if soft is not None:
                paint(img, mine(notches(pts)), soft)
            paint(img, mine(pts), ink)
        return draw
    return part


PLANS = strip('Plans', (9, 2, 49, 14), 15, 11, soft=13)
MEMO = strip('Memo', (9, 2, 40, 14), 5, 9, soft=7)
ITEMS = strip('Items', (12, 2, 71, 14), 5, 9, ring=3, soft=4)
WARDROBE = strip('Wardrobe', (2, 2, 77, 14), 10, 1, drop=15, gap=2)    # three pieces: 0368, 0369, 0370 (16 px)

RED, GREEN =((197, 8, 82), (255, 197, 222), 11, 7), ((8, 99, 16), (132, 197, 173), 1, 2)   # ring, soft, dark, light
NAMES = [(315, 'Izumi', RED), (316, 'Moe', RED), (317, 'Nanami', RED), (318, 'Mii', RED),
         (319, 'Kakeru', GREEN), (320, 'Isamu', GREEN), (321, 'Charles', GREEN)]


def plain(box, text, **kw):
    return dict(box=box, text=text, fill=None, align='center', **kw)


def pill(text):
    """Stat pill: white letters ringed in the pill's border colour, softened with its own middle tone."""
    def draw(img):
        px, pal = img.load(), img.getpalette()
        ring, base = px[40, 3], px[100, 11]
        mid = [(pal[3 * ring + k] + 255) // 2 for k in range(3)]
        soft = min(range(1, 16), key=lambda i: sum((pal[3 * i + k] - mid[k]) ** 2 for k in range(3)))
        label(text, (17, 7), (13, 6, 107, 18), base, ring, soft, 15)(img)
    return draw


CREDIT_SHADOW = (74, 74, 74)
PILLS = [(308, 'Stamina'), (309, 'Beauty'), (310, 'Smarts'), (311, 'Singing'), (312, 'Dance'), (313, 'Cooking')]
CREDITS = [(259, 'Director'), (260, 'Planning/Scenario'), (261, 'Program'), (262, 'Program'), (263, 'Program'),
           (264, 'Script'), (265, 'Graphic Design'), (266, 'Graphic Design'), (267, 'Graphic Design'),
           (268, 'Graphic Design'), (269, 'Graphic Design'), (270, 'Sound'), (271, 'Producer'),
           (272, 'Executive Producer'), (273, 'Produced & Published by')]
CREDIT_W = {259: 80, 260: 96, 261: 160, 262: 80, 263: 80, 264: 80, 265: 144, 266: 144, 267: 144, 268: 144, 269: 208,
            270: 208, 271: 96, 272: 176, 273: 208}
MENU = dict(fill=8, rings=[(14, 1)], bands=[(7, 7)], sz=12)     # orange-yellow, red edge, a warmer lower half
SPEC = {
    **{f'b02-{n:04d}': [oval(t, *c)] for n, t, c in NAMES},
    'b05-0259-0': [title_logo],
    'b05-0259-1': [word('Press Start', 8, [(1, 1), (2, 2)], sz=15, bands=[(8, 9)], stretch=1.1, spacing=1)],
    'b05-0259-3': [word('New Game', **MENU)],
    'b05-0259-4': [word('Continue', **MENU)],
    'b05-0259-5': [word('Diary Mode', **MENU)],
    **{f'b02-{i:04d}': [button(PINK if i < 304 else ORANGE, *t)] for i, t in (
        (300, ['Status']), (301, ['Items']), (302, ['Fashion', 'Check']), (303, ['Back']),
        (304, ['Status']), (305, ['Items']), (306, ['Fashion', 'Check']), (307, ['Back']))},
    **{f'b02-{i:04d}': [pill(t)] for i, t in PILLS},
    'b02-0364': [disc('Casual', 15.5, 13.6, 12, 11)], 'b02-0365': [disc('Casual', 16, 12.6, 9, 6)],
    'b02-0366': [disc('Special', 15.5, 13.6, 12, 11)], 'b02-0367': [disc('Special', 16, 12.6, 9, 6)],
    'b02-0341': [PLANS(0)], 'b02-0342': [PLANS(32)], 'b02-0344': [MEMO(0)], 'b02-0345': [MEMO(32)],
    'b02-0352': [ITEMS(0)], 'b02-0353': [ITEMS(32)], 'b02-0354': [ITEMS(64)], 'b02-0368': [WARDROBE(0)], 'b02-0369': [WARDROBE(32)], 'b02-0370': [WARDROBE(64)],
    'b02-0314': [label('Friends', (17, 9), (13, 7, 80, 20), 5, 1, 3, 8)],
    **{f'b02-{i:04d}': [label(f'Diary {i - 333}', (None, 4), (4, 3, 92, 18), 7, 1, 4, 8, 'big')] for i in range(334, 338)},
    # staff credits: the role line is redrawn, the names stay
    **{f'b02-{i:04d}': [plain((0, 0, CREDIT_W[i], 15), t, fg=WHITE, shadow=CREDIT_SHADOW, dy=-1)] for i, t in CREDITS},
}
