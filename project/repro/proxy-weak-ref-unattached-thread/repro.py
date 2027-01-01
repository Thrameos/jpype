import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def jdk(tool):
    return os.path.join(os.environ["JAVA_HOME"], "bin", tool)


def javac(out, files):
    subprocess.run([jdk("javac"), "-d", out] + files, check=True)


def build(tmp):
    src = glob.glob(os.path.join(HERE, "*.java"))
    if src:
        javac(tmp, src)


def child(tmp, case, *args, env=None, timeout=60):
    """Run one case in its own process.  Returns (exit status, result dict)."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp, case] + list(args)
    try:
        p = subprocess.run(cmd, cwd=tmp, timeout=timeout, text=True,
                           errors="backslashreplace", env=dict(os.environ, **(env or {})),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        print("    %s: no end after %d s" % (case, timeout))
        return "HANG", {}
    out = {}
    for line in p.stdout.splitlines():
        if line.startswith("RESULT "):
            out.update(json.loads(line[7:]))
    for key, value in out.items():
        print("    %s: %s" % (key, value))
    if p.returncode != 0:
        print("    exit status %s: %s" % (p.returncode, p.stderr.strip().splitlines()[-3:]))
    return p.returncode, out


def result(**kw):
    print("RESULT " + json.dumps(kw))
    sys.stdout.flush()


def attempt(f):
    """The value of f() as text, or the exception it raised."""
    try:
        return "%s" % (repr(f()),)
    except BaseException as ex:
        return "raised %s: %s" % (type(ex).__name__, str(ex).split("\n")[0][:200])


found = []


def part(name, reproduced, control_ok):
    if not control_ok:
        print("%s: NOT SHOWN (the control failed)" % name)
        found.append(None)
        return
    found.append(reproduced)
    print("%s: %s" % (name, "REPRODUCED" if reproduced else "NOT REPRODUCED"))


def start(tmp, *args, **kwargs):
    import ctypes
    if sys.platform == "linux":
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    import jpype
    import jpype.imports
    import jpype.types
    kwargs.setdefault("classpath", [tmp])
    jpype.startJVM(*args, **kwargs)
    return jpype


def run():
    if sys.argv[1:2] == ["--child"]:
        tmp, case = sys.argv[2], sys.argv[3]
        sys.modules["__main__"].__dict__["case_" + case](tmp, *sys.argv[4:])
        return
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        sys.modules["__main__"].main(tmp)
    # 1: the fault is there.  2: nothing shown because a control failed.  0: gone.
    sys.exit(1 if any(found) else 2 if None in found else 0)


def case_drop(tmp, where):
    import gc
    import re
    import threading
    import time
    jpype = start(tmp)
    from java.lang import Runnable, System
    from java.util import ArrayList

    @jpype.JImplements(Runnable)
    class R:
        @jpype.JOverride
        def run(self):
            pass

    def weak():
        out = subprocess.check_output([jdk("jcmd"), str(os.getpid()), "Thread.print"], text=True)
        return int(re.search(r"JNI global refs: \d+, weak refs: (\d+)", out).group(1))

    counts = [weak()]
    for _ in range(3):
        proxies = [R() for _ in range(2000)]
        keep = ArrayList()
        for p in proxies:
            keep.add(p)
        keep = None
        # Let Java drop its proxies, so that the last reference is Python's
        for _ in range(20):
            System.gc()
            time.sleep(0.05)
        p = None

        def drop():
            proxies.clear()
            gc.collect()

        if where == "thread":
            t = threading.Thread(target=drop)
            t.start()
            t.join()
        else:
            drop()
        counts.append(weak())
    result(weak_refs=counts)


def main(tmp):
    _, control = child(tmp, "drop", "main", timeout=120)
    rc, out = child(tmp, "drop", "thread", timeout=120)
    c = control.get("weak_refs", [0, 9999])
    o = out.get("weak_refs", [0, 0])
    part("weak handles of proxies dropped on a thread without Java are kept",
         o[-1] - o[0] > 3000, c[-1] - c[0] < 100)


if __name__ == "__main__":
    run()
