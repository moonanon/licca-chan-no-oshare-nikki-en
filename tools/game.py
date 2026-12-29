"""Everything game-specific. tools/ is otherwise shared with the sister GBA game (Shin Kisekae Monogatari): to port,
copy tools/ and rewrite this file."""
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROM = REPO / 'roms' / '1740 - Licca-Chan no Oshare Nikki (J)(Caravan).gba'
MD5 = '3faf3e72406462a47821172f48f3dc0b'
DATA_BASE = 0x1aa8d4          # resource container
TEXT_BANK = 3                 # bank of DATA holding dialogue
RES = REPO / 'reference' / 'res'
# Label tables (menus, wardrobe, item names): raw entries of this DATA bank, records [len][data][00], walked by index
LABEL_BANK = 5
LABEL_TABLES = (249, 250, 251, 252, 253, 254)
GRID_TABLE = None             # no name entry on a label grid here (Shin: table 5)
FREE = 0x7f0000               # unused ROM space the build writes into (checked at build time)


# The text printer's addresses, used by text/printer.py; `font` is the 12 px font's bus address (Shin keeps it in RAM)
PRINTER = dict(byte_table=0x1a9060, state=0x03000144, number=0x2e124, byte_to_sjis=0x411c, reader=0x3334, lookup=0x2e164,
               typed=0x2e4c, measure=0x10878, measure_back=0x10880,
               price=dict(div=0x1048e, div_was='20f0c7f8', mode=0x105f0, pad=0x105fa, back=0x1061e), typed_return=0x2cba, instant=0x2f86, space=0x2d88, font=0x087ac818,
               strcat=0x10a38, strcat_back=0x10a40, strcpy=0x10a6c, strcpy_back=0x10a74, strcat_old='70b5041c0d1c002c',
               strcat_head='push {r4, r5, r6, lr}; adds r4, r0, #0; adds r5, r1, #0; cmp r4, #0')

# The Me panel's week counter ("4月第1週") is a format string at 0x1a95ee: 0a 02 02 [month number] 01 2e [月] 01 33 [第]
# 0a 01 03 [week number] 01 34 [週]. Same interpreter as Shin's (number op 0x11b9e); see Shin's DATE. Table 249 already
# holds 287 labels, past the one-byte label index, so month labels can't be appended: `inline` makes the hook write the
# month name and `suffix` as bytes. The month's width gets the 0x80 flag, and the three labels become op 05 00 (zero
# spaces, a no-op): "Apr Week 1".
DATE = dict(month_base=0, inline=True, suffix=' Week ', hook=0x11b9e, getvar=0x11884, back=0x11ba8, loop=0x11c26,
            ops={0x1a95ec: ('05010a0202012e01330a01030134', '0504' '0a820205000500' '0a01030500')},   # 05 04: four spaces, past the season icon (five push the week number out)
            # the Plans list rows ("4月1週" built in code at 0x18f70): (site, end, original bytes, a `bx r3` in bl range)
            plans=(0x18f82, 0x18fba, '00990906090f281c0222f7f780fd02358c20287001358e20287001350099c903490f281c0122f7f772fd'
                                     '01358f2028700135542028700135', 0x2e208),
            slot=(0x14d42, 0x14dc2, '2020804638707870bd1c71780131281c0122fbf79cfe01359420287001354e2028700135962028700135da202870013501202870013501'
                  '990906090f281c0222fbf785fe02358c20287001358e2028700135404628700135912028700135e620287001350199c903490f281c0122'
                  'fbf76efe01358f2028700135542028706c70', 0x2e208),
            months=['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'])

# Note Mode's dress-up item names (text/items.py)
ITEMS = dict(block=0x78ccc8, first=80, stride=28)

# The timetable's subject stickers (gfx/stickers.py): the first of 15 streams
STICKERS = 0x7892b0

# System strings (text/system.py), as in Shin's game.py
SYSTEM = dict(lo=0x36800, hi=0x39000, sites_below=DATA_BASE, free=0x7c0000, end=0x7c4000,
              data={0x37360, 0x37cd9, 0x38098, 0x3809a, 0x38338, 0x3833a, 0x3877e})
