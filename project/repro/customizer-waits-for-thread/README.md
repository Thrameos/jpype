# A class customizer that waits for a thread can hang for ever

## Claim
A `__jclass_init__` hook runs while the thread creating the class holds the
monitor taken in `org.jpype.JPypeContext.newWrapper`. Another thread that needs
a class without a Python wrapper blocks on that monitor. If the hook waits for
that thread, neither proceeds.

## Run
    python repro.py            # exit 1 while the hang is there, 0 when gone
    python repro.py control    # the only difference: the class was used once before
    python repro.py return     # the thread gets the new class as a return value
    python repro.py timed      # the hook waits 5 s only

Set `JAVA_HOME` to get a Java thread dump (`jstack`) 12 s into a hung run.
The child is killed after 30 s. No Java source is needed.

## Expected
Every mode finishes and prints `OK`, or an error is raised.

## Seen (JDK 25; 5 runs of each mode on each build)
| build | fault | return | control | timed |
|---|---|---|---|---|
| 1.8.2.dev0, Python 3.12 | 5/5 hang | 5/5 hang | 0/5 | 0/5 |
| 1.8.2.dev0, Python 3.14t, GIL off | 5/5 hang | 5/5 hang | 0/5 | 0/5 |
| 1.7.1, Python 3.12 | 5/5 hang | 5/5 hang | 0/5 | 0/5 |

Thread dump of a hung run:

    "main"      locked <0x...> (a org.jpype.manager.TypeFactoryNative)
                at org.jpype.JPypeContext.newWrapper
    "Thread-1"  BLOCKED, waiting to lock <0x...> (same object)
                at org.jpype.JPypeContext.newWrapper

In `timed` the thread is still alive when the 5 s wait ends and completes as
soon as the hook returns.

## Control
`control` uses `java.util.ArrayDeque` once before the customized class is
created. Nothing else differs and it finishes.
