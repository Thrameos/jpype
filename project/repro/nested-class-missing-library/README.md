# A nested class that needs an absent library

Wrong: if one nested class extends or implements a type that is not on the class
path, `jpype.JClass("Outer")` raises `NoClassDefFoundError`: the outer class
cannot be used at all. A private nested class does it too.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: as in Java, the outer class works; only the broken nested class fails.
Seen: all three cases (extends, implements, private) raise, 3 of 3 runs.
Control: plain Java with the same files works; in Python the same classes work
with the library present, and a class without that nested class works.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
