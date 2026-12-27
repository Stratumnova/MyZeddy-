'''Reconcile immutable approval journal with checkpoint state, offline candidate.'''
import hashlib,json
def reconcile(state, records, run_id, anchor):
    s=dict(state);ledger=dict(s.get('approval_ledger',{}))
    for r in sorted(records,key=lambda x:x['approval']):
        if r.get('run_id')!=run_id or r.get('checkpoint_sha256')!=anchor or r.get('group')!=s['group']:raise ValueError('scope mismatch')
        n=r['approval'];amount=r['amount']
        if type(n) is not int or n<1 or type(amount) is not int or amount not in (50,200,500):raise ValueError('invalid approval')
        key=str(n);h=hashlib.sha256(json.dumps(r,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        if n<=s['approved']:
            if ledger.get(key)!=h:raise ValueError('applied approval conflict')
            continue
        if n!=s['approved']+1:raise ValueError('sequence gap')
        s['extra']+=amount;s['approved']=n;ledger[key]=h
    s['approval_ledger']=ledger
    return s
