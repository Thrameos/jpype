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


def start(tmp):
    import ctypes
    if sys.platform == "linux":
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    import jpype
    import jpype.types
    jpype.startJVM(classpath=[tmp])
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


def case_static(tmp):
    jpype = start(tmp)
    T = jpype.JClass("Target")
    result(java=str(T.javaCalls()),
           x=attempt(lambda: str(T.X.s(T.X()))),
           y=attempt(lambda: str(T.Y.s(T.Y()))))


def case_exact(tmp):
    jpype = start(tmp)
    T = jpype.JClass("Target")
    result(same_class=attempt(lambda: str(T.One().self())))


def case_sub(tmp):
    jpype = start(tmp)
    T = jpype.JClass("Target")
    result(subclass=attempt(lambda: str(T.Sub().self())))


def main(tmp):
    _, out = child(tmp, "static")
    ok = out.get("java") == "static s(X) static s(Y) self() self()"
    part("X.s(x) depends on the order of the declarations",
         (out.get("x"), out.get("y")) != ("'static s(X)'", "'static s(Y)'"), ok)
    _, control = child(tmp, "exact")
    status, sub = child(tmp, "sub")
    # 1.7.1 takes the static method here too, and then crashes
    part("sub.self() runs static self(Object...) and not the inherited self()",
         status != 0 or sub.get("subclass") != "'self()'",
         ok and control.get("same_class") == "'self()'")


if __name__ == "__main__":
    run()
