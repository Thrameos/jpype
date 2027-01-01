# A `Decimal` given as `Object` or `Number` loses its digits

Wrong: `ArrayList.add(Decimal("1.00000000000000000001"))` stores the `java.lang.Double` 1.0.  No error.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: a `java.math.BigDecimal` with the same digits, or an error.
Seen: 3 of 3 runs.
Control: `java.math.BigDecimal(str(d))`.
Note: JPype has no rule for `Decimal`; it is converted because it has `__float__`.
Versions: JPype master (cbcc5e94) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
