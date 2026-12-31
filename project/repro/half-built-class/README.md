# A second thread can get a Java class before its inner classes are attached

**Claim.** When two threads ask for one Java class for the first time, one of
them can get a class object that lacks something it has a moment later.

## Run
    javac -d classes demo/*.java
    python repro.py race 200
    python repro.py warm 200     # control
For a free-threaded Python set `PYTHON_GIL=0`.

Two threads call `JClass` for the same `java.lang.Class`; the second starts up to
3 ms later. Each looks at once for the inner classes `A` to `H` in the class it
got. Every round uses a new class loader, so the class is new to JPype.

## Expected
Each thread gets a class that has all of `A` to `H`: `incomplete=0`.

## Seen
12 runs of 200 rounds for each row. Every `race` run had incomplete classes.

| build | `race`: rounds incomplete | `warm` (control) |
|---|---|---|
| 1.8.2.dev0, Python 3.12 | 1597 of 2400 | 0 of 2400 |
| 1.8.2.dev0, Python 3.14t, GIL off | 1847 of 2400 | 0 of 2400 |
| 1.8.2.dev0, Python 3.14t, GIL on | 1483 of 2400 | 0 of 2400 |
| 1.7.1, Python 3.12 | 1560 of 2400 | 0 of 2400 |

    example: missing when returned ['A', ... 'H'], still missing after both threads ended []

Both threads get the same object (`two_wrappers=0`). The inner classes are not in
its `__dict__` until the first thread has attached them.

The wrapper is stored on the native class (`setHost` in `PyJPClass_hook`) before
the step that runs the initializers and attaches the inner classes
(`_jclassPost`). A lookup that finds the stored wrapper returns it without
waiting (`PyJPClass_create`).

## Control
`warm`: the second thread asks after the first one has its class; nothing else
differs. `incomplete=0` in every run.
