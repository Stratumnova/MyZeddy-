"""Local Workshop changes. Only draft rows and private archive copies are writable."""
import fcntl
import hashlib
import json
import time
from pathlib import Path


def apply(root, state, args):
    import companion as c
    import exchange
    import queue_plan
    state = Path(state)
    state.mkdir(exist_ok=True)
    with (state / 'draft.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        path = state / 'draft.json'
        draft = c.load(path) if path.exists() else dict(rows=[], developer=False, title='My next set')
        old = draft['rows']
        if old != args.get('expected') or not isinstance(old, list) or len(old) > 100:
            raise ValueError('Draft changed. Refresh and review again.')
        op = args['op']
        archive = state / 'draft-archives'
        rows = list(old)
        if op == 'archives':
            return dict(names=sorted((p.name for p in archive.glob('*.json')), reverse=True))
        if op == 'restore':
            name = args['name']
            if old or name not in [p.name for p in archive.glob('*.json')]:
                raise ValueError('Restore into an empty draft only.')
            rows = exchange.parse_pack(c.load(archive / name)['markdown'])
        elif op in ('clear', 'archive') and old:
            rows = []
        elif op == 'packet':
            i = args['index']
            if type(i) is not int or not 0 <= i * 25 < len(old):
                raise ValueError('Select a populated packet.')
            del rows[i*25:(i+1)*25]
        elif op == 'edit':
            i = args['index']
            if type(i) is not int or not 0 <= i < len(old):
                raise ValueError('Select a lesson.')
            rows[i] = ['manual', args['question'], args['answer']]
            exchange.parse_pack(exchange.pack_md(rows))
        elif op == 'replace':
            rows = exchange.parse_pack(args['markdown'])
        else:
            raise ValueError('Choose a draft action.')
        if rows:
            c.validate(rows, root, queue_plan.rows(draft))
        token = hashlib.sha256(json.dumps([op,old,rows],ensure_ascii=False).encode()).hexdigest()
        if args.get('confirm') is not True:
            return dict(rows=rows, token=token)
        if args.get('token') != token:
            raise ValueError('Preview changed. Review again.')
        if op == 'archive':
            archive.mkdir(mode=0o700, exist_ok=True)
            name = time.strftime('%Y%m%d-%H%M%S',time.gmtime()) + '-' + str(time.time_ns()) + '.json'
            c.atomic(archive/name, dict(markdown=exchange.pack_md(old)))
        draft['rows'] = rows
        if not rows or op in ('restore','replace'):
            draft['title'] = 'My next set'
        c.atomic(path,draft)
        return draft
