# With `startJVM(interrupt=False)` SIGTERM does not end the process

Wrong: with no Python SIGTERM handler, `kill` does nothing: the JVM handler passes the
signal to Python, which ignores it because its own setting is `SIG_DFL`. A blocking Java
call gets `InterruptedException` instead. `interrupt=False` is the default in an
interactive session.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the process ends, as without JPype.
Seen: 3 of 3 runs.
Control: without a JVM and with `interrupt=True` it ends; a Python handler set after
`startJVM` runs. Windows was not tried.
1.7.1 crashes with SIGSEGV here instead (#1497), so the script says NOT REPRODUCED there.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
