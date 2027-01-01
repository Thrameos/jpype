# One entry with `./` or `../` in a jar: no package of that jar can be imported

Wrong: a jar that has an entry such as `./readme.txt` works for Java and for `JClass`, but
`from p import A`, `JPackage("p").A` and `dir` raise `java.nio.file.FileSystemNotFoundException:
Unknown filesystem for jar:...`, with no cause.  Other jars of the same package are lost with it.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: the class, as `JClass` gives it.
Seen: 3 of 3 runs, at start and with `addClassPath`.
Cause: the JDK's zip file system refuses such a jar with an `IOException`.
`JPypePackageManager.getPath` drops it and throws `FileSystemNotFoundException`, which
`isJarPackage` does not catch.
Control: the same jar with `readme.txt`; `JClass("p.A")` with the bad jar.
Versions: JPype master and 1.7.1, CPython 3.12, JDK 11, 17, 21 and 25, Linux x86-64.
