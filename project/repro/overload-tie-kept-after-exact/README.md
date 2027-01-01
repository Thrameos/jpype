# An overload that has a winner is reported as ambiguous

Wrong: with `f(Integer)`, `f(Long)` and `f(boolean)`, `f(True)` raises `TypeError: Ambiguous overloads`, although `f(boolean)` is an exact match.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: `f(boolean)`.

Seen: `TypeError: Ambiguous overloads`. 1.7.1 runs `f(boolean)`. 3 of 3 runs on master.

Control: `f(True)` with only `f(Integer)` and `f(boolean)`, and the call in Java.

Cause (from reading the code): `JPMethodDispatch::findOverload` does not clear the list of tied candidates when an exact match follows.

Versions: JPype master (`cbcc5e94`), CPython 3.12, JDK 25, Linux x86-64. It does not occur on 1.7.1.
