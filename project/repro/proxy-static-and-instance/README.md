# A `Proxy` with a static and an instance `foo()`

Wrong: a `java.lang.reflect.Proxy` over an interface with a static `foo()` and one with
an instance `foo()`, listed in that order: `obj.foo()` raises `TypeError: No matching
overloads found`. With the other order it works.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the instance method is called.
Seen: 3 of 3 runs.
Control: a plain class implementing both works, as does the call from Java.
Versions: JPype 1.8.2.dev0 (1.7.1 works, 3 of 3 runs), Python 3.12, JDK 25, Linux.
