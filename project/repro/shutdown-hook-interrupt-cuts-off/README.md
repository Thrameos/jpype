# A shutdown hook that interrupts the shutdown thread cuts off the other running hooks

Wrong: a hook that interrupts the shutdown thread ends the `join`: JPype goes on, and interrupts the hooks that are still running.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the other hooks finish, as Java joins its own hooks again after an interrupt.

Seen: the first hook is interrupted. 3 of 3 runs on master.

Control: without the interrupting hook the first hook finishes.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
