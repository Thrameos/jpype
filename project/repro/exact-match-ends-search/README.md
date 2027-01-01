# An "exact" candidate ends the search before the static and varargs rules

Wrong, in two ways:

* A class has `s()` and `static s(X)`.  Java reads `X.s(x)` as the static method.  JPype runs
  one or the other depending on the order of the two declarations.
* A class has `self()` and `static self(Object...)`.  Called with no argument on an object of
  a subclass, JPype runs the static varargs method.  Java runs `self()`.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: the choice of Java.
Seen: 3 of 3 runs.  1.7.1 has the first; in the second it takes the static method too and then
crashes (`double free or corruption`).
Cause: `JPMethodDispatch::findOverload` stops at the first candidate rated exact.  An instance
method with no parameters is exact for the unbound call, as `static s(X)` is, so the first in
the list wins.  An empty varargs list is exact, while the inherited `self()` is not, because
the object is of a subclass.
Checked: with that shortcut removed, all calls give Java's choice.
Control: the calls made in Java, and `self()` on an object of the declaring class.
Versions: JPype master and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
