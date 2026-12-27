"""Special 2-byte and 3-byte lists (Zed 2026-12-25): 111 each, rare / old / complex, kept apart from the 666 and the full list,
built the same way as special4b-111 for the byte patterns they give the model:
  strangers  alone in their neighbourhood (2b: the lead byte; 3b: the first two bytes), other bytes not repeated where possible
  siblings   families sharing every byte but the last (tests: telling endings apart); 2b: 10 strangers + 10 families x 4, because 2b has only 30 lead bytes
  cousins    3b only: same lead byte, different second byte (tests: the middle byte decides)
  echoes     pairs sharing ONLY the last byte (tests: same ending, different character)
3b avoids the crowded E2 symbol area and leaves out private-use and unassigned code points. Old scripts first.
Usage: python3 -I make_special23.py <reference_dir>  -> special2b-111.json/.md, special3b-111.json/.md"""
import json, sys, random, unicodedata, collections
from pathlib import Path
R = Path(sys.argv[1])
fl = json.loads((R / 'full-character-list.json').read_text()); fl = fl if isinstance(fl, list) else [c for v in fl.values() for c in v]
fam = json.loads((R / 'chars666.json').read_text())
known = {c for c in fl if isinstance(c, str)} | {c for v in fam.values() for c in v}
known |= {o['char'] for o in json.loads((R / 'special4b-111.json').read_text())}
OLD = ('COPTIC', 'ARMENIAN', 'HEBREW', 'SYRIAC', 'THAANA', 'NKO', 'SAMARITAN', 'MANDAIC', 'GREEK', 'CYRILLIC', 'RUNIC', 'OGHAM',
       'ETHIOPIC', 'CHEROKEE', 'TIFINAGH', 'GLAGOLITIC', 'YI ', 'VAI', 'BAMUM', 'TIBETAN', 'MONGOLIAN', 'OLD', 'ANCIENT', 'BRAILLE',
       'CANADIAN SYLLABICS', 'HANGUL', 'KHMER', 'MYANMAR', 'GEORGIAN', 'LISU', 'BUGINESE', 'BALINESE', 'JAVANESE', 'SUNDANESE',
       'BATAK', 'LEPCHA', 'OL CHIKI', 'BOPOMOFO', 'KANBUN', 'CJK', 'HIRAGANA', 'KATAKANA', 'TAI', 'CHAM', 'SAURASHTRA', 'KAYAH',
       'REJANG', 'PHAGS', 'SYLOTI', 'MEETEI', 'TAGALOG', 'HANUNOO', 'BUHID', 'TAGBANWA', 'LIMBU', 'NEW TAI', 'ARABIC', 'DEVANAGARI')
