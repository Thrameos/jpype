# A `char[]` both equal and not equal to a str

Wrong: for `char[]` holding "abc", `a == "abc"` and `a != "abc"` are both True.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: `!=` is False.
Seen: 3 of 3 runs.
Control: a `java.lang.String` gives True and False.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
