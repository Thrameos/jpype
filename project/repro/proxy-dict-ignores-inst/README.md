# JProxy(dict=, inst=) never looks up a method in inst

**Wrong**: the user guide, section JProxy, Notes and Best Practices: "If a method is not found in the dictionary, JPype will attempt to resolve it in the instance." It does not. Java gets `NoSuchMethodError`, or, if the interface has a default method, **the default runs and its value is returned** although `inst` has the method. (The same section also says that giving both `dict` and `inst` raises `TypeError`, which it does not.)

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: the method of `inst`.

**Seen**: 3 of 3 runs.

**Control**: `inst` alone, and `dict` with the methods in it.

**Cause**: `JPProxyIndirect::getCallable` falls back from the dictionary to the proxy object itself (`m_Instance`), not to the target `inst` (`m_Target`) (`native/common/jp_proxy.cpp`).

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
