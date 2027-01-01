# A `JChar` converts implicitly to a boxed number

Wrong: a `JChar` is accepted where Java takes an `Integer`, `Long` or `Double` (also
`Short`), which javac rejects.  On a class with `equals(Integer)`, `x.equals(JChar("c"))`
runs that method, where Java runs `Object.equals`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: `TypeError`, and `equals` False as in Java.
Seen: 3 of 3 runs.  1.7.1 refuses all of these, so this is a regression (since 1.8.0).
Control: a `Character` parameter takes the `JChar`; Java itself answers `equals`.
Versions: JPype 1.8.2.dev0, not in 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
