# `registerDomain` with a name below a real Python package

Wrong: after `registerDomain("mypkg.jutil", alias="java.util")`, where `mypkg` is a Python
package, importing `mypkg.jutil` in any form raises `AttributeError`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the alias imports as a top level alias does.
Seen: 3 forms fail, 3 of 3 runs.
Control: a top level alias and a real submodule of `mypkg` import.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
