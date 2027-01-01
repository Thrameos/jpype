# `shutdownJVM()` while other threads look up classes crashes or hangs

Four daemon threads call `JClass` while the main thread shuts down. Most runs die with SIGSEGV
after `Fatal error in exception handling` (in `toJava()` under `newWrapper`). A few hang with
the main thread inside `shutdownJVM()` and the others inside `JClass`.

Run: `python repro.py [runs]` (`JAVA_HOME` set, default 30 runs, one process at a time).
Control: with no other threads the shutdown returns.
The hang is the fault of jpype-project/jpype#1766 (a thread parked in the JVM holds the GIL).
The crash was not seen on the branch of pull request #1854; the hang was.

Versions seen: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
