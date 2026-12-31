# Keyword arguments of `JObject`

Wrong: `JObject(v="a")` and the documented `JObject(value="a")` return a new
`java.lang.Object`. The documented `type=` raises `TypeError`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the value is converted, as `JObject("a")` does, or the call is refused.
Seen: as described, 3 of 3 runs.
Control: the positional forms give `java.lang.String` and `java.lang.Integer`.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
