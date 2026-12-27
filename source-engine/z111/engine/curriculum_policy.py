"""Curriculum validation (Zeddybase Batch 01, Zed 2026-12-26: E01, E02, E06, E08; remediation R3, R4). Release-time checks only:
nothing here changes lessons, model input, training, reward or exams. Used by release_curriculum.py, continue_pack.py, the
trainer, exam_g1.py and the Workshop.

- A plan is a positive multiple of 25 lessons (saves every 25; a set is 100) (R4).
- Every lesson is [skill, question, answer]: three non-empty strings (E08). An answer of only spaces is allowed when the lesson
  is written that way (E02). An empty answer (stop-only lesson) is refused: not supported yet.
- Repeats are allowed: the same question with the same answer any number of times (E01).
- Built-in answer checks, only for lesson kinds whose rule is exact (matched by the exact kind name, never by prefix):
    copy kinds   - the answer must be the question's exact bytes (no Unicode normalisation);
    count kinds  - "<name>, <digits>": count-next 1 digit, count-next-2 two successive digits, count-next-3 three successive
                   digits; the answer is the LAST digit plus one, written in digits, then "." (Zed, 45 -> 6. ; Boss, 89 -> 10.).
                   The digits are never read as one whole number.
  Every other kind (commands, mark lessons, anything new) is manual, owner-checked content.
- One question with different answers in one plan: never for a built-in kind (it has one right answer, whatever the other row
  is labelled); for manual kinds only when every (skill, question, answer) of that question is listed in the owner's
  accepted-answers file (z111/curriculum/accepted-answers.json). That file holds manual kinds only and no exam question.
- Sealed exams (R3): z111/exam/sealed-catalog.json lists EVERY sealed exam file in the repo with its sha256. No lesson question
  and no accepted answer may be the question of ANY catalogued exam, whether or not that exam is scheduled. A catalogued file
  whose bytes changed, a missing one, or an exam file that is not catalogued, refuses. Scheduled exams must be catalogued.
  Answers may overlap. Reports give counts and file names only, never exam text."""
import collections, hashlib, json
from pathlib import Path

COPY_KINDS = frozenset({'1b-solo', '1b2b', '1b2b-spaced', '2b2b-spaced', 'echo-4b', 'sibling-3b', 'sibling-4b', 'stranger-3b',
                        'stranger-4b', 'near-stranger-3b', 'stranger2-2b', 'stranger2-3b', 'stranger2-4b'})
COUNT_KINDS = {'count-next': 1, 'count-next-2': 2, 'count-next-3': 3}
BUILT_IN = COPY_KINDS | frozenset(COUNT_KINDS)
DIGITS = '0123456789'
BLOCK, SET = 25, 100
ACCEPTED_FILE = 'z111/curriculum/accepted-answers.json'
CATALOG_FILE = 'z111/exam/sealed-catalog.json'
EXAM_GLOBS = ('z111/exam/**/*-exam.json', 'z111/curriculum/**/*-exam.json')   # where sealed exam files live


class CurriculumError(ValueError):
    pass


def check_size(n):
    if not isinstance(n, int) or n <= 0 or n % BLOCK:
        raise CurriculumError(f'a plan is a positive multiple of {BLOCK} lessons (saves every {BLOCK}); this one has {n}')


def check_row(i, r):
    if not (isinstance(r, list) and len(r) == 3 and all(isinstance(x, str) and x for x in r)):
        raise CurriculumError(f'lesson {i}: need [skill, question, answer], three non-empty strings')


def builtin_problem(skill, q, a):
    """None if the lesson passes its kind's built-in check (or the kind has none), else the reason."""
    if skill in COPY_KINDS:
        return None if a.encode('utf-8') == q.encode('utf-8') else 'copy lesson: the answer must be the question exactly'
    n = COUNT_KINDS.get(skill)
    if n is None: return None
    head, sep, d = q.rpartition(', ')
    if not sep or not head: return f'{skill}: the question must be "<name>, <{n} digit(s)>"'
    if len(d) != n or any(c not in DIGITS for c in d): return f'{skill}: the question must end in exactly {n} ASCII digit(s)'
    if any(int(d[k + 1]) != int(d[k]) + 1 for k in range(n - 1)): return f'{skill}: the digits must be successive (like 45 or 567)'
    want = f'{int(d[-1]) + 1}.'
    return None if a == want else f'{skill}: the answer must be the last digit plus one, then "." ({want!r})'


