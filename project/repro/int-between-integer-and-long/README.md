# f(1) is ambiguous between f(Integer) and f(Long)

Wrong: with `f(Integer)` and `f(Long)`, `f(1)` raises `TypeError: Ambiguous overloads`.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: `f(Integer)`, as Java runs for `f(1)`.

Seen: `TypeError: Ambiguous overloads`. 3 of 3 runs on master.

Control: the call in Java, and `f(java.lang.Integer(1))`.

Versions: JPype master (`cbcc5e94`), CPython 3.12, JDK 25, Linux x86-64. It does not occur on 1.7.1.
