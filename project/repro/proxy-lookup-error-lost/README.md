# A failed method lookup on a proxy counts as "not implemented"

Wrong: when looking up the method raises something else than `AttributeError`,
Java gets `NoSuchMethodError`, or, for a method with a default, runs the default
and returns its value. The exception is lost.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the exception, as when the method body raises it.
Seen: 3 of 3 runs.
Control: an exception from the method body arrives; `getattr(x, name, None)`
lets it through; a working lookup calls the Python method.
The user guide says a missing method raises, or falls back to the default.
Versions: JPype 1.8.2.dev0 (3 runs) and 1.7.1 (1 run), Python 3.12, JDK 25, Linux.