def _items(raw, f):
    try: items = json.loads(raw)['items']
    except (ValueError, KeyError, TypeError): raise CurriculumError(f'sealed exam file unreadable: {f}')
    qs = set()
    for x in items:
        q = x.get('prompt') if isinstance(x, dict) else (x[1] if isinstance(x, list) and len(x) > 1 else None)
        if not isinstance(q, str) or not q: raise CurriculumError(f'sealed exam file has an item without a question: {f}')
        qs.add(q)
    return qs


def load_catalog(repo, adding=None):
    """Verify the sealed exam catalog. Returns (all reserved questions, {file: sha256}, catalog sha256). Never returns text to print.
    `adding`: the one new exam file exam_catalog.py add is putting in (only it may be present and not yet listed)."""
    repo = Path(repo); cf = repo / CATALOG_FILE
    if not cf.is_file(): raise CurriculumError(f'sealed exam catalog missing: {CATALOG_FILE}')
    raw = cf.read_bytes()
    try: entries = json.loads(raw)['exams']
    except (ValueError, KeyError, TypeError): raise CurriculumError('sealed exam catalog unreadable')
    listed = {}
    for i, e in enumerate(entries, 1):
        if not (isinstance(e, dict) and isinstance(e.get('file'), str) and isinstance(e.get('sha256'), str)):
            raise CurriculumError(f'sealed exam catalog entry {i}: needs file and sha256')
        if e['file'] in listed: raise CurriculumError(f'sealed exam catalog lists {e["file"]} twice')
        listed[e['file']] = e['sha256']
    present = {p.relative_to(repo).as_posix() for g in EXAM_GLOBS for p in repo.glob(g) if p.is_file()}
    unlisted = sorted(present - set(listed) - ({adding} if adding else set()))
    if unlisted: raise CurriculumError(f'{len(unlisted)} sealed exam file(s) not in the catalog: {", ".join(unlisted[:4])}')
    qs = set()
    for f, want in listed.items():
        p = repo / f
        if not p.is_file(): raise CurriculumError(f'catalogued sealed exam missing: {f}')
        b = p.read_bytes()
        if hashlib.sha256(b).hexdigest() != want: raise CurriculumError(f'catalogued sealed exam changed: {f}')
        qs |= _items(b, f)
    return qs, listed, hashlib.sha256(raw).hexdigest()


def schema_problem(raw, f):
    """None if every item of an exam to be ADMINISTERED has non-empty prompt, answer and subject strings (and there is at
    least one item), else the reason. Never returns item text. Reserve-only exams need only questions (_items)."""
    try: items = json.loads(raw)['items']
    except (ValueError, KeyError, TypeError): return f'sealed exam file unreadable: {f}'
    if not isinstance(items, list) or not items: return f'sealed exam has no items: {f}'
    for n, x in enumerate(items, 1):
        if not (isinstance(x, dict) and all(isinstance(x.get(k), str) and x.get(k) for k in ('prompt', 'answer', 'subject'))):
            return f'sealed exam item {n} of {f} needs non-empty prompt, answer and subject'
    return None


def load_accepted(repo, exam_qs):
    """The owner's accepted-answers list as a set of (skill, question, answer), and the file's sha256 (None if absent)."""
    p = Path(repo) / ACCEPTED_FILE
    if not p.exists(): return set(), None
    raw = p.read_bytes()
    try: d = json.loads(raw)
    except ValueError: raise CurriculumError('accepted-answers.json is not valid JSON')
    out = set()
    for i, e in enumerate(d.get('entries', []), 1):
        if not isinstance(e, dict) or not all(isinstance(e.get(k), str) and e.get(k) for k in ('skill', 'question', 'answer', 'added_by')):
            raise CurriculumError(f'accepted-answers entry {i}: needs skill, question, answer and added_by')
        if e['added_by'] != 'Zed': raise CurriculumError(f'accepted-answers entry {i}: only Zed adds accepted answers')
        if e['skill'] in BUILT_IN: raise CurriculumError(f'accepted-answers entry {i}: {e["skill"]} has a built-in check; it cannot take other answers')
        if e['question'] in exam_qs: raise CurriculumError(f'accepted-answers entry {i}: its question is a sealed exam question')
        out.add((e['skill'], e['question'], e['answer']))
    return out, hashlib.sha256(raw).hexdigest()


