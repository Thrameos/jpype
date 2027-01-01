# `toString()` of JPype's signal handler raises `KeyboardInterrupt`

Wrong: with `startJVM(interrupt=False)`, Java code that holds the previous `SIGINT` handler (as
`sun.misc.Signal.handle` returns it) and calls `toString()` or `hashCode()` on it, for a log line for example,
interrupts the program.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: a text and a number.
Seen: 3 of 3 runs.
Control: the handler is taken and put back without a call on it.
Versions: JPype master (cbcc5e94) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
