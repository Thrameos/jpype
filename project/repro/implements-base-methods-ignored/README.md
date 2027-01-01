# JImplements ignores inherited methods

Wrong: a class with `@JImplements` does not count the methods of its base class and raises `NotImplementedError`.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: inherited methods count.

Seen: `NotImplementedError: Interface 'java.lang.Runnable' requires method 'run' to be implemented.`. 3 of 3 runs on master.

Control: the method in the class itself.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
