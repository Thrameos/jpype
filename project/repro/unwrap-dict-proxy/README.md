# JProxy.unwrap() of a proxy made with dict= and inst= returns an internal object

Run: `python repro.py` with `JAVA_HOME` set.

Wrong: `JProxy.unwrap(JProxy(intf, dict=d, inst=obj))` returns the internal `_JFromDict` that holds `d`.
Expected: `obj`, which is what `convert=True` gives for the same proxy when Java hands it back.
Cause: `PyJPProxy_inst` (`__javainst__`, `pyjp_proxy.cpp`) returns `m_Dispatch`, not `m_Target`.
Control: with `inst=` alone, `unwrap()` returns `obj`.
Versions: master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
Weak: `unwrap()` is not in the user guide; low.
