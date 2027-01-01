# `@JImplementationFor` refuses a Java class, which the user guide allows

Wrong: `JImplementationFor(java.util.ArrayList)` raises `TypeError`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: what the user guide says: "requires the class name as a string, a Java class
wrapper, or a Java class instance". The docstring says `str`, so the guide may be the
wrong one.
Seen: 3 of 3 runs.
Control: the name as a string is accepted.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
