"""shutdownJVM() while other threads look up classes: the process crashes or hangs.

Each child runs four daemon threads calling JClass on JDK names, then calls
shutdownJVM() from the main thread.  Children are made non-dumpable on Linux.

Run: python repro.py [runs]        (JAVA_HOME set, default 30)
Exit code 1: reproduced, 0: not reproduced, 2: not shown.
"""
import ctypes
import faulthandler
import os
import random
import subprocess
import sys
import tempfile
import threading
import time


def child(mode, seed, names_file):
    import jpype
    jpype.startJVM("-XX:ErrorFile=" + os.path.join(os.path.dirname(names_file), "hs_err.log"))
    with open(names_file) as f:
        names = f.read().split()
    random.Random(seed).shuffle(names)

    def worker(i):
        for name in names[i::4]:
            try:
                jpype.JClass(name)
            except jpype.JVMNotRunning:
                return
            except Exception:
                pass

    if mode == "busy":
        for i in range(4):
            threading.Thread(target=worker, args=(i,), daemon=True).start()
        time.sleep(0.05 + 0.4 * random.Random(seed).random())
    else:
        for name in names[:200]:
            jpype.JClass(name)
    faulthandler.dump_traceback_later(15)
    print("SHUT", flush=True)
    jpype.shutdownJVM()
    faulthandler.cancel_dump_traceback_later()
    print("RESULT ok", flush=True)


def run(mode, seed, names_file):
    try:
        p = subprocess.run([sys.executable, os.path.abspath(__file__), mode, str(seed),
                            names_file], capture_output=True, text=True, timeout=25,
                           cwd=os.path.dirname(names_file))
    except subprocess.TimeoutExpired:
        return "hang"
    if "RESULT ok" in p.stdout and p.returncode == 0:
        return "ok"
    if "SHUT" in p.stdout:
        return "crash"
    return "failed"


def names():
    jimage = os.path.join(os.environ["JAVA_HOME"], "bin", "jimage")
    listing = subprocess.check_output(
        [jimage, "list", os.path.join(os.environ["JAVA_HOME"], "lib", "modules")], text=True)
    out = []
    for line in listing.splitlines():
        line = line.strip()
        if line.startswith(("java/", "javax/")) and line.endswith(".class") and "-" not in line:
            out.append(line[:-6].replace("/", "."))
    nested = {n.split("$")[0] for n in out if "$" in n}
    return [n for n in out if "$" not in n and n not in nested]


def main():
    import jpype
    print("JPype", jpype.__version__)
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    with tempfile.TemporaryDirectory() as tmp:
        names_file = os.path.join(tmp, "names.txt")
        with open(names_file, "w") as f:
            f.write("\n".join(names()))
        control = run("idle", 0, names_file)
        print("control, no other threads:", control)
        if control != "ok":
            print("NOT SHOWN: control failed")
            return 2
        got = [run("busy", i, names_file) for i in range(runs)]
    crash, hang = got.count("crash"), got.count("hang")
    print("%d runs: %d ok, %d crash, %d hang" % (runs, got.count("ok"), crash, hang))
    print("A crash:", "REPRODUCED" if crash else "NOT REPRODUCED")
    print("B hang (25 s):", "REPRODUCED" if hang else "NOT REPRODUCED")
    return 1 if crash or hang else 0


if __name__ == "__main__":
    try:
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    except (AttributeError, OSError):
        pass
    if len(sys.argv) > 2:
        child(sys.argv[1], int(sys.argv[2]), sys.argv[3])
    else:
        sys.exit(main())
