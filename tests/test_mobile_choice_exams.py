"""Custom birth, exam creation, sealing, queue choice and historical evidence. No learning."""
from pathlib import Path
import sys,tempfile,shutil,json
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'pet/src/main/python'))
import portable_bridge as pb,mobile_control as mc,mobile_exam as me
with tempfile.TemporaryDirectory(prefix='zb-choice-exams-') as d:
 p=Path(d);w=p/'workspace'
 for f in ('runtime.zip','runtime.sha256'):shutil.copyfile(root/'pet/src/main/assets'/f,p/f)
 def req(route,**a):return json.loads(pb.request(str(p),route,json.dumps(a)))
 def ok(route,**a):
  r=req(route,**a);assert r['ok'],(route,r);return r['data']
 assert not ok('status')['hatched']
 assert not req('hatch',confirm=False)['ok']
 assert ok('hatch',confirm=True)['hatched'] and ok('status')['hatched']
 assert not ok('draft').get('queue') and not (w/'runs/zeddybase').exists()
 # Custom first set; no optional research curriculum required.
 rows=[['manual',f'Fixture unique custom lesson {i}',str(i)] for i in range(100)]
 starter=ok('first-preview')['rows'];reserved=__import__('curriculum_policy').load_catalog(w)[0];unused=next(r[1] for r in starter if r[1] not in reserved);rows[0]=['manual',unused,'A different owner-chosen answer']
 import exchange as ex
 md=ex.pack_md(rows);a=ok('import-check',markdown=md);ok('draft-import',markdown=md,approved_sha256=a['sha256'])
 q=ok('queue-preview');q=ok('queue-add',approved_sha256=q['sha256'])['queue'][0]
 assert q['rows']==rows and not req('release-preview')['ok']
 # Leakage, duplicate and stale approval are refused; import/manual JSON and RNG both work.
 bad=dict(title='Forbidden',items=[dict(subject='Check',prompt=rows[0][1],answer='0')])
 assert not req('exam-preview',format='json',text=json.dumps(bad))['ok']
 params=dict(title='Independent arithmetic',mode='rng',count=12,seed=313,rule='mixed',min=100,max=300)
 a=ok('exam-preview',**params);assert a==ok('exam-preview',**params)
 assert not req('exam-save-draft',doc=a['doc'],approval='bad')['ok']
 ok('exam-save-draft',doc=a['doc'],approval=a['approval'])
 assert 'items' not in ok('draft') and 'exam-draft' not in ok('run-report',phase='pre')['markdown']
 assert ok('exam-draft')['draft']==a['doc']
 v=ok('exam-seal-preview');assert not req('exam-seal',approval='bad',confirm=True)['ok']
 exam=ok('exam-seal',approval=v['approval'],confirm=True)['file']
 assert exam in [x['id'] for x in ok('exam-library')['exams']]
 ok('queue-assign-exam',id=q['id'],exam=exam)
 ok('owner-authorize',confirm=True);v=ok('release-preview');assert v['rows']==rows and v['exam']==exam
 ok('release-execute',approval=v['approval']);assert ok('current-set')['rows']==rows
 assert ok('status')['saved'] is None and not (p/mc.TICKET).exists()
 # Generate additional exam while idle but before completion: draft allowed, seal refused.
 doc=dict(title='Later exam',items=[dict(subject='Transfer',prompt='Fixture unseen independent question',answer='answer')])
 a=ok('exam-preview',format='json',text=json.dumps(doc));ok('exam-save-draft',doc=a['doc'],approval=a['approval']);assert not req('exam-seal-preview')['ok']
 import trainer_candidate as tc
 t=tc.Trainer();t.bind_curriculum();rd=w/'runs/zeddybase';rd.mkdir();parent=t.save(rd)
 for step in (25,50,75,100):
  t.meta.update(step=step,absolute_lesson_step=step,mailbox_report=dict(step=step));t.opt.step=step
  t.items={i+1:(r[1].encode(),r[2].encode(),None) for i,r in enumerate(rows[:step])};parent=t.save(rd,parent)
 def synthetic(it):
  a=it['answer'].encode();return True,[True]*(len(a)+1),a
 ea=me.admin(w);assert ea.administer(w,100,examine=synthetic)['ok']
 before=ok('engine-boundary');v=ok('exam-seal-preview');ok('exam-seal',approval=v['approval'],confirm=True)
 after=ok('engine-boundary');assert before==after
 assert not mc.busy(p) and not (p/mc.TICKET).exists()
print('PASS: optional curriculum, empty hatch, custom first set/exam, JSON/RNG review and safe seal, leak/stale refusal, historical evidence unchanged; zero training')
