# Ctrl-C does not interrupt Java when the JVM was started by another thread

Wrong: after `startJVM(interrupt=False)` on a worker thread, SIGINT does not wake a
`Thread.sleep` or `Object.wait` of the main thread; `KeyboardInterrupt` comes when the
call is over.
Run: `python repro.py` with `JAVA_HOME` set (Linux, about 30 s).
Expected: the call is interrupted, as when the main thread started the JVM.
Seen: 6 s, the whole call, against 1 s (the time of the signal) in the control.
Control: the same with the JVM started on the main thread.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
