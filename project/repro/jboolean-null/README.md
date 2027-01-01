# `JBoolean` of a null `java.lang.Boolean`

Wrong: `JBoolean(JObject(None, java.lang.Boolean))` is False with no error.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: an error, as `JInt` of a null `Integer` gives, and as Java does.
Seen: False.
Control: storing the null into a `boolean[]` raises. `JInt` of a null `Integer` raises too
(1.7.1 ends the process there, #1692).
`JBoolean(None)` is False, as `bool(None)` is. A Java method that returns a null
`Boolean` gives `None`, so only a hand made typed null shows the difference.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
