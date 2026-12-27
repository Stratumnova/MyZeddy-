"""Sealed set exam for this repo's run (read-only on the run). The exams named in r12-run.json "g1_exams", wordings never taught.
For each item, three readings:
  free     - the model answers on its own (no help) and stops: the real score (Zed: answers, not printing)
  forced   - every answer byte and the stop are its top choice when given the right bytes before them
  first    - its first answer byte is right
Pass line 65% free answers per subject (Zeddy Grade 1 rule).
Usage: python3 -I exam_g1.py <step>   -> exam_admin.administer: <run>-exam/exam-g1-<step>.json / .md (+ admin-, private/)
Zeddybase Batch 01 (F01): each exam FILE in g1_exams is one administration, keyed by its set name (set9-exam.json -> set9).
The same exam content given for two sets (set 9 re-uses set 3's exam) gives two results instead of one overwriting the other.
Each administration records its exam content id and sha256; unique_exam_items counts distinct questions, administered_items
counts every question asked. Sealed exam bytes are never changed. Reports keep the "packets" layout the apps read."""
import sys, json, hashlib
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
PASS = 0.65
REPORT_VERSION = 2


def administer(files, examine, read=lambda f: (REPO / f).read_bytes()):
    """Run every exam file through examine(item) -> (free_ok, forced_list, raw_bytes). Returns (summary parts, markdown lines)."""
    packets, admins, md, seen, total = {}, [], [], set(), 0
    for f in files:
        raw = read(f); d = json.loads(raw); res = {}
        base = Path(f).name.removesuffix('.json').removesuffix('-exam'); key, n = base, 2
        while key in packets: key, n = f'{base}#{n}', n + 1          # the same file named twice still gets two entries
        for it in d["items"]:
            s = res.setdefault(it["subject"], dict(n=0, free=0, forced=0, first=0, stop=0, wrong=[]))
            want = it["answer"].encode(); ok, r, got = examine(it)
            s["n"] += 1; s["free"] += ok; s["forced"] += all(r); s["first"] += len(got) > 0 and got[0] == want[0]; s["stop"] += r[-1]
            if not ok and len(s["wrong"]) < 5: s["wrong"].append([it["prompt"], it["answer"], got.decode("utf-8", "replace")])
        packets[key] = res
        admins.append(dict(administration=key, file=f, content_id=d.get("packet"), content_sha256=hashlib.sha256(raw).hexdigest(), items=len(d["items"])))
        seen |= {it["prompt"] for it in d["items"]}; total += len(d["items"])
        md += [f"## {key} (exam content {d.get('packet')})"]
        for subj, s in res.items():
            verdict = "PASS" if s["free"] >= PASS * s["n"] else "not yet"
            md.append(f"- {subj}: free {s['free']}/{s['n']} ({verdict}) | forced {s['forced']}/{s['n']} | first byte {s['first']}/{s['n']} | stop {s['stop']}/{s['n']}")
        md.append("")
    return dict(report_version=REPORT_VERSION, packets=packets, administrations=admins, unique_exam_items=len(seen), administered_items=total), md


if __name__ == "__main__":
    # 2026-12-27: the CLI publishes through exam_admin.py: verified boundary identity, the administrations scheduled as of
    # that boundary, a durable publication marker, and a public report without questions or answers (private/ keeps them).
    import importlib.util
    try: _s = importlib.util.spec_from_file_location("exam_admin", REPO / "z111/exam/exam_admin.py"); ea = importlib.util.module_from_spec(_s); _s.loader.exec_module(ea)
    except OSError: raise SystemExit("exam refused: z111/exam/exam_admin.py is missing")
    if len(sys.argv) not in (2, 3) or not sys.argv[1].isdigit(): raise SystemExit(__doc__)
    run_dir = Path(json.loads((REPO / "z111/engine/r12-run.json").read_text())["run_dir"])
    if len(sys.argv) == 3 and Path(sys.argv[2]).resolve() != run_dir.resolve(): raise SystemExit("exam refused: this repo's own run only (Batch 04)")
    try: r = ea.administer(REPO, int(sys.argv[1]))
    except ea.ExamRefused as e: raise SystemExit(f"exam refused: {e}")
    print((run_dir.parent / (run_dir.name + "-exam") / f"exam-g1-{int(sys.argv[1]):05d}.md").read_text())
