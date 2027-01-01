# An overload that has a winner is reported as ambiguous

Wrong: with `f(Integer)`, `f(Long)` and `f(boolean)`, `f(True)` raises `TypeError: Ambiguous overloads`, although
`f(boolean)` is an exact match.  Without `f(Integer)` the same call works.  `f(1)` is ambiguous too, where Java
runs `f(Integer)`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: `boolean`, and `Integer`.
Seen: 3 of 3 runs.  On 1.7.1 `f(True)` works (and `f(1)` runs `f(boolean)`).
Control: `f(True)` with only `f(Long)` and `f(boolean)`.
Cause (read, not checked by a change): `JPMethodDispatch::findOverload` does not clear the list of tied
candidates when an exact match follows.
Versions: JPype master (cbcc5e94), CPython 3.12, JDK 25, Linux x86-64.
