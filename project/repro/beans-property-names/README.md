# `jpype.beans` names its properties unlike Java beans

Two parts:

* `getURL()` becomes the property `uRL`.  `java.beans.Introspector` calls it `URL`.
* `getValue()` and `getvalue()` both become `value`, and one silently replaces the other.  Any method
  that starts with `get` counts, so `gettysburg()` would become `tysburg`.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: `URL`, and two names or a refusal.
Control: `getValue()` alone gives `value`.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
