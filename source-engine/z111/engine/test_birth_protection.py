"""Birth protection = two accepted Sleeps after birth (Zed 2026-12-24). Uses Zed's table."""
from maintenance_candidate import birth_protected
def stamp_lesson(meta, k): meta.setdefault('birth_sleeps', {})[k] = meta.get('sleep_cycles', 0)
def stamp_sleep(meta, k): meta.setdefault('birth_sleeps', {})[k] = meta.get('sleep_cycles', 0) + 1
def accept_sleep(meta): meta['sleep_cycles'] = meta.get('sleep_cycles', 0) + 1
meta = {}
stamp_lesson(meta, 'born-1'); stamp_lesson(meta, 'born-99')          # lessons 1 and 99, before Sleep 100
assert birth_protected(meta) == {'born-1', 'born-99'}
assert 'carried-in' not in birth_protected(meta)                     # weights from a save have no record: not new
stamp_sleep(meta, 'born-in-sleep-100'); accept_sleep(meta)            # Sleep 100 accepted
stamp_lesson(meta, 'born-150')
assert birth_protected(meta) == {'born-1', 'born-99', 'born-in-sleep-100', 'born-150'}
md = dict(meta, birth_sleeps=dict(meta['birth_sleeps']))              # a rolled-back Sleep 200: its copy is thrown away
accept_sleep(md); assert meta['sleep_cycles'] == 1
accept_sleep(meta)                                                    # Sleep 200 accepted
assert birth_protected(meta) == {'born-in-sleep-100', 'born-150'}    # lessons 1-99 free after Sleep 200
accept_sleep(meta)                                                    # Sleep 300 accepted
assert birth_protected(meta) == set()                                 # born in Sleep 100 and at lesson 150 free after Sleep 300
print('PASS birth protection: two accepted Sleeps after birth, birth Sleep not counted, rolled-back Sleeps not counted, carried-in weights not new')
