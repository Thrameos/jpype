# `f(char)` beside `f(Object)` is ambiguous for every int

Java runs `f(Object)` for an int: an int is boxed and is not narrowed to `char`.  JPype matches both
and raises `TypeError: Ambiguous overloads`, for any int, also one that is too large for a char.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: `Object`.
Control: a str of two letters runs `f(Object)`, and Java runs `f(Object)` for 65.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
