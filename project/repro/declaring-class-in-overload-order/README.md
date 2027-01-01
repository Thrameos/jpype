# The class that declares a method takes part in the choice between overloads: a wrong one runs silently

Wrong:

JPype counts the declaring class as one more parameter when it orders the overloads of instance methods. Java compares the parameters only.

- `A` has `k(Number)`, its subclass `B` adds `k(Object)`. `B().k(java.lang.Integer(1))` runs `k(Object)`, without an error.
- An interface has `q(String)`, the class `q(Object)`. `q(java.lang.String("s"))` is ambiguous.
- An interface has `equals(Object...)`. `x.equals(None)` is ambiguous on an object of a class that implements it.
- A class has `f(Object)` and `static f(CharSequence)`. `a.f("s")` runs `f(Object)`, without an error (it was case 1 of #1888).

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the choice of Java: `k(Number)`, `q(String)`, `Object.equals`, the static `f`.

Seen: `k(Object)`, ambiguous, ambiguous, `f(Object)`. 3 of 3 runs on master.

Control: the same calls compiled by javac, and `k` with both methods in one class.

Cause (from reading the code): `MethodResolution.isMoreSpecificThan` puts the declaring class in front of the parameters of an instance method only. With two instance methods the declaring type decides the order; with a static and an instance method the two lists differ in length, neither is ordered first, and `findOverload` prefers the instance one.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
