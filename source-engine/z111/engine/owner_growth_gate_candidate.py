"""Training-only owner authorization; no lifetime network ceiling."""
import json
from pathlib import Path
import time
import os

class GrowthGate:
    def __init__(self, state, groups):
        self.state = state
        self.groups = groups

    def enter(self, step, weights):
        group = next(g for g in self.groups if g['start'] <= step <= g['end'])
        if self.state.get('group') != group['group']:
            self.state.clear()
            self.state.update(group=group['group'], baseline=weights,
                              allowances=list(group['allowances']), unlocked=1,
                              extra=0, approved=0)
        return group

    def request(self, weights, additional):
        assert additional >= 0
        s = self.state
        needed = weights + additional - s['baseline']
        while needed > sum(s['allowances'][:s['unlocked']])+s['extra']:
            if s['unlocked'] == len(s['allowances']):
                return False
            s['unlocked'] += 1
        return True

    def approve(self, amount=500):
        if type(amount) is not int or amount not in (50,200,500):
            raise ValueError('owner increment must be 200 or 500')
        self.state['extra'] += amount
        self.state['approved'] += 1

def await_owner(gate, weights, additional, source, step, directory, assess_pruning=None):
    directory = Path(directory)
    warning = directory / 'growth-warning.json'
    approval = directory / 'growth-approval.json'
    changed = False
    while not gate.request(weights, additional):
        row = dict(step=step, source=source, weights=weights,
                   requested=additional, state=dict(gate.state),
                   owner_options=['allow_200','allow_500','assess_pruning','prune'])
        tmp = warning.with_suffix('.tmp')
        with tmp.open('w') as f:
            json.dump(row,f);f.flush();os.fsync(f.fileno())
        tmp.replace(warning)
        print('GROWTH_PAUSED', json.dumps(row), flush=True)
        while not approval.exists():
            time.sleep(2)
        decision = json.loads(approval.read_text())
        action = decision.get('action')
        if action not in ('allow_200','allow_500','assess_pruning','prune') or decision != dict(step=step, group=gate.state['group'],
                            action=action, approval=gate.state['approved']+1):
            approval.rename(directory / 'invalid-growth-approval.json')
            continue
        approval.rename(directory / ('approval-%s-%s.json' %
                         (gate.state['group'], decision['approval'])))
        if action in ('allow_200','allow_500'):
            gate.approve(200 if action == 'allow_200' else 500)
        else:
            gate.state['approved'] += 1
            result = assess_pruning(action == 'prune') if assess_pruning else {'status':'not_integrated'}
            (directory/'pruning-assessment.json').write_text(json.dumps(result))
            removed = len(result.get('removed', []))
            if removed:
                changed = True
                break
    if warning.exists():
        warning.unlink()
    return changed
