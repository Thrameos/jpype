"""A Java exception raised while shutdownJVM() runs arrives as RuntimeError.

Run: python repro.py        (JAVA_HOME set)
Exit code 1: reproduced, 0: not reproduced, 2: not shown.
"""
import collections
import ctypes
import os
import subprocess
import sys
import threading
import time


def child():
    import jpype
    jpype.startJVM()
    integer = jpype.JClass("java.lang.Integer")
    expected = jpype.JClass("java.lang.NumberFormatException")
    seen = collections.Counter()
    stop = False

    def worker():
        while not stop:
            try:
                integer.parseInt("x")
            except expected:
                seen["NumberFormatException"] += 1
            except jpype.JVMNotRunning:
                seen["JVMNotRunning"] += 1
                return
            except BaseException as e:
                seen["other " + type(e).__name__] += 1

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(4)]
    for t in threads:
        t.start()
    time.sleep(0.5)
    jpype.shutdownJVM()
    time.sleep(0.5)
    stop = True
    for t in threads:
        t.join(3)
    print("RESULT", seen["NumberFormatException"], seen["other RuntimeError"])
    for k, v in sorted(seen.items()):
        print("  ", k, v)


def main():
    import jpype
    print("JPype", jpype.__version__)
    hits = shown = 0
    for i in range(3):
        p = subprocess.run([sys.executable, os.path.abspath(__file__), "child"],
                           capture_output=True, text=True, timeout=60)
        print(p.stdout.rstrip())
        for line in p.stdout.splitlines():
            if line.startswith("RESULT "):
                _, normal, odd = line.split()
                shown += int(normal) > 0  # control: before shutdown it is the Java class
                hits += int(odd) > 0
    if not shown:
        print("NOT SHOWN: the control never raised NumberFormatException")
        return 2
    print("%s in %d of 3 runs" % ("REPRODUCED" if hits else "NOT REPRODUCED", hits))
    return 1 if hits else 0


if __name__ == "__main__":
    try:
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    except (AttributeError, OSError):
        pass
    if len(sys.argv) > 1:
        child()
    else:
        sys.exit(main())
