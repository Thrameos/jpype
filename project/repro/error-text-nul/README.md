# A JPype error text stops at a NUL character

JPype's own errors are raised from C strings. `JClass("java.lang.Str\0ing")` reports
`Class java.lang.Str`: the rest of the name and of the sentence is gone.

Run: `python repro.py` (`JAVA_HOME` set). Control: a name without NUL is reported whole.
Versions seen: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
