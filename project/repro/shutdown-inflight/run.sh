#!/bin/bash
# Usage: run.sh <python> <script> <runs>        e.g.  run.sh /tmp/venv/bin/python conv3.py 12
# Counts each run as CLEAN, CRASH or HANG, and prints a tally.  Exits 0 always;
# read the tally.  Set LOCK=<file> to serialise with other users of the machine.
#   CLEAN  prints "shutdown returned" and exits 0
#   HANG   faulthandler's 20 s timeout fired ("Timeout (0:00:20)")
#   CRASH  killed by a signal (exit code >= 128) and not a hang
#   OTHER  anything else; look at the log
# The classifier is only trusted after the three controls come out right:
#   run.sh python3 control_clean.py 3   -> CLEAN 3
#   run.sh python3 control_hang.py  1   -> HANG 1     (takes 20 s)
#   run.sh python3 control_crash.py 3   -> CRASH 3
py=$1; script=$2; n=${3:-12}; here=$(cd "$(dirname "$0")" && pwd)
clean=0; crash=0; hang=0; other=0; log=${LOGDIR:-${TMPDIR:-/tmp}}/shutdown-inflight.$$.log
: > "$log"
run1() { timeout 60 "$py" -I "$here/$script" > "$log.cur" 2>&1; echo $? > "$log.rc"; }
for i in $(seq 1 "$n"); do
  if [ -n "$LOCK" ]; then flock "$LOCK" bash -c "$(declare -f run1); py='$py'; script='$script'; here='$here'; log='$log'; run1"; else run1; fi
  rc=$(cat "$log.rc"); out=$(cat "$log.cur")
  if   echo "$out" | grep -q "Timeout (0:00:20)";                          then hang=$((hang+1));  kind=HANG
  elif [ "$rc" -eq 0 ] && echo "$out" | grep -q "shutdown returned";       then clean=$((clean+1)); kind=CLEAN
  elif [ "$rc" -ge 128 ];                                                   then crash=$((crash+1)); kind=CRASH
  else other=$((other+1)); kind=OTHER; fi
  echo "run $i rc=$rc $kind" >> "$log"; echo "$out" | grep -v "^WARNING" | tail -3 >> "$log"
done
rm -f "$log.cur" "$log.rc"
echo "runs=$n CLEAN=$clean CRASH=$crash HANG=$hang OTHER=$other   (log: $log)"