# The full typing window (text/system.py GRID_ASM): hook sites, and the game's routines it calls
IME = dict(draw=0x26ddc, cursor=0x26984, open=0x273f4, select=0x27602, hold=0x277b8, move=0x2783a, done=0x27cde,
           color=0x1c344, clear=0x1c618, glyph=0x2e164, blit=0x1cd7c, sprite=0x1bf48, insert=0x26bac)
# The profile card's own field editor: font-1 advance site, cursor routine, field setup,
# the one-byte 8x7 font
# Options menu (Note Mode): the cursor's wrap (`edits`: addr, old hex, new hex), handler and help-line tables of u32. Row
# `drop` (the Japanese input tutorial, which teaches an input the English build removed) is taken out.
OPTIONS = dict(edits=[(0x26848, '0220', '0120'), (0x2688e, '0128', '0028')], handlers=0x1aa8c8, notes=0x1aa8a0, n=3, drop=0)
# Single instructions changed in place (text/system.py code_patches): address, old, new.
CODE_PATCHES = [(0x16cd0, '0920', '0c20'),     # Me screen: the outfit name's colour, 9 (the panel's pale blue) -> 12 (white)
                (0x12e92, '7520', '6720')]     # name entry's OK box: the opening mark, 81 75 (corner bracket) -> 81 67 (quote)
# The buffers sentences are joined in: six of 96 bytes inside the script engine's block, with its other data right after them,
# which a long English sentence overwrote. Now six of JOIN_ROOM bytes at the top of EWRAM, 4 KB the heap no longer gets.
JOIN_ROOM = 256
CODE_PATCHES += [
    (0x19d90, '8023db02', 'fc239b02'), (0x1ab14, '8021c902', 'fc218902'),       # both heap set-ups: EWRAM 0x40000 -> 0x3f000 bytes
    (0xfe60, '00b50c4a13681978480040184001c621890040181b1800201870116808780130087012681078052801d900201070181c02bc08476c1b0003',
             '00b50c4a126811780b0208481b18002018700131052900d900211170181c02bc0847c046c046c046c046c04600f00302c046c0466c1b0003')]     # the next buffer
PROFILE_FIELD = dict(advance=0x1d0da, pos=0x20c64, setup=0x21050, font1=0x7bb0c8, page=0x20bb2,
                     rows=((0x20928, '0473', '0173'),                       # ZIP: pitch from r1 (= 1)
                           (0x2099e, '4174082101734173', '4174017308214173')))  # Num.: store pitch before r1 = 8
KANJI = 0x2770a         # where R starts kanji conversion
HALFKEYS = 0x37c20      # the half-width keyboards: kana, digits, letters
# The profile card's kana-font text (text/system.py profile)
PROFILE = dict(kana_font=0xadb9c, labels_font=0x2199a, choice_font=0x20a80, date=0x37df4,
               labels=[0x37e04, 0x37e10, 0x37e24, 0x37e38, 0x37e44, 0x37e50, 0x37e64, 0x37e78],
               choices=[0x37bf8, 0x37bfc, 0x37c00, 0x37c08, 0x37c18])
# The Note Mode printer and the holiday bubble
NOTE = dict(bubble=0x1ec0e, bubble_was='13f059fb', spare=0x2e16c, spare_was='0801401801494018', lookup=None,      # (0x2e164 is the printer's own lookup)
            advance=0x1cd14, advance_was='307b337ac0183072317a', font=0x087ac818,
            index=0x2e124, skip_to=0x1cbdc, draw=0x1cccc, dispatch=0x1cc0c, dispatch_was='5ed8381c0a380d28', table=0x0801cc24)