def old(c): return any(k in unicodedata.name(c, '') for k in OLD)
def build(n, rng):
    lo, hi = (0x80, 0x800) if n == 2 else (0x800, 0x10000)
    def ok(c):
        b = c.encode()
        if len(b) != n or c in known or not unicodedata.name(c, '') or unicodedata.category(c)[0] not in 'LSN': return False
        if n == 3 and b[0] == 0xE2: return False                      # leave the crowded symbol area to the 666
        return len(set(b[1:])) == n - 1
    pool = [chr(i) for i in range(lo, hi) if not 0xD800 <= i <= 0xDFFF and ok(chr(i))]
    pool.sort(key=lambda c: (not old(c), rng.random()))
    hood = (lambda c: c.encode()[:1]) if n == 2 else (lambda c: c.encode()[:2])
    key = lambda c: c.encode()[:n - 1]
    byh = collections.defaultdict(list); byk = collections.defaultdict(list); byl = collections.defaultdict(list)
    for c in pool: byh[hood(c)].append(c); byk[key(c)].append(c); byl[c.encode()[0]].append(c)
    used = set(); out = []
    def take(c, g, note): used.add(c); out.append(dict(char=c, bytes=c.encode().hex(' ').upper(), group=g, note=note, name=unicodedata.name(c)))
    # strangers: one per neighbourhood, later bytes not repeated where possible
    seen = set(); hoods = sorted(byh); rng.shuffle(hoods); want_s = 31 if n == 3 else 10   # 2b has only 30 lead bytes: 10 strangers, the rest for families
    for h in hoods:
        if len([o for o in out if o['group'] == 'stranger']) >= want_s: break
        c = next((c for c in byh[h] if not set(c.encode()[len(h):]) & seen), None) or byh[h][0]
        seen |= set(c.encode()[len(h):]); take(c, 'stranger', 'alone in %s' % h.hex(' ').upper())
    strange_h = {hood(o['char']) for o in out}
    # siblings: 8 families x 4 sharing every byte but the last, from neighbourhoods not used by strangers
    ks = [k for k, v in byk.items() if (k if n == 2 else k[:2]) not in strange_h and len([c for c in v if c not in used]) >= 4]
    ks.sort(key=lambda k: (not old(byk[k][0]), rng.random()))
    for k in ks[:8 if n == 3 else 10]:
        for c in [c for c in byk[k] if c not in used][:4]: take(c, 'sibling', 'shares %s' % k.hex(' ').upper())
    # cousins (3b): 6 families x 4, same lead byte, different second byte, away from stranger and sibling neighbourhoods
    if n == 3:
        busy = strange_h | {hood(o['char']) for o in out}
        leads = [l for l in byl if len({c.encode()[1] for c in byl[l] if c not in used and hood(c) not in busy}) >= 4]
        leads.sort(key=lambda l: (not old(byl[l][0]), rng.random()))
        for l in leads[:6]:
            got = {}
            for c in byl[l]:
                if c not in used and hood(c) not in busy and c.encode()[1] not in got: got[c.encode()[1]] = c
                if len(got) == 4: break
            for c in got.values(): take(c, 'cousin', 'lead %02X, second byte differs' % l)
    # echoes: pairs sharing only the last byte, until 111
    lasts = collections.defaultdict(list)
    for c in pool:
        if c not in used: lasts[c.encode()[-1]].append(c)
    L = sorted(lasts); rng.shuffle(L)
    for rnd in range(3):
        for last in L:
            if len(out) >= 111: break
            a = next((c for c in lasts[last] if c not in used), None)
            b = next((c for c in lasts[last] if a and c not in used and c != a and not set(c.encode()[:-1]) & set(a.encode()[:-1])), None)
            if a and b: take(a, 'echo', 'last byte %02X only' % last); take(b, 'echo', 'last byte %02X only' % last)
    while len(out) < 111:                                             # odd number left: one more stranger-like pick
        take(next(c for c in pool if c not in used), 'echo', 'filler')
    return out[:111]
for n in (2, 3):
    out = build(n, random.Random(26 + n))
    (R / f'special{n}b-111.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
    cnt = collections.Counter(o['group'] for o in out)
    lines = [f'# Special {n}-byte list (111), Zed 2026-12-25', '', 'Separate from the 666. Built for byte patterns, not looks.', '']
    for g in ('stranger', 'sibling', 'cousin', 'echo'):
        if cnt[g]: lines += [f'## {g}s ({cnt[g]})', ''] + [f"- {o['char']}  `{o['bytes']}`  {o['note']}  ({o['name'].title()})" for o in out if o['group'] == g] + ['']
    (R / f'special{n}b-111.md').write_text('\n'.join(lines))
    hood = (lambda c: c.encode()[:1]) if n == 2 else (lambda c: c.encode()[:2])
    hc = collections.Counter(hood(o['char']) for o in out)
    print(f'{n}b:', dict(cnt), 'total', len(out), '| old %d%%' % (100 * sum(old(o['char']) for o in out) // len(out)),
          '| neighbourhoods', len(hc), '| alone in neighbourhood', sum(1 for o in out if hc[hood(o['char'])] == 1),
          '| lead bytes', len({o['bytes'][:2] for o in out}), '| last bytes', len({o['bytes'][-2:] for o in out}))
    for g in ('stranger', 'sibling', 'cousin', 'echo'):
        if cnt[g]: print('  ' + g + ':', ' '.join([f"{o['char']}({o['bytes']})" for o in out if o['group'] == g][:7]))
