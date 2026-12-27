"""R12 W001 byte exam (read-only on the run). Scores byte usage, not answers: EOS and anything after the
character's bytes are ignored. Exam prompts ('echo: X') never appear in W001 (release checks this).
  per character : how many of its bytes come out in the right place, in order
  per byte value: how often it is produced where it is expected (lead bytes and second/third bytes separately)
  utf-8         : for multi-byte characters, whether the lead byte is followed by a valid continuation byte
  map           : weights whose output is each byte; weights shared across characters (removal hurts 2+)
Usage: python3 -I exam_bytes.py <step> [--ablate]   -> writes exam-<step>.json / .md in live-runs/<run>-exam/"""
import sys, json, collections
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "z111/engine"), str(REPO)]
import trainer_candidate as tc
from completion_candidate import observe
step = int(sys.argv[1]); ABLATE = "--ablate" in sys.argv
root = Path(tc.RUN["run_dir"]); out_dir = root.parent / (root.name + "-exam"); out_dir.mkdir(exist_ok=True)   # outside the run folder
items = json.loads((REPO / tc.RUN["sealed_exam_file"]).read_text())["items"]
m, _, _ = tc.Trainer.load_neural(root / f"neural-{step:05d}.npz")

def run(model, it, budget=8):
    o = observe(model, it["prompt"].encode(), budget); want = it["answer"].encode(); got = o.raw
    inplace = 0
    for i, b in enumerate(want):
        if i < len(got) and got[i] == b: inplace += 1
        else: break
    lead_ok = len(got) > 0 and got[0] == want[0]
    cont_valid = len(want) == 1 or (len(got) > 1 and 0x80 <= got[1] <= 0xBF)
    return dict(c=it["answer"], bytes=len(want), inplace=inplace, all_bytes=inplace == len(want), lead=lead_ok,
                cont_valid=cont_valid, got=got[:4].hex())
res = [run(m, it) for it in items]
by_byte = collections.defaultdict(lambda: [0, 0])          # (byte, role) -> [right, asked]
for r, it in zip(res, items):
    want = it["answer"].encode()
    for i, b in enumerate(want):
        key = (b, "lead" if i == 0 else "cont")
        by_byte[key][1] += 1; by_byte[key][0] += int(r["inplace"] > i)
into = collections.Counter(int(k.split(":")[2]) for k in m.params if k[0] in "do")
need = sorted({b for it in items for b in it["answer"].encode()})
single = [r for r in res if r["bytes"] == 1]; multi = [r for r in res if r["bytes"] > 1]
summary = dict(step=step, weights=len(m.params),
    single_byte=dict(n=len(single), right=sum(r["all_bytes"] for r in single)),
    multi_byte=dict(n=len(multi), all_bytes=sum(r["all_bytes"] for r in multi), lead_right=sum(r["lead"] for r in multi),
                    second_byte_valid=sum(r["cont_valid"] for r in multi)),
    bytes_in_place=f"{sum(r['inplace'] for r in res)} of {sum(r['bytes'] for r in res)}",
    distinct_bytes=dict(needed=len(need), produced_somewhere=sum(1 for k, v in by_byte.items() if v[0] > 0),
                        with_a_weight=sum(1 for b in need if into[b] > 0)),
    byte_table={f"0x{b:02x}:{role}": f"{v[0]}/{v[1]}" for (b, role), v in sorted(by_byte.items())})
if ABLATE:
    hits = [it for it, r in zip(items, res) if r["inplace"] > 0]
    base = {it["answer"]: r["inplace"] for it, r in zip(items, res)}
    serves = {}
    for k in list(m.params):
        keep = m.params.pop(k)
        try: broke = [it["answer"] for it in hits if run(m, it)["inplace"] < base[it["answer"]]]
        finally: m.params[k] = keep
        if broke: serves[k] = broke
    kind = {"d": "direct", "i": "into hidden", "o": "hidden out", "r": "memory"}
    shared = {k: v for k, v in serves.items() if len(v) >= 2}
    summary["weights_carrying_bytes"] = len(serves)
    summary["shared_2plus"] = dict(n=len(shared), kinds=dict(collections.Counter(kind[k[0]] for k in shared)),
                                   top={k: "".join(v)[:40] for k, v in sorted(shared.items(), key=lambda x: -len(x[1]))[:10]})
(out_dir / f"exam-{step:05d}.json").write_text(json.dumps(dict(summary=summary, items=res), ensure_ascii=False, indent=1))
md = [f"# W001 byte exam at lesson {step}", "", f"weights {summary['weights']}",
      f"- single-byte characters right: {summary['single_byte']['right']} of {summary['single_byte']['n']}",
      f"- multi-byte: all bytes {summary['multi_byte']['all_bytes']}, lead byte right {summary['multi_byte']['lead_right']}, "
      f"valid second byte {summary['multi_byte']['second_byte_valid']} (of {summary['multi_byte']['n']})",
      f"- bytes in place: {summary['bytes_in_place']}",
      f"- distinct bytes: {summary['distinct_bytes']}"]
if ABLATE: md.append(f"- weights carrying bytes {summary['weights_carrying_bytes']}, shared by 2+: {summary['shared_2plus']}")
(out_dir / f"exam-{step:05d}.md").write_text("\n".join(md) + "\n")
print("\n".join(md))
