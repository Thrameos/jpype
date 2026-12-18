# SIGINT race in the test's own timer (free-threaded Python)

Reproducer for a flake seen once in CI on Linux with free-threaded Python 3.15t:
`test_signals.py::SignalInterruptRaceTest::testBlockingCallRaisesKeyboardInterrupt`
failed with `trial 1: KeyboardInterrupt arrived late`.

**Cause: a race in the test, not in JPype.** The old script called
`timer.start()` outside the inner `try`. The timer fires 10-50 ms later, and on a
loaded machine `Timer.start()` itself can take longer than that (it waits for the
new thread to start). The SIGINT then lands inside `timer.start()`, outside the
`try`, and is reported as "arrived late". The fix is to start the timer inside the
`try` (`race_new*.py`, and the current `test_signals.py`).

This is not a clean CI test: it needs a loaded, CPU-limited machine to fail at
all, so it is kept here as a record, not as a test.

## Files

| File | What it is |
|------|-----------|
| `race_old.py` | The old test script, 10-50 ms timer delay |
| `race_old_short.py` | Same, 1-5 ms delay (fails far more often) |
| `race_old_tb.py` | Same as `race_old.py`, prints the traceback of the late interrupt |
| `race_new.py`, `race_new_short.py` | The fixed script (timer started inside the `try`) |
| `child.py` | Instrumented child: records which phase each KeyboardInterrupt arrives in and holds a window afterwards to catch a second or stale interrupt |
| `gap.py` | Pure-Python probe of how long `Timer.start()` takes under load (no signals, no JVM) |
| `runchild.py` | Driver: N batches of C concurrent children plus busy-loop "burner" processes (started and killed by pid) |

## Running (free-threaded interpreter with jpype installed)

```
cd project/repro/sigint_timer_race
# N batches, C concurrent children, B burners, tag, script, trials
taskset -c 0-1 python runchild.py 8 4 8 old_short race_old_short.py 200   # about 44% "arrived late"
taskset -c 0-1 python runchild.py 8 4 8 new_short race_new_short.py 200   # 0
taskset -c 0-1 python runchild.py 15 4 8 old race_old_tb.py 200            # about 3.6%
PYTHON_GIL=1 taskset -c 0-1 python runchild.py 8 4 8 x race_old_short.py 200  # 0 (GIL on)
```

`runchild.py` uses the interpreter that runs it and writes its log to
`$TMPDIR/sigint_race_<tag>.log`. `taskset` is Linux only.

## Results (CPython 3.14.7t, GIL off, JDK 25)

| Variant | Failures |
|---------|----------|
| Old, 10-50 ms, 2 CPUs + 8 burners | 5 of 140 children |
| Old, 1-5 ms, 2 CPUs + 8 burners | 14 of 32 |
| Old, 1-5 ms, no burners | 3 of 32 |
| New, 10-50 ms and 1-5 ms | 0 of 60 and 0 of 32 |
| Old, either delay, `PYTHON_GIL=1` | 0 of 60 and 0 of 32 |

All 19 old-script failures show the same traceback: `timer.start()` ->
`threading.py` `self._started.wait()`. The old script did not fail at 16 CPUs
with 16 burners, so a quiet machine will not show it. With `child.py`, 11,200
SIGINTs (6,400 at 0-3 ms delay and 4,800 at 10-50 ms) each produced exactly one
KeyboardInterrupt: no double delivery, no stale interrupt, no InterruptedException.
`gap.py` shows `Timer.start()` taking over 10 ms in 7-12% of calls under that load.
