#!/bin/bash
# Zeddybase exam watcher, on big core 5, read-only on the run:
#   tracker (z111/exam/tracker.py) at every save (every 25 lessons)
#   sealed set exam (z111/exam/exam_g1.py over r12-run.json g1_exams) at every Sleep (every 100 lessons)
cd "$(dirname "$0")/../.." || exit 1   # Batch 04: the repo this watcher belongs to
RUN=$(python3 -I -c "import json;print(json.load(open('z111/engine/r12-run.json'))['run_dir'])")
OUT=$RUN-exam; mkdir -p $OUT records/tracker
N=$(python3 -I -c "import json;print(json.load(open('z111/engine/r12-run.json'))['lessons'])")
while true; do
  left=0; S=25
  while [ $S -le $N ]; do
    P=$(printf '%05d' $S)
    if [ ! -f records/tracker/tracker-$P.md ]; then
      left=1
      if [ -f $RUN/joint-$P.json ]; then sleep 20
        nice -n 10 taskset -c 5 python3 -I z111/exam/tracker.py $S >> $OUT/exam-watch.log 2>&1; fi
    fi
    if [ $((S % 100)) -eq 0 ] && [ -f $RUN/joint-$P.json ] && ! python3 -I z111/exam/exam_admin.py verify $S > /dev/null 2>&1; then
      left=1   # 2026-12-27: done only when the published result is committed and verified (exam_admin.py), not when a file exists
      nice -n 10 taskset -c 5 python3 -I z111/exam/exam_admin.py administer $S >> $OUT/exam-watch.log 2>&1
    elif [ $((S % 100)) -eq 0 ] && [ ! -f $RUN/joint-$P.json ]; then left=1
    fi
    S=$((S+25))
  done
  [ $left -eq 0 ] && break
  sleep 60
done
echo "watcher done $(date -u)" >> $OUT/exam-watch.log
