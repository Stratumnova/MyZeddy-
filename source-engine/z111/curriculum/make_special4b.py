"""Special 4-byte list (Zed 2026-12-25): 111 rare / very old / complex 4-byte characters, kept apart from the 666.
Built for the byte patterns they give the model, not for how they look. Four groups:
  strangers  one per second byte in use (every possible 'neighbourhood' of 4-byte Unicode), no other byte shared where possible
  siblings   families sharing the first THREE bytes, differing only in the last byte (tests: telling endings apart)
  cousins    families sharing the second byte but not the third (tests: the middle byte decides)
  echoes     pairs sharing ONLY the last byte, everything else different (tests: 'same ending, different character')
Excludes every character already in the full list or the 666. Old scripts are preferred wherever they exist.
Usage: python3 -I make_special4b.py <reference_dir>   -> special4b-111.json (+ .md)"""
import json, sys, random, unicodedata, collections
from pathlib import Path
R = Path(sys.argv[1]); rng = random.Random(26)
fl = json.loads((R / 'full-character-list.json').read_text()); fl = fl if isinstance(fl, list) else [c for v in fl.values() for c in v]
fam = json.loads((R / 'chars666.json').read_text())
known = {c for c in fl if isinstance(c, str)} | {c for v in fam.values() for c in v}
OLD = ('CUNEIFORM', 'EGYPTIAN', 'ANATOLIAN', 'LINEAR', 'PHOENICIAN', 'UGARITIC', 'GOTHIC', 'OLD ', 'RUNIC', 'CYPRIOT', 'AVESTAN',
       'BRAHMI', 'KHAROSHTHI', 'IMPERIAL ARAMAIC', 'LYCIAN', 'LYDIAN', 'CARIAN', 'MEROITIC', 'ELBASAN', 'CAUCASIAN', 'TANGUT',
       'SUMERIAN', 'MAYAN', 'PALMYRENE', 'NABATAEAN', 'HATRAN', 'PSALTER', 'MANICHAEAN', 'SOGDIAN', 'ELYMAIC', 'KHITAN', 'NUSHU',
       'BASSA', 'DUPLOYAN', 'SIGNWRITING', 'BYZANTINE', 'ANCIENT', 'MUSICAL', 'ALCHEMICAL', 'DOMINO', 'MAHJONG', 'TAI XUAN', 'COUNTING ROD')
def ok(c): n = unicodedata.name(c, ''); return n and c not in known and unicodedata.category(c)[0] in 'LSN' and len(set(c.encode()[1:])) == 3
def old(c): return any(k in unicodedata.name(c, '') for k in OLD)
pool = [chr(i) for i in range(0x10000, 0x31350) if ok(chr(i))]
pool.sort(key=lambda c: (not old(c), rng.random()))           # old scripts first, the rest shuffled
by2 = collections.defaultdict(list); by3 = collections.defaultdict(list)
for c in pool: b = c.encode(); by2[b[1]].append(c); by3[b[:3]].append(c)
used = set(); out = []
def take(c, group, note):
    used.add(c); out.append(dict(char=c, bytes=c.encode().hex(' ').upper(), group=group, note=note, name=unicodedata.name(c)))
# 1 strangers: one per second byte, no byte after F0 repeated across the group
seen = set()
for k in sorted(by2):
    c = next((c for c in by2[k] if c not in used and not set(c.encode()[1:]) & seen), None) or next(c for c in by2[k] if c not in used)
    seen |= set(c.encode()[1:]); take(c, 'stranger', 'second byte %02X' % k)
# 2 siblings: 8 families x 4 sharing the first three bytes, old scripts first
fams = [k for k, v in by3.items() if len([c for c in v if c not in used]) >= 4]
fams.sort(key=lambda k: (not old(by3[k][0]), rng.random()))
for k in fams[:8]:
    for c in [c for c in by3[k] if c not in used][:4]: take(c, 'sibling', 'shares %s' % k.hex(' ').upper())
# 3 cousins: 6 families x 4 sharing the second byte, each with a different third byte
cands = [k for k in by2 if len({c.encode()[2] for c in by2[k] if c not in used}) >= 4]
cands.sort(key=lambda k: (not old(by2[k][0]), rng.random()))
for k in cands[:6]:
    got = {}
    for c in by2[k]:
        if c not in used and c.encode()[2] not in got: got[c.encode()[2]] = c
        if len(got) == 4: break
    for c in got.values(): take(c, 'cousin', 'second byte %02X, third differs' % k)
# 4 echoes: pairs sharing only the last byte, until 111
lasts = collections.defaultdict(list)
for c in pool:
    if c not in used: lasts[c.encode()[3]].append(c)
L = sorted(lasts); rng.shuffle(L)
for last in L:
    if len(out) >= 111: break
    a = next((c for c in lasts[last] if c not in used), None)
    b = next((c for c in lasts[last] if c not in used and c != a and not set(c.encode()[1:3]) & set(a.encode()[1:3])), None) if a else None
    if a and b: take(a, 'echo', 'last byte %02X only' % last); take(b, 'echo', 'last byte %02X only' % last)
out = out[:111]
(R / 'special4b-111.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
cnt = collections.Counter(o['group'] for o in out)
lines = ['# Special 4-byte list (111), Zed 2026-12-25', '', 'Separate from the 666. Built for byte patterns, not looks.', '']
for g in ('stranger', 'sibling', 'cousin', 'echo'):
    lines += [f'## {g}s ({cnt[g]})', ''] + [f"- {o['char']}  `{o['bytes']}`  {o['note']}  ({o['name'].title()})" for o in out if o['group'] == g] + ['']
(R / 'special4b-111.md').write_text('\n'.join(lines))
print(dict(cnt), 'total', len(out), '| old-script share %d%%' % (100 * sum(old(o['char']) for o in out) // len(out)),
      '| different second bytes', len({o['bytes'][3:5] for o in out}), '| different last bytes', len({o['bytes'][-2:] for o in out}))
for g in ('stranger', 'sibling', 'cousin', 'echo'):
    print(g + ':', ' '.join([f"{o['char']}({o['bytes']})" for o in out if o['group'] == g][:8]))
