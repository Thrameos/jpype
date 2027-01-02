# A class with f(Cloneable), f(Cloneable...), f(Serializable), f(Serializable...) hangs JPype for ever

Run: `python repro.py` with `JAVA_HOME` set (about 25 seconds).

Wrong: the first use of such a class from Python never returns.  javac compiles it and Java calls it.
Expected: the class, or at worst an ambiguity error at a call.
Cause: `MethodResolution.isMoreSpecificThan` gives a cycle (`f(Cloneable...)` < `f(Serializable)` <
`f(Serializable...)` < `f(Cloneable)` < `f(Cloneable...)`), and the loop in `sortMethods` has no way out of a cycle.
Control: the same class without one of the four.
Versions: master (`cbcc5e94`) and 1.7.1, 3 of 3 each, CPython 3.12, JDK 25, Linux x86-64.
Weak: such overloads are unusual; no real library with them was looked for.
