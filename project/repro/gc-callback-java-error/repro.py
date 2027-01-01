import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def build(tmp):
    src = glob.glob(os.path.join(HERE, "*.java"))
    if src:
        javac = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
        subprocess.run([javac, "-d", tmp] + src, check=True)


def child(tmp, case, *args, timeout=45):
    """Run one case in its own process.  Returns (exit status, result dict)."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp, case] + list(args)
    try:
        p = subprocess.run(cmd, cwd=tmp, timeout=timeout, text=True,
                           errors="backslashreplace",
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        return "HANG", {}
    out = {}
    for line in p.stdout.splitlines():
        if line.startswith("RESULT "):
            out = json.loads(line[7:])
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
        return repr(f())
    except BaseException as ex:
        return "raised %s: %s" % (type(ex).__name__, str(ex)[:200])


found = []


def part(name, reproduced, control_ok=True):
    if not control_ok:
        print("%s: NOT SHOWN (the control failed)" % name)
        return
    found.append(reproduced)
    print("%s: %s" % (name, "REPRODUCED" if reproduced else "NOT REPRODUCED"))


def start(tmp, *jvmargs, **kw):
    import ctypes
    if sys.platform == "linux":
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    import jpype
    import jpype.types
    jpype.startJVM(*jvmargs, classpath=[tmp], **kw)
    return jpype


def run():
    if sys.argv[1:2] == ["--child"]:
        tmp, case = sys.argv[2], sys.argv[3]
        globals_ = sys.modules["__main__"].__dict__
        globals_["case_" + case](tmp, *sys.argv[4:])
        return
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        sys.modules["__main__"].main(tmp)
    sys.exit(1 if any(found) else 0)


def case_deep(tmp, keep):
    import gc
    import weakref
    jpype = start(tmp, "-Xmx64m")
    if keep != "1":
        gc.callbacks.remove(jpype._jpype._collect)

    def eat(n):
        if n:
            max([0], key=lambda x: eat(n - 1))
        else:
            gc.collect()

    @jpype.JImplements("java.lang.Runnable")
    class P:
        @jpype.JOverride
        def run(self):
            try:
                eat(100)
            except RecursionError:
                pass

    # memory that grew since the start makes JPype ask Java to collect
    grown = [bytes(100000) for _ in range(1500)]
    jpype.JClass("Dive").go(P(), 512 * 1024)

    class X:
        pass
    x = X()
    x.me = x
    w = weakref.ref(x)
    del x
    gc.collect()
    result(cycle_freed=w() is not None and "no" or "yes")


def main(tmp):
    _, control = child(tmp, "deep", "0")
    status, out = child(tmp, "deep", "1")
    part("the cyclic collector stops for good", status != 0 or out.get("cycle_freed") != "yes",
         control.get("cycle_freed") == "yes")

if __name__ == "__main__":
    run()
