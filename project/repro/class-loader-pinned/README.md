# A class that reaches Python keeps its class loader for ever

200 throwaway loaders each load one class. If one instance of it is returned to Python, all
200 loaders stay alive after every reference is dropped.

Run: `python repro.py` (`JAVA_HOME` set).
Control: holding only the `java.lang.Class` object, the loaders are collected.
Versions seen: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
