"""Exercise Workshop operations against a disposable packaged workspace."""
from pathlib import Path
import json
import shutil
import sys
import tempfile

repo = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(repo/'pet/src/main/python'))
import portable_bridge as pb

with tempfile.TemporaryDirectory() as temp:
    base = Path(temp)
    for filename in ('runtime.zip','runtime.sha256'):
        shutil.copyfile(repo/'pet/src/main/assets'/filename, base/filename)

    def call(action, args=None, fail=False):
        result = json.loads(pb.request(temp, action, json.dumps(args or {})))
        assert result['ok'] != fail, (action, result.get('error'))
        return result.get('data')

    def change(op, **args):
        old = call('draft')['rows']
        request = dict(op=op, expected=old, **args)
        preview = call('draft-manage',request)
        call('draft-manage',dict(request,confirm=True,token='stale'),True)
        assert call('draft')['rows'] == old
        applied = call('draft-manage',dict(request,confirm=True,token=preview['token']))
        assert applied['rows'] == preview['rows']
        return applied['rows']

    call('hatch',{'confirm':True})
    import exchange
    appearance = call('appearance-get')
    appearance['hatched'] = '🐥'
    call('appearance-set',appearance)
    assert call('appearance-get') == appearance
    call('appearance-set',dict(appearance,egg='invalid'),True)
    full = [['manual',f'Fixture lesson {n}',' '] for n in range(100)]
    assert change('replace',markdown=exchange.pack_md(full)) == full
    queued = call('queue-add',{'approved_sha256':call('queue-preview')['sha256']})['queue']
    for size in (1,24,25,26,51,99,100):
        rows = full[:size]
        assert change('replace',markdown=exchange.pack_md(rows)) == rows
        assert change('packet',index=(size-1)//25) == rows[:((size-1)//25)*25]
        change('replace',markdown=exchange.pack_md(rows))
        assert change('archive') == []
        name = call('draft-manage',dict(op='archives',expected=[]))['names'][0]
        assert change('restore',name=name) == rows
        assert change('clear') == []
    change('replace',markdown=exchange.pack_md(full))
    edited = change('edit',index=8,question='🐥  ',answer=' ')
    assert edited[8] == ['manual','🐥  ',' '] and edited[:8]+edited[9:] == full[:8]+full[9:]
    call('draft-manage',dict(op='clear',expected=full),True)
    call('draft-manage',dict(op='replace',expected=edited,markdown='invalid'),True)
    assert change('packet',index=1)==edited[:25]+edited[50:]
    assert call('draft')['queue'] == queued
    assert not (base/'workspace/runs/zeddybase').exists()
    print('PASS draft controls, post-hatch appearance, queue isolation')
