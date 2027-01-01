# `__module__` of a customized class is the customizer's Python module

Wrong: `java.util.List.__module__` is `jpype._jcollection`, `java.lang.String.__module__`
is `jpype._jstring`, so `inspect.getsourcefile(java.util.List)` names a JPype file.
A user customizer puts its own module there.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the Java package, as `java.util.ArrayList.__module__` is `java.util`.
Seen: 3 of 3 runs.
Control: a class with no customizer gives its package.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
