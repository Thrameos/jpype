# One `onJVMStart` function that raises stops all the later ones

`startJVM` raises the error, the JVM stays up, and the functions registered after the failing one
never run.  JPype's own are among them: when a user function is registered before
`import jpype.dbapi2`, that module is left half set up and fails later with an unrelated
`TypeError`.  Related: #1883 (`shutdownJVM` after such a start).

Run: `python repro.py` with `JAVA_HOME` set.
Expected: the later functions run, or the state says why they did not.
Control: without the failing function the later one runs.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
