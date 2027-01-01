# matchReport() prints parameter types without a separator

Wrong: the report puts the parameter types one behind the other, with no separator.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: a separated list.

Seen: `(intint)` for `substring(int,int)`. 3 of 3 runs on master.

Control: the report names the method with two parameters.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
