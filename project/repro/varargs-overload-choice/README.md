# A variable-arity method is chosen where Java chooses a fixed one

Java tries methods of fixed arity first and variable arity last. JPype picks the variable-arity
method when its element types match more closely than the fixed parameters.

Run: `python repro.py` (`JAVA_HOME` set). Java itself gives each expected answer.
Expected: `f(long)` for an `int` beside `f(int...)`; `f(double)` beside `f(int...)`;
`f(Object,Object)` beside `f(String...)`; `f(Object)` beside `f(String,String...)`.
Seen: JPype called the variable-arity method in all four, with no error, 3 of 3 runs.
Control: calls that only one method fits, or that match the fixed method exactly, agree with Java.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
