# shutdownJVM() unblocks signals that the program had blocked

Run: `python repro.py` with `JAVA_HOME` set.

Wrong: a program blocks signals with `signal.pthread_sigmask()` after `startJVM()`. After `shutdownJVM()` they are no longer blocked, so a `SIGTERM` or `SIGUSR1` that comes then can end the program.
Expected: the same signals are blocked before and after.
Cause: not proven. The JVM probably puts back the signal mask that the thread had when it joined the JVM. JPype does not save the mask around the shutdown.
Control: without `shutdownJVM()` they stay blocked.
Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 17 and 25, Linux x86-64.
Related: #1719 puts back signal handlers after the shutdown, not the mask.
