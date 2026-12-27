"""The 666 new characters for zeddy111 (Zed 2026-12-24), on top of the 428 of the full list.
Chosen for patterns first: English writing, Latin, Greek, and the characters of code, terminals, Android, Windows, Linux,
Lua and crypto mining. Families come from the Unicode database (offline). The last family is "polar": characters with no
common use and no family among the rest, for contrast. Writes reference/chars666.json (family -> characters, in order).
Usage: python3 -I z111/curriculum/make_chars666.py"""
import json, unicodedata as u
from pathlib import Path
C = Path(__file__).resolve().parent
have = set(c for v in json.loads((C / 'reference/full-character-list.json').read_text()).values() for c in v)
ok = lambda c: u.category(c)[0] in 'LNPS' and c not in have and c != ' '
rng = lambda a, b: [chr(i) for i in range(a, b + 1)]
fam = {}
def add(name, chars):
    out = []
    for c in chars:
        if ok(c) and c not in out and not any(c in v for v in fam.values()): out.append(c)
    fam[name] = out
# 1 case pairs and letters
add('latin1-letters (case +0x20)', rng(0xC0, 0xFF))
add('latin1-symbols', rng(0xA1, 0xBF))
add('latin-ext-a (case +1)', rng(0x100, 0x17F))
add('latin-ext-b common', list('ƀƁƂƃƇƈƉƊƑƒƓƔƖƗƘƙƚƝƞƟƠơƤƥƦƧƨƩƫƬƭƮƯưƱƲƳƴƵƶƷǍǎǏǐǑǒǓǔǕǖǗǘǙǚǛǜǝǞǟǢǣǤǥǦǧǨǩǪǫǰǴǵǸǹǾǿȘșȚțȞȟȤȥȦȧȨȩȲȳȷȸȹɃɄɆɇɈɉɌɍɎɏ'))
add('ipa-and-schwa', list('əɐɑɒɓɔɕɖɗɘɛɜɞɟɠɡɢɣɤɥɦɧɨɩɪɫɬɭɮɯɰɱɲɳɴɵɶɷɸɹɺɻɼɽɾɿʀʁʂʃʄʇʈʉʊʋʌʍʎʏʐʑʒʔʕʘʙʛʜʝʞʟʠʡʢ'))
add('greek-upper (case +0x20)', rng(0x391, 0x3A9))
add('greek-lower (carry CE->CF)', rng(0x3B1, 0x3C9))
add('greek-tonos and symbols', list('ΆΈΉΊΌΎΏάέήίόύώϊϋΐΰϐϑϒϕϖϗϰϱϲϳϴϵ϶Ϝϝ'))
# 2 counting runs
add('superscripts and subscripts', rng(0x2070, 0x209C))
add('roman numerals', rng(0x2160, 0x217F))
add('circled numbers', rng(0x2460, 0x2473))
add('fractions and number forms', rng(0x2150, 0x215F) + rng(0x2189, 0x2189))
# 3 matched pairs and look-alikes (code-critical)
add('punctuation look-alikes', list('‐‑‒―‖‗‚‛„‟‣․‥‧‰‱′″‴‵‶‷‸‹›※‽‾‿⁀⁁⁂⁃⁄⁅⁆⁇⁈⁊⁋⁌⁍⁎⁏⁐⁑⁒⁓⁔⁕⁖⁗⁘⁙⁚⁛⁜⁝⁞'))
add('brackets', list('⟨⟩⟪⟫⟦⟧⟮⟯⦃⦄⦅⦆⦇⦈⦉⦊⦋⦌⦍⦎⦗⦘「」『』〈〉《》【】〔〕〖〗〘〙〚〛'))
add('arrows (paired directions)', rng(0x2190, 0x21FF))
add('math operators', rng(0x2200, 0x22FF))
# 4 structured symbol blocks for terminals
add('box drawing (joins)', rng(0x2500, 0x254B) + rng(0x2550, 0x256C))
add('block elements', rng(0x2580, 0x259F))
add('geometric shapes', rng(0x25A0, 0x25FF))
add('technical: keys and terminal', list('⌀⌂⌃⌄⌅⌆⌇⌈⌉⌊⌋⌐⌑⌒⌓⌔⌕⌖⌗⌘⌙⌚⌛⌜⌝⌞⌟⌠⌡⌢⌣⌤⌥⌦⌧⌨〈〉⌫⌬⎆⎇⎈⎉⎊⎋⎌⎍⎎⏎⏏⏩⏪⏫⏬⏭⏮⏯⏰⏱⏲⏳⏴⏵⏶⏷⏸⏹⏺'))
add('checks and marks', list('✓✔✕✖✗✘✙✚✛✜✝✞✟✠✡✢✣✤✥✦✧✩✪✫✬✭✮✯✰✱✲✳✴✵✶✷✸✹✺✻✼✽✾✿❀❁❂❃❄❅❆❇❈❉❊❋❍❏❐❑❒❖❘❙❚❛❜❝❞❯❮➔➘➙➚➛➜➝➞➟➠➡➢➣➤➥➦➧➨➩➪➫➬➭➮➯➱➲➳➴➵➶➷➸➹➺➻➼➽➾'))
add('currency and crypto', list('₠₡₢₣₤₥₦₧₨₪₫₭₮₯₰₱₲₳₴₵₶₷₸₺₻₼₾ΞŁÐ◎ɱ'))
add('letterlike', rng(0x2100, 0x214F))
# 5 polar: no common use, no family with the rest (contrast)
POLAR = list('ꙮᚠᚢᚦᚨᚱᚲᚷᚹᛃᛇᛈᛉᛊᛏᛒᛖᛗᛚᛜᛞᛟ⸘⸮⸎⸙⸸⁜☙❦❧⅏℘⨌⨀⨁⨂⫷⫸⫚⫛⧖⧗⧉⧈⏧⌬⍟⍉⍥⍨⍩⍲⍳⍴⍵⍺⎈ꝏꜰꜱꝗꙭꙬ⸗ↁↂↈꟿ⸿⹀') + \
        ['\U00013080', '\U0001D504', '\U0001D56B', '\U0001F702', '\U0001F70D', '\U0001D11E', '\U0001F0A1', '\U0001F00A', '\U0001F3F4', '\U00010330', '\U000101D0', '\U0001F9FF']
