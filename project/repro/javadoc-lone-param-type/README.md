# __doc__: a lone @param gets the type of the first parameter

Wrong: if only the second parameter has a `@param`, its type in `__doc__` is that of the first.

Run: `python repro.py` with `JAVA_HOME` naming a JDK 17 or 21. With JDK 25 no types are shown at all, and the script reports that its control failed.

Expected: `b (String)`.

Seen: `b (int)`. 1 of 1 runs on master.

Control: with both parameters documented the types are right.

Cause (from reading the code): `JavadocTransformer.handleDetails` takes the types in order, one for each documented parameter.

Versions: JPype master (`cbcc5e94`), CPython 3.12, JDK 17, Linux x86-64. On 1.7.1 the script shows nothing: its control fails there.
