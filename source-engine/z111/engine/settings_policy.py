"""One settings check for release_curriculum.py, owner.py and the trainer (Zeddybase Batch 02, F03/F04/F07, Zed 2026-12-26).
Roles come from settings-policy.json (part of the integrity manifest). Every top-level key of z111-settings.json must have a
role. Runtime-settable values must have the right type and stay inside their existing limits; birth-locked values (seed,
share mode) must be valid; policy-fixed values must equal the policy file exactly; metadata may be text. Unknown keys, wrong
types (true/false is never a number), NaN/infinity and out-of-range values are refused. The shares themselves are checked
against the plan by share_policy.py. Nothing here changes a setting or a learning rule."""
import json, math, re
from pathlib import Path

POLICY_FILE = Path(__file__).with_name('settings-policy.json')
WATCH_RX = re.compile(r'(d|i|r|o):(0|[1-9][0-9]*):(0|[1-9][0-9]*)')


class SettingsError(ValueError):
    pass


def load_policy():
    return json.loads(POLICY_FILE.read_text())


def is_int(v): return isinstance(v, int) and not isinstance(v, bool)
def is_num(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def parse_int(name, raw):
    """A whole number from owner text: digits only (an optional minus), never true/false or 3.0."""
    if not isinstance(raw, str) or not re.fullmatch(r'-?(0|[1-9][0-9]*)', raw): raise SettingsError(f'{name} must be a whole number, not {raw!r}')
    return int(raw)


def watch_key_problem(k):
    m = WATCH_RX.fullmatch(k) if isinstance(k, str) else None
    if not m: return f'watch key {k!r} must look like d:97:97, i:97:3, r:3:3 or o:3:97'
    kind, a, b = m.group(1), int(m.group(2)), int(m.group(3))
    if kind in ('d', 'i') and a > 255: return f'watch key {k}: the input byte must be 0-255'
    if kind in ('d', 'o') and b > 256: return f'watch key {k}: the output must be a byte 0-255 or 256 (stop)'
    return None


def _same(v, want):
    """Exact policy equality: same JSON kind (true/false never equals 0/1), same value."""
    if isinstance(want, bool) or isinstance(v, bool): return type(v) is type(want) and v == want
    if isinstance(want, (int, float)): return type(v) is type(want) and is_num(v) and v == want   # 2.0 is not the whole number 2
    if isinstance(want, list): return isinstance(v, list) and len(v) == len(want) and all(_same(a, b) for a, b in zip(v, want))
    if isinstance(want, dict): return isinstance(v, dict) and set(v) == set(want) and all(_same(v[k], want[k]) for k in want)
    return v == want


def validate(st, policy=None):
    """Refuse (SettingsError) unless every key of the settings has a role and a valid value. Returns the roles used."""
    if not isinstance(st, dict): raise SettingsError('settings must be a JSON object')
    p = policy or load_policy(); roles = {}
    for k in p['runtime_settable']: roles[k] = 'runtime_settable'
    for k in p['birth_locked']: roles[k] = 'birth_locked'
    for k in p['policy_fixed']: roles[k] = 'policy_fixed'
    for k in p['reserved_unused']: roles[k] = 'reserved_unused'
    for k in p['metadata']: roles[k] = 'metadata'
    unknown = sorted(k for k in st if k not in roles and not any(k.endswith(s) for s in p['metadata_suffixes']))
    if unknown: raise SettingsError(f'unknown setting(s): {", ".join(unknown)}')
    missing = sorted(k for k, r in roles.items() if r != 'metadata' and k not in st)
    if missing: raise SettingsError(f'missing setting(s): {", ".join(missing)}')
    for k, spec in p['runtime_settable'].items():
        v = st[k]; t = spec['type']
        if t == 'share':
            if not is_num(v) or v <= 0 or v > 1: raise SettingsError(f'{k} must be a real number above 0 and at most 1.0, not {v!r}')
        elif t == 'int':
            if not is_int(v) or not spec['min'] <= v <= spec['max']: raise SettingsError(f'{k} must be a whole number {spec["min"]} to {spec["max"]}, not {v!r}')
        elif t == 'watch_keys':
            if not isinstance(v, list): raise SettingsError('watch_keys must be a list')
            for key in v:
                why = watch_key_problem(key)
                if why: raise SettingsError(why)
            if len(set(v)) != len(v): raise SettingsError('watch_keys has duplicates')
        else: raise SettingsError(f'unknown settable type {t}')
    seed = st['seed']
    if not is_int(seed) or seed < 0: raise SettingsError(f'seed must be a whole number 0 or more (0 is valid), not {seed!r}')
    if st['share_mode'] not in ('owner', 'auto_balanced'): raise SettingsError(f'share_mode must be exactly owner or auto_balanced, not {st["share_mode"]!r}')
    for k, want in p['policy_fixed'].items():
        if not _same(st[k], want): raise SettingsError(f'{k} is fixed at {want!r} by settings-policy.json (it changes only by Zed\'s order through a new release), not {st[k]!r}')
    for k, spec in p['reserved_unused'].items():
        if not _same(st[k], spec['value']): raise SettingsError(f'{k} is reserved at {spec["value"]!r}, not {st[k]!r}')
    for k in st:
        if roles.get(k) == 'metadata' or any(k.endswith(s) for s in p['metadata_suffixes']):
            v = st[k]
            if k == 'changes':
                if not isinstance(v, list) or not all(isinstance(c, dict) for c in v): raise SettingsError('changes must be a list of records')
            elif not isinstance(v, str): raise SettingsError(f'{k} is text')
    return roles
