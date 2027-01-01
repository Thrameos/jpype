# matchReport() prints a derived match as UNKNOWN

Wrong: for an argument that matches as derived, the report says UNKNOWN.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: DERIVED.

Seen: UNKNOWN for `Collections.unmodifiableList(ArrayList())`. 3 of 3 runs on master.

Control: `_canConvertToJava` calls an `ArrayList` for `List` derived, and the call works.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
