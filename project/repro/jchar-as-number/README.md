# A `JChar` given as `java.lang.Number` arrives as a `Long`

Wrong: a `Character` is not a `Number`, and javac rejects the call.  JPype accepts a
`JChar` there and Java receives a `java.lang.Long` holding the code of the character.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: `TypeError`.
Seen: 3 of 3 runs.
Control: an `Object` parameter receives a `java.lang.Character`.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
