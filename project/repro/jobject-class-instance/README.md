# JObject(x, T.class_) raises TypeError

**Wrong**: the user guide, section Java casting: "The second argument should always be a Java type specified using a class wrapper, a Java class instance, or a string." A Java class instance is refused: `TypeError: Invalid type conversion to class java.lang.Object requested.`

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: the same as with the class wrapper.

**Seen**: 3 of 3 runs.

**Control**: the wrapper and the string work.

**Cause**: `_JObjectFactory` in `jpype/_jobject.py` accepts a string or a `_JClass`; a `java.lang.Class` object is neither.

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
