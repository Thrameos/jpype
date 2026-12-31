# A Java exception of an anonymous class

Wrong: `repr(e)` crashes the Python process (SIGSEGV), `e.args` is None, and
`isinstance(e, jpype.JException)` is False, thrown or returned.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the anonymous class behaves as a named one.
Seen: all six checks fail for the anonymous class, 3 of 3 runs.
Control: the same six checks on a named exception class pass.
`except jpype.JException` and `except RuntimeException` still catch it.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
