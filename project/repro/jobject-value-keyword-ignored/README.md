# JObject(value=...) is documented but returns a new java.lang.Object

Wrong: `JObject(v="a")` and the documented `JObject(value="a")` return a new `java.lang.Object`.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the value is converted, as `JObject("a")` does, or the call is refused.

Seen: a `java.lang.Object`. 3 of 3 runs on master.

Control: `JObject("a")` is a `java.lang.String`.

Cause (from reading the code): `JObject.__new__` returns `java.lang.Object()` whenever there is no positional argument, whatever keywords are given.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