# Fixed-size buffers the game writes digits into ({address: (most bytes, {offset: placeholders})}) and measured windows
# ({address: (width px, start x)}), both mapped from Shin's by the identical Japanese string
BOX_EXTRA = {0x37d50: (224, 0), 0x38314: (224, 0)}     # hint bars whose Japanese differs from Shin's
FIXED = {0x377a8: (69, {24: 4, 34: 2, 45: 4, 55: 2}), 0x37e98: (10, {}), 0x37fb8: (8, {}), 0x38060: (54, {22: 3})}
BOX = {0x36ac6: (240, 0), 0x370a0: (176, 0), 0x3738c: (208, 0), 0x37418: (184, 0), 0x37464: (184, 0), 0x374b4: (80, 0), 0x375ec: (240, 0), 0x375f8: (240, 0), 0x37604: (240, 0), 0x37610: (240, 0), 0x37620: (240, 0), 0x3762c: (240, 0), 0x37638: (240, 0), 0x37644: (240, 0), 0x37650: (240, 0), 0x37658: (240, 0), 0x37664: (240, 0), 0x37670: (240, 0), 0x3767c: (240, 0), 0x37688: (240, 0), 0x37698: (240, 0), 0x376a4: (240, 0), 0x376ac: (240, 0), 0x376b4: (240, 0), 0x376c0: (240, 0), 0x376d0: (240, 0), 0x376d8: (240, 0), 0x376ec: (240, 0), 0x376fc: (240, 0), 0x37708: (240, 0), 0x3771c: (224, 0), 0x3779c: (96, 48), 0x377a8: (144, 0), 0x378a4: (88, 0), 0x378ac: (88, 0), 0x378b8: (88, 0), 0x378c0: (88, 0), 0x378c8: (88, 0), 0x378d4: (88, 0), 0x378dc: (88, 0), 0x378ec: (88, 0), 0x378f8: (88, 0), 0x37900: (88, 0), 0x37910: (88, 0), 0x37918: (88, 0), 0x37920: (88, 0), 0x37928: (88, 0), 0x37934: (88, 0), 0x37954: (136, 0), 0x37cdc: (224, 0), 0x37d2c: (224, 0), 0x37d6c: (224, 0), 0x37d88: (224, 0), 0x37ea4: (176, 0), 0x380dc: (24, 0), 0x380e4: (24, 0), 0x38104: (224, 4), 0x381c8: (224, 4), 0x38298: (144, 0), 0x382c8: (80, 0), 0x385ac: (176, 4), 0x38620: (176, 4), 0x38688: (176, 4), 0x386bc: (144, 0), 0x38780: (184, 0), 0x387d8: (184, 0), 0x38810: (184, 0), 0x3886c: (144, 0)}
BOX.update(BOX_EXTRA)

# tools/emu/playall.py: {name: (drive.py words from power-on, drive.py options)}
RUNS = {
    'boot-new': ('start a a a a start ' + 'a ' * 60 + 'r none a none a none b none right a none b none right a none b b none down a none b down a none',
                 '--every 45 --wait 300 --hold 8'),    # New Game: intro to the first morning, then the R menu (Me, Plans, Memo, Log)
    'boot-diary': ('start none none down a none none a none a a none b b down a none a a b b right a none a a',
                   '--every 60 --wait 600 --hold 8'),                                        # Diary Mode
}

# Leftover debug menu, the same as Shin's: the code below, in Licca's room, adds a fourth item to
# the R menu, the last one, which opens the debug menu. drive.py routes: (presses, verified, what).
ROUTES = {
    'debug_on': ('b,a,b,a,left,down,down,right,up,b,select', True, 'secret code in the room (use --every 20): debug flag on'),
    'debug_menu': ('b,a,b,a,left,down,down,right,up,b,select,none,none,r,none,none,up,a', True,
                   'from the room: code, R menu, last item -> the debug menu (use --every 20)'),
}

# Event jump (debug menu > Events > EVTNO): state EVENT_STATE has the cursor on EVTNO (box
# not open). A opens the box at 19; Right/Left = +/-1 (Left from 19 wraps to 200), Down/Up = +/-10, range 19..200; A sets
# it, Down + A presses GO. playall.py plays each event.
EVENT_STATE = 'evtno'
EVENTS = range(19, 201)


def event_presses(n, reading=150):
    """Buttons from EVENT_STATE to event n, then A through the scene (A also takes a choice's first answer)."""
    tens, ones = divmod(n - 19, 10)
    return ['none', 'a', 'none'] + ['down'] * tens + ['right'] * ones + ['a', 'none', 'down', 'a'] + ['a', 'none'] * (reading // 2)
