# Packages whose names end in an underscore or are Python keywords

Wrong: a Java package `com.foo.class_` cannot be reached by `import` or `JPackage`.
`import org.x.in_.Foo` (Java package `org.x.in`) raises `KeyError`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: these work as `JClass` and `from org.x.in_ import Foo` do.
Seen: `AttributeError` (no attribute 'class') and `KeyError: 'org.x.in_'`, 3 of 3 runs.
Control: the same forms on packages `com.foo.klass` and `org.x.out` work.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
