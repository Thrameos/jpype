# A Java proxy cannot be unpickled when its interface came with `addClassPath`

Wrong: `JUnpickler` raises `ClassNotFoundException` for the interface of a
`java.lang.reflect.Proxy` when the interface was added with `addClassPath()` after the JVM
started. `Decoder` replaces `resolveClass` but not `resolveProxyClass`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the proxy object.
Seen: 3 of 3 runs.
Control: a plain object from the same folder loads; with the folder on the class path at
start the proxy loads.
On 1.7.1 the plain object fails too (the part fixed by #1729), so the control fails there.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
