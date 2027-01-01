# A more specific static overload loses to a general instance one

Wrong: a class has `f(Object)` and `static f(CharSequence)`.  Called on an object with a
string, JPype runs `f(Object)` and says nothing.  Java runs the static method.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: `static f(CharSequence)`.
Seen: 3 of 3 runs, and on 1.7.1.
Cause: `MethodResolution.isMoreSpecificThan` puts the declaring class in front of the
parameters of an instance method only, so the two lists differ in length and neither method
is ordered before the other; `JPMethodDispatch::findOverload` then prefers the instance one.
Checked: with the declaring class left out of the comparison, both calls run the static one.
Control: the same call on the class, and the call made in Java.
Versions: JPype master and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
