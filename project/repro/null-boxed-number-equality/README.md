# An empty boxed number is not equal to itself or to another one

Wrong: for an empty `Integer` `a`, `a == a` is False and `a != a` is True. The same for `Boolean`, `Byte`, `Short`, `Long`, `Float` and `Double`.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: True and False. Java has `null == null`, Python has `None == None`, and `a == None` is True already.

Control: an empty `Character`, `Number` and `String` are equal to another one.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
