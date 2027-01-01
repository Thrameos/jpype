# A sticky `@JOverride` does not keep the Java method as `_name`

Wrong: with `@JOverride(sticky=True)` and no `rename=`, the replaced Java method is not
kept, so `self._size()` raises `AttributeError`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the user guide says "When a Java method is overridden, it is renamed with a
preceding underscore"; `sticky` is listed as an option beside that.
Seen: 3 of 3 runs.
Control: a plain `@JOverride`, and `sticky=True` with `rename="_size"`.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
