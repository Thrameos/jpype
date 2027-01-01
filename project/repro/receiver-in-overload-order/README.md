# The declaring class takes part in the choice between overloads

Wrong: when two overloads are declared in different types (superclass and subclass, or class
and interface), JPype also orders them by the declaring type.  Java orders by the parameters
only.  With `A.k(Number)` and `B extends A` adding `k(Object)`, `B().k(Integer)` runs
`k(Object)` with no error.  With an interface `q(String)` and a class `q(Object)`, a Java string
is ambiguous.  With a varargs `equals(Object...)` from an interface, `equals(None)` is
ambiguous, also with a cast of the null.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the choice of Java.
Seen: 3 of 3 runs.  1.7.1 has the first two; there `equals(None)` and the cast run `Object.equals` with no error.
Cause (from the source): `MethodResolution.isMoreSpecificThan` puts the declaring class of an
instance method in front of its parameter types.
Control: both methods in one class, and a Python `str`, give Java's choice.
Versions: JPype 1.8.2.dev0 and 1.7.1 (see above), CPython 3.12, JDK 25, Linux x86-64.
