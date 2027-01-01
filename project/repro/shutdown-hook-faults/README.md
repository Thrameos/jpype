# Two small faults of the shutdown hooks of `JPypeContext`

* A hook that interrupts the shutdown thread ends the `join`: JPype goes on, and interrupts
  the hooks that are still running.  Java's own hooks are joined again after an interrupt.
* `removeShutdownHook` and `addShutdownHook` call the `equals` of the given `Thread` while they
  hold the lock of the hook list.  An `equals` that waits for a thread which adds a hook does not
  return.  1.7.1 does not (it adds without a lock).  Contrived: few classes override `equals` of
  a `Thread`.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: the first hook finishes; the other thread can add its hook.
Seen: 3 of 3 runs.
Control: without the interrupting hook the first hook finishes.
Versions: JPype master and 1.7.1 (the first); the second only with the open #1727, which adds the lock, CPython 3.12, JDK 25, Linux x86-64.
