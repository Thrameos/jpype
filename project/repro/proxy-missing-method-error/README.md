# A JProxy without a method raises NoSuchMethodError, not NotImplementedError

**Wrong**: the user guide, section JProxy, Error Handling: "If neither the dictionary nor the instance provides the required method, a NotImplementedError will be raised." The call raises `java.lang.NoSuchMethodError`.

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: `NotImplementedError`.

**Seen**: 3 of 3 runs.

**Control**: the same proxy with the method. `@JImplements` without the method raises `NotImplementedError` when the object is made.

**Cause**: `JPypeProxy.invoke` ends in `throw new NoSuchMethodError(...)`, with a comment that this should never happen because proxies are checked when created. `JProxy` does not check.

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