# caps per family, in Zed's priority order (English/Latin, Greek, code and terminal, mining); IPA dropped (not asked for)
CAPS = {'latin1-letters (case +0x20)': 99, 'latin1-symbols': 99, 'latin-ext-a (case +1)': 128, 'latin-ext-b common': 20,
        'greek-upper (case +0x20)': 99, 'greek-lower (carry CE->CF)': 99, 'greek-tonos and symbols': 99,
        'superscripts and subscripts': 99, 'circled numbers': 20, 'roman numerals': 16, 'fractions and number forms': 15,
        'punctuation look-alikes': 30, 'brackets': 20, 'arrows (paired directions)': 30, 'math operators': 40,
        'box drawing (joins)': 40, 'technical: keys and terminal': 30, 'currency and crypto': 30, 'checks and marks': 15,
        'geometric shapes': 16, 'block elements': 6, 'letterlike': 12, 'ipa-and-schwa': 0}
order = list(CAPS)
target_polar = 66
total = 0; chosen = {}
budget = 666 - target_polar
for name in order:
    take = fam[name][:min(CAPS[name], max(0, budget - total))]
    if take: chosen[name] = take; total += len(take)
polar = [c for c in POLAR if ok(c) and not any(c in v for v in chosen.values())][:666 - total]
chosen['polar (no common use)'] = polar; total += len(polar)
if total != 666: raise SystemExit(f'only {total}; add more polar characters')
(C / 'reference/chars666.json').write_text(json.dumps(chosen, ensure_ascii=False, indent=0))
by = {}
for v in chosen.values():
    for c in v: by[len(c.encode())] = by.get(len(c.encode()), 0) + 1
print(json.dumps(dict(total=total, by_bytes=by, families={k: len(v) for k, v in chosen.items()}, cut=[k for k in fam if k not in chosen]), ensure_ascii=False, indent=1))
