"""Exam administration identity (Zeddybase Batch 01, F01). The same sealed exam content given for two sets keeps two results;
distinct questions are not double-counted; sealed exam files are read, never changed. No model is loaded."""
import hashlib, json, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'z111/exam'))
import exam_g1
S = 'z111/exam/sets/'
before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (REPO / S).glob('*.json')}
examine = lambda it: (it['prompt'].endswith('7'), [True, False], it['answer'].encode())   # a fake examiner: no model
three, nine = (REPO / S / 'set3-exam.json').read_bytes(), (REPO / S / 'set9-exam.json').read_bytes()
assert three == nine, 'set 9 re-uses the set 3 exam content byte for byte'
n = len(json.loads(three)['items'])
parts, md = exam_g1.administer([S + 'set3-exam.json', S + 'set9-exam.json'], examine)
assert list(parts['packets']) == ['set3', 'set9'], list(parts['packets'])               # two results, nothing overwritten
assert parts['packets']['set3'] == parts['packets']['set9']
a3, a9 = parts['administrations']
assert a3['content_id'] == a9['content_id'] and a3['content_sha256'] == a9['content_sha256'] == hashlib.sha256(three).hexdigest()
assert parts['unique_exam_items'] == n and parts['administered_items'] == 2 * n and parts['report_version'] == 2
parts2, _ = exam_g1.administer([S + 'set3-exam.json', S + 'set3-exam.json'], examine)
assert list(parts2['packets']) == ['set3', 'set3#2'] and parts2['unique_exam_items'] == n   # the same file twice: still two entries
all_files = sorted(S + p.name for p in (REPO / S).glob('*-exam.json'))
parts3, _ = exam_g1.administer(all_files, examine)
assert len(parts3['packets']) == len(all_files) and parts3['administered_items'] == sum(a['items'] for a in parts3['administrations'])
assert {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (REPO / S).glob('*.json')} == before       # sealed files unchanged
print(f'PASS exam identity: set3 and set9 kept apart ({n} questions each, {n} distinct), same file twice kept apart, '
      f'{len(all_files)} exam files administered, sealed bytes unchanged')
