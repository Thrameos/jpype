# `__setattr__` with a name that is not text

Wrong: `obj.__setattr__(5, 1)` on a Java object raises `AttributeError` with a garbled
message: "Field '" followed by NUL characters.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: `TypeError: attribute name must be string`.
Seen: the garbled message, 3 of 3 runs.
Control: a plain Python object raises the expected `TypeError`.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
