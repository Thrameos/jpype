# With `interrupt=False`, Ctrl-C does not interrupt `time.sleep`

Wrong: after `startJVM(interrupt=False)`, SIGINT does not end a `time.sleep` of the main
thread; `KeyboardInterrupt` comes when the sleep is over.
Run: `python repro.py` with `JAVA_HOME` set (Linux, about 10 s).
Expected: the sleep is interrupted, as in plain Python.
Seen: after 6 s, the whole sleep, against 1 s in the control.
Control: the same without a JVM.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