def validate(rows, repo, scheduled=()):
    """Refuse (CurriculumError) or return a report. `scheduled` = exam files the run will administer (must be catalogued).
    Every lesson is checked against every catalogued exam. Never prints or returns exam text."""
    if not isinstance(rows, list) or not rows: raise CurriculumError('plan: a non-empty list of lessons')
    for i, r in enumerate(rows, 1): check_row(i, r)
    for i, (s, q, a) in enumerate(rows, 1):
        why = builtin_problem(s, q, a)
        if why: raise CurriculumError(f'lesson {i}: {why}')
    exam_qs, listed, cat_sha = load_catalog(repo)
    bad = [f for f in dict.fromkeys(x for x in scheduled if x) if f not in listed]
    if bad: raise CurriculumError(f'scheduled exam not in the sealed catalog: {", ".join(bad)}')
    for f in dict.fromkeys(x for x in scheduled if x):   # Batch 02: an exam that will be administered must be complete
        why = schema_problem((Path(repo) / f).read_bytes(), f)
        if why: raise CurriculumError(why)
    hit = [i for i, r in enumerate(rows, 1) if r[1] in exam_qs]
    if hit: raise CurriculumError(f'{len(hit)} lesson(s) use a sealed exam question (first at lesson {hit[0]}); all {len(listed)} catalogued exams checked')
    accepted, acc_sha = load_accepted(repo, exam_qs)
    by_q = collections.defaultdict(list)
    for i, (s, q, a) in enumerate(rows, 1): by_q[q].append((i, s, a))
    alternates = 0
    for q, rs in by_q.items():
        answers = {a for _, _, a in rs}
        if len(answers) < 2: continue
        built = [i for i, s, _ in rs if s in BUILT_IN]
        if built: raise CurriculumError(f'lesson {built[0]}: its question has a built-in check and another answer elsewhere in the plan '
                                        f'(lessons {", ".join(str(i) for i, _, _ in rs[:6])}); a built-in kind has one right answer')
        missing = [i for i, s, a in rs if (s, q, a) not in accepted]
        if missing: raise CurriculumError(f'lesson {missing[0]}: its question has another answer elsewhere in the plan (lessons '
                                          f'{", ".join(str(i) for i, _, _ in rs[:6])}); list every correct answer in accepted-answers.json first')
        alternates += len(answers) - 1
    kinds = collections.Counter(r[0] for r in rows)
    return dict(lessons=len(rows), repeated_identical=len(rows) - len({(r[1], r[2]) for r in rows}),
                copy_checked=sum(v for k, v in kinds.items() if k in COPY_KINDS), count_checked=sum(v for k, v in kinds.items() if k in COUNT_KINDS),
                manual=sum(v for k, v in kinds.items() if k not in BUILT_IN), manual_kinds=sorted(k for k in kinds if k not in BUILT_IN),
                accepted_alternates=alternates, space_only_answers=sum(1 for r in rows if not r[2].strip(' ')),
                exams_catalogued=len(listed), exams_scheduled=list(dict.fromkeys(x for x in scheduled if x)),
                sealed_catalog_sha256=cat_sha, accepted_answers_sha256=acc_sha)


def schedule(lessons, old_sets, exams):
    """Set entries for a plan of `lessons`: one per 100-lesson set (the last may be partial). Entries already in old_sets keep
    their exam; every set that ENDS (at a multiple of 100) without one takes the next file from `exams`, in order.
    Returns (sets, unused exams). Refuses a completed set with no exam."""
    check_size(lessons); old = {s['set']: s for s in old_sets or []}; exams = list(exams); out = []
    for k in range((lessons + SET - 1) // SET):
        start, end = k * SET + 1, min((k + 1) * SET, lessons); name = f'set{k + 1}'
        e = dict(set=name, start=start, end=end); prev = old.get(name)
        if prev and prev.get('start') == start and prev.get('end') == end and prev.get('exam'): e['exam'] = prev['exam']
        elif end % SET == 0:
            if not exams: raise CurriculumError(f'{name} (lessons {start}-{end}) ends with a Sleep and needs its sealed exam: give --exam')
            e['exam'] = exams.pop(0)
        out.append(e)
    return out, exams
