# `JObject(x)` refuses a subclass of float, int or str, and numpy scalars

Wrong: `JObject(x)` raises `TypeError: Unable to determine the default type` for a float or
str subclass, an `IntEnum`, and numpy scalars (`float64` and `str_` are such subclasses).
Run: `python repro.py` with `JAVA_HOME` set (numpy for the last part).
Expected: a Java object, as when the same value is passed where Java takes an `Object`.
Seen: all four parts, 3 of 3 runs.
Control: `JObject` of a plain float, int and str works, and passing the float subclass to a
Java method works.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
