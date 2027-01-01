# An anonymous subclass of a local class is named null$Anonymous

Wrong: the name of the Python type of an anonymous subclass of a local class begins with `null`.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the name of the class.

Seen: `null$Anonymous`. 3 of 3 runs on master.

Control: an anonymous subclass of a named class has a name without `null`.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
