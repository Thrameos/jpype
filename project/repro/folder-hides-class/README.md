# A folder named like a class hides the class

Wrong: with `p/Foo.class` and a folder `p/Foo/` that holds only data files (a common way to
keep the resources of one class), `from p import Foo` and `JPackage("p").Foo` give a Java
package.  Calling it raises `TypeError: Package `p.Foo` is not callable`.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: the class, as Java and `JClass("p.Foo")` give it.
Seen: 3 of 3 runs, folder and jar.
Cause: `JPypePackage.probe` asks for a package before it asks for a class, and any folder is
a package.
Control: the same class without the folder; `JClass("p.Foo")`.
Versions: JPype master and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
