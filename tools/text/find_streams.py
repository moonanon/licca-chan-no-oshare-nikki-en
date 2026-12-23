#!/usr/bin/python3 -I
"""Scan the ROM for BPE streams: header [csize][dsize] whose decompression ends exactly at csize and yields dsize bytes.
Writes reference/text/streams.json: [{offset, csize, dsize}] (reference/ is gitignored)."""
import json, pathlib, struct, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from bpe import unpack
repo = pathlib.Path(__file__).resolve().parents[2]
rom = next((repo / 'roms').glob('*.gba')).read_bytes()
found = []
for p in range(0x40000, len(rom) - 16, 4):
    cs, ds = struct.unpack_from('<II', rom, p)
    if not (16 <= cs <= 0x30000 and cs < ds * 2 and ds <= 0x60000 and p + 8 + cs <= len(rom)): continue
    if rom[p + 8] == 0 and rom[p + 9] == 0: continue
    try: out, q, d = unpack(rom, p)
    except (IndexError, ValueError): continue
    if len(out) == ds and q == p + 8 + cs: found.append({'offset': p, 'csize': cs, 'dsize': ds})
(repo / 'reference/text').mkdir(parents=True, exist_ok=True)
(repo / 'reference/text/streams.json').write_text(json.dumps(found))
print(len(found), 'streams')
