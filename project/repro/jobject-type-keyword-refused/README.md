# JObject(x, type=...) is documented but raises TypeError

Wrong: the documented argument `type=` raises `TypeError: _JObjectFactory() got an unexpected keyword argument 'type'`.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the cast that `JObject(5, JInt)` makes.

Seen: `TypeError`. 3 of 3 runs on master.

Control: `JObject(5, JInt)`.

Cause (from reading the code): the argument of `_JObjectFactory` is called `tp`.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
