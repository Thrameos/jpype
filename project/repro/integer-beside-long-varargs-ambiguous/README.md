# f(Integer) beside f(long...) is ambiguous for every Python int (regression from 1.7.1)

**Wrong**: with `static f(Integer)` and `static f(long...)`, `f(2)` and `f(2**40)` raise `TypeError: Ambiguous overloads`. 1.7.1 runs `f(long...)` for both.

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: the choice of Java: `f(Integer)` for 2, and `f(long...)` for 2**40, which no `Integer` holds.

**Seen**: `TypeError: Ambiguous overloads`. 3 of 3 runs on master.

**Control**: the same calls compiled by javac, and `f(JLong(2**40))`, which runs `f(long...)`.

**Cause**: since 65204091 (#1098) a Python int converts to `Integer`, whatever its value, at the same rank as to `long...`. `MethodResolution.isMoreSpecificThan` orders neither method first, because `Integer` is not assignable to `long`.

**Related**: ordering the fixed method first, as Java does, is not enough for 2**40: it would then raise `OverflowError`, because the value is not looked at when the method is chosen (#1875 is the same for `int`).

**Versions**: JPype 1.8.2.dev0 (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64. It does not occur on 1.7.1.
