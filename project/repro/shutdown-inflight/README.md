# shutdown-inflight

Reproducer for the crash and the hang when `shutdownJVM()` runs while daemon
Java threads are inside Python callbacks that convert arguments (JPype issue
#1761).  Not a CI test: it is probabilistic and needs a quiet machine.

## What it does

`conv3.py` starts six daemon Java threads that run a Python `Runnable`.  The
`Runnable` calls a Java method with an argument that needs a `@JConversion`.
The conversion sleeps (it releases and retakes the GIL), so every thread is
inside Python beneath JPype C++ frames.  The main thread then calls
`jpype.shutdownJVM()`.

## Running it

    ./run.sh <venv-python> conv3.py 12

`<venv-python>` is the python of a disposable venv with the JPype build under
test.  Run at most 12 per pass.  Set `LOCK=/tmp/x.lock` to serialise with
other jobs; load changes the rates.

## Counting rule

| Kind | Meaning |
|---|---|
| CLEAN | prints `shutdown returned` and exits 0 |
| HANG | faulthandler's 20 s timeout fired |
| CRASH | killed by a signal (exit code 128 or more), not a hang |
| OTHER | anything else, read the log |

## Negative controls (run these first)

    ./run.sh python3 control_clean.py 3   -> CLEAN=3
    ./run.sh python3 control_crash.py 3   -> CRASH=3
    ./run.sh python3 control_hang.py  1   -> HANG=1      (20 s)

Checked 2026-12-19: all three read as shown.

## Rates seen (issue #1761, Linux/WSL2, Python 3.12, OpenJDK 25)

| Build | Runs | Clean | Crash | Hang |
|---|---|---|---|---|
| master `aca5e0df` | 25 | 0 | 18 | 7 |
| master plus the thread-park fix (#1762) | 12 | 3 | 2 | 7 |

Small samples on a shared machine.  Re-measure before relying on them.

## Known

- The crash is after `shutdown returned`, during interpreter finalization.
- Catching the forced unwind in every `JP_PY_CATCH` site did not lower it (6 of 25).
- gdb changes the timing and the crash disappears.  HotSpot raises deliberate
  SIGSEGVs for safepoint polls, which gdb stops on.
- The hang is in `_jpype.shutdown`, with and without #1762.
