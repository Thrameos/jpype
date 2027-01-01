# A `KeyboardInterrupt` while JPype imports NumPy at start is lost

Wrong: `startJVM()` imports NumPy and clears any error of that import, `KeyboardInterrupt` included.
Run: `python repro.py` with `JAVA_HOME` set.  The script raises the interrupt from an import hook.
Expected: the interrupt.
Seen: 3 of 3 runs.  The window in a real program is short.
Control: the same hook makes `import numpy` raise.
Versions: JPype master (cbcc5e94) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
