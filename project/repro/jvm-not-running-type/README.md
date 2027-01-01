# `JPackage` before `startJVM` raises `RuntimeError`, not `JVMNotRunning`

`JClass` raises `JVMNotRunning` before the start.  An attribute of `JPackage` raises a plain
`RuntimeError`, which `except JVMNotRunning` does not catch.

Run: `python repro.py`.
Expected: `JVMNotRunning`.
Control: `JClass`.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
