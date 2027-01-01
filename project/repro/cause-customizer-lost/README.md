# A failing customizer of a cause removes the whole Java trace

Wrong: when the wrapper of a cause, at any depth, can not be built because its customizer
raises, the Java exception arrives with no `__cause__`, no Java stack frames and no word
about the customizer.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the Java stack frames, and the customizer's error somewhere.
Seen: `__cause__` and `__context__` are None and the traceback names Python frames only.
Control: the same exception without the customizer.
`ex.stacktrace()` still gives the Java text.
Versions: JPype 1.8.2.dev0 (every throw) and 1.7.1 (the first throw only), Python 3.12,
JDK 25, Linux.
