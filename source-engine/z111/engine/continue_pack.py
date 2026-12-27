"""Owner tool: continue a run with a new lesson pack, from its latest save (Zed, 2026-12-24; Zeddybase Batch 01: E07, R2-R4).
The run keeps its name, its saves and its numbering. The new plan is: the lessons already trained (exactly as they were)
followed by the pack. Lessons of the old plan after the latest save are dropped, so a pack can be stopped early
(with --keep-all the whole old plan is kept instead: the Workshop's Continue).
Usage:  python3 -I continue_pack.py <pack.json> [name] [--exam EXAM ...] [--allowances 700,500,500,200] [--keep-all]
        pack = list of [skill, question, answer], a multiple of 25. Every 100-lesson set the new plan completes that has no
        exam yet names its sealed exam with one --exam (a catalogued file), in order.
Only while the run is stopped. The growth allowance for the pack starts over from the current weight count (the first
group's allowances unless --allowances is given). Everything is validated first; the NEW plan file
(z111/curriculum/plans/plan-<lessons>-<name>.json), the run file (with the old plan in its lineage), the settings and the
integrity manifest are then published together as one recoverable release. A refusal or a crash leaves the previous
release exactly as it was; no existing plan, lesson set or exam is ever overwritten."""
import copy, json, re, sys, time
from pathlib import Path
E = Path(__file__).resolve().parent; REPO = E.parents[1]
sys.path.insert(0, str(E))
import release_curriculum as rc, release_journal as rj, curriculum_policy as cp


def main(argv):
    args, exams, allowances, keep_all, i = [], [], None, False, 0
    while i < len(argv):
        a = argv[i]
        if a == '--keep-all': keep_all = True; i += 1; continue
        if a in ('--exam', '--allowances'):
            if i + 1 >= len(argv): raise rc.Refused(f'{a} needs a value')
            if a == '--exam': exams.append(argv[i + 1])
            else:
                try: allowances = [int(x) for x in argv[i + 1].split(',')]
                except ValueError: raise rc.Refused('--allowances: numbers only, like 700,500')
                if not 1 <= len(allowances) <= 12 or min(allowances) < 1: raise rc.Refused('--allowances: 1 to 12 positive numbers')
            i += 2; continue
        if a.startswith('--'): raise rc.Refused(__doc__)
        args.append(a); i += 1
    if not 1 <= len(args) <= 2: raise rc.Refused(__doc__)
    pack_file = Path(args[0]); name = args[1] if len(args) > 1 else pack_file.stem
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,59}', name): raise rc.Refused('name: letters, digits, dot, dash, underscore only')
    pack = json.loads(pack_file.read_text())
    if not isinstance(pack, list) or not pack or len(pack) % 25: raise rc.Refused('pack: a non-empty list of lessons, a multiple of 25')
    with rj.Lock(E):
        done = rj.recover(E, REPO)
        if done != 'clean': print('recovered an interrupted release first:', done)
        cfg = json.loads((REPO / rc.RUN_FILE).read_text()); root = Path(cfg['run_dir'])
        if rc.training(cfg): raise rc.Refused('the run is training; stop it first')
        joints = sorted(int(p.stem.split('-')[1]) for p in root.glob('joint-*.json'))
        if not joints: raise rc.Refused('no saves yet: use the plan directly (release_curriculum.py --use)')
        S = joints[-1]
        old = json.loads((REPO / cfg['curriculum_file']).read_text())
        if rc.digest(old) != cfg['curriculum_sha256']: raise rc.Refused('the current plan file does not match its lock; not touching it')
        if len(old) < S: raise rc.Refused(f'the latest save ({S}) is past the end of the plan ({len(old)} lessons)')
        kept = old if keep_all else old[:S]
        new = kept + pack
        if S == 0 and (root / 'rollback-history.json').exists():   # 2026-12-27, rule 5a: lessons trained before a rollback to 0 are established
            try: rows = json.loads((root / 'rollback-history.json').read_text()); est = max([int(r['from_tip']) for r in rows], default=0) if any(r.get('target') == 0 for r in rows) else 0
            except (ValueError, KeyError, TypeError, AttributeError): raise rc.Refused('rollback-history.json is unreadable: ask Zed')
            if est and new[:est] != old[:est]:
                raise rc.Refused(f'this run was rolled back to save 0 after {est} established lessons; changing them is a restart from zero, '
                                 'which takes the next seed (rule 5a, Zed decides): not on the same seed. Keep them (--keep-all) or ask Zed')
        stamp = time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())
        out = rc.new_plan_path(f'plan-{len(new):05d}-{name}.json')
        try: sets, unused = cp.schedule(len(new), [s for s in cfg.get('sets') or [] if s.get('end', 0) <= len(kept)], exams)
        except cp.CurriculumError as e: raise rc.Refused(str(e))
        if unused: raise rc.Refused(f'{len(unused)} --exam given that no completed set needs')
        c2 = copy.deepcopy(cfg)
        c2.setdefault('lineage', []).append(dict(sha256=cfg['curriculum_sha256'], plan=cfg['curriculum_file'], lessons_kept=len(kept), added=stamp, pack=name))
        c2.update(curriculum_file=out, curriculum_sha256='', lessons=len(new), stop_at=len(new), sets=sets)
        c2['growth_groups'].append(dict(group=max(g['group'] for g in c2['growth_groups']) + 1, start=len(kept) + 1, end=len(new),
                                        allowances=allowances or c2['growth_groups'][0]['allowances']))
        for g in c2['growth_groups'][:-1]: g['end'] = min(g['end'], len(kept))
        c2['curriculum_note'] = f"lessons 1-{len(kept)} as before; {len(kept) + 1}-{len(new)} pack {name} (added {stamp})"
        files, report, new_only = rc.build(c2, new, out, rc.plan_bytes(new))
        rc.publish(files, new_only)
    print(json.dumps(dict(continues_from=S, kept=len(kept), pack=name, pack_lessons=len(pack), plan=out, lessons=len(new),
                          release=dict((k, report[k]) for k in ('sha256', 'fair_share', 'share_mode', 'stop_share', 'space_share', 'exams_scheduled')))))


if __name__ == '__main__':
    try: main(sys.argv[1:])
    except (rc.Refused, rj.ReleaseError) as e: raise SystemExit(f'continue refused: {e}')
