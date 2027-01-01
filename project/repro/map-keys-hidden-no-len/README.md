# len(m.keys()) raises for Hashtable, Properties and ConcurrentHashMap

**Wrong**: the user guide, section Maps: "Java classes that implement `java.util.Map` behave like Python dictionaries." On these three `m.keys()` is a Java `Enumeration`, which has no `len()` and can be used only once.

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: the keys, as for `HashMap`.

**Seen**: 3 of 3 runs.

**Control**: `HashMap`.

**Cause**: the Java method `keys()` of the class comes before `_JMap.keys`, which the customizer of the interface `java.util.Map` adds (`jpype/_jcollection.py`). A repair hides the Java `keys()` under that name, which changes what code that uses the `Enumeration` gets.

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
