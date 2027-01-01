"""Stop/space share policy (Zeddybase Batch 01, Zed 2026-12-26): ONE fair-share count and ONE share check, used by
release_curriculum.py, owner.py and the trainer, so the three can never disagree again.

Rules (unchanged in meaning; now enforced the same way everywhere):
- share_mode must be exactly 'owner' or 'auto_balanced'. Missing, misspelled or unknown modes are refused.
- stop_share and space_share must be real JSON numbers (not true/false, not text), finite, above 0 and at or below the cap.
- Cap: owner mode 1.0 (the engine's own ceiling); auto_balanced half the plan's fair share.
- Fair share = min(count of the most common answer character, lessons) / lessons, counted over the UTF-8 answer bytes of the
  whole plan. Exact arithmetic (fractions), no tolerance. Shares are read as the decimal written in the settings file
  (0.029 means exactly 29/1000). Rounding to 6 decimals is for display only, never for the check.
- auto_balanced value: a quarter of the fair share rounded down to 0.001, never below 0.005, never above half the fair
  share rounded down to 0.001. When 0.005 is above that ceiling the release is refused (E05): the cap is never exceeded and
  zero is never used.
- A plan with no answer bytes (stop-only lessons) has no fair share and is refused: stop-only lessons are not supported.
Nothing here touches the loss, target weights, optimizer, reward, growth, Sleep or pruning. The engine's own check in
engine_candidate.loss_and_grad (0 < share <= 1) stays as it is."""
import collections, math
from fractions import Fraction

MODES = ('auto_balanced', 'owner')
OWNER_CAP = Fraction(1)
AUTO_FLOOR = Fraction(5, 1000)
SHARES = ('stop_share', 'space_share')


class ShareError(ValueError):
    pass


def answer_byte_counts(rows):
    if not isinstance(rows, list) or not rows: raise ShareError('plan: a non-empty list of lessons')
    c = collections.Counter()
    for i, r in enumerate(rows, 1):
        if not (isinstance(r, list) and len(r) == 3 and isinstance(r[2], str)): raise ShareError(f'lesson {i}: badly formed')
        c.update(r[2].encode('utf-8'))
    return c


def fair_share(rows):
    """Exact fair share of a plan as a Fraction (capped at 1)."""
    answer_byte_counts(rows)
    c = collections.Counter(ch for row in rows for ch in row[2])
    if not c: raise ShareError('plan has no answer bytes (stop-only lessons are not supported)')
    return Fraction(min(c.most_common(1)[0][1], len(rows)), len(rows))


def display(x):
    """6-decimal display value. Display only."""
    return round(float(x), 6)


def exact(name, v):
    """The exact decimal a settings value stands for, or ShareError. Refuses bool, text, None, NaN and infinity."""
    if isinstance(v, bool) or not isinstance(v, (int, float)): raise ShareError(f'{name} must be a number, not {type(v).__name__}')
    if not math.isfinite(v): raise ShareError(f'{name} must be finite, not {v}')
    return Fraction(repr(v)) if isinstance(v, float) else Fraction(v)


def mode_of(settings):
    m = settings.get('share_mode')
    if m not in MODES: raise ShareError(f'share_mode must be exactly one of {MODES}, not {m!r}')
    return m


def cap(mode, fair):
    return OWNER_CAP if mode == 'owner' else fair / 2


def check(settings, rows):
    """Refuse (ShareError) unless both shares are valid for this plan. Returns the facts used, for logs."""
    mode = mode_of(settings); fair = fair_share(rows); c = cap(mode, fair)
    for k in SHARES:
        if k not in settings: raise ShareError(f'{k} missing')
        v = exact(k, settings[k])
        if v <= 0: raise ShareError(f'{k} must be above 0, not {settings[k]}')
        if v > c: raise ShareError(f'{k} {settings[k]} is above the limit {display(c)} (share_mode {mode}, fair share {display(fair)})')
    return dict(mode=mode, fair_share=fair, cap=c)


def auto_value(fair):
    """The auto_balanced share for a plan's fair share, as a float with 3 decimals. Refuses when the floor is above the cap."""
    quarter = math.floor(fair * 1000 / 4); ceiling = math.floor(fair * 1000 / 2)
    v = max(quarter, 5)
    if v > ceiling:
        raise ShareError(f'auto_balanced cannot release this plan: its fair share {display(fair)} gives a ceiling of '
                         f'{ceiling / 1000:.3f}, below the 0.005 floor. Use owner mode with an owner-chosen share, or change the plan.')
    return v / 1000

def character_shares(fair):
    return dict(stop_share=max(.02,min(.10,float(fair))),space_share=1.)
