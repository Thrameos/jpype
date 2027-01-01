# The second lookup of a failed class raises another error than the first

Wrong: a class whose wrapper failed with a Java exception raises, from the second lookup
on, a rebuilt exception: the Java cause and stack frames are gone. If the exception class
has no constructor taking what JPype passes, a `RuntimeError` is raised instead.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the same Java type, cause and stack as the first time.
Seen: 3 of 3 runs.
Control: the first lookup has all of it.
The release note for #1708 says the first error "is kept and raised again".
1.7.1 raises once and then returns the class, so this part differs.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
