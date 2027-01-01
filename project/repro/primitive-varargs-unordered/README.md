# f(long...) and f(double...) are not ordered: f() runs double... and f(1) is ambiguous

**Wrong**: a class has `static f(long...)` and `static f(double...)`. `f()` runs `f(double...)`, with no error, and `f(1)` and `f(JInt(1))` raise `TypeError: Ambiguous overloads`. Java runs `f(long...)` for all three, because `long` is more specific than `double`.

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: `f(long...)`.

**Seen**: 3 of 3 runs.

**Control**: the same calls compiled by javac, and `f(JLong(1))`, which runs `f(long...)`.

**Cause**: for two variable arity methods `MethodResolution.isMoreSpecificThan` compares the array types. Neither of `long[]` and `double[]` is assignable to the other, so neither method is ordered first (it returns False both ways). Java compares the element types. `f()` is then an exact match for both and the first in the list is taken, so the result follows the order in which the methods are listed.

**Versions**: JPype 1.8.2.dev0 (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
