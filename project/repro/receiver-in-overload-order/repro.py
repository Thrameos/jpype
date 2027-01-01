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


def case_go(tmp):
    jpype = start(tmp)
    T = jpype.JClass("Target")
    one = jpype.JObject(1, jpype.JClass("java.lang.Integer"))
    s = jpype.JString("a")
    nothing = jpype.JObject[:] @ None
    result(java=str(T.fromJava()),
           inherited=attempt(lambda: str(T.B().k(one))),
           one_class=attempt(lambda: str(T.OneClass().k(one))),
           interface=attempt(lambda: str(T.C().q(s))),
           python_str=attempt(lambda: str(T.C().q("a"))),
           none=attempt(lambda: str(T.D().equals(None))),
           cast_none=attempt(lambda: str(T.D().equals(nothing))))


def main(tmp):
    _, out = child(tmp, "go")
    ok = (out.get("one_class") == "'k(Number)'" and out.get("python_str") == "'q(String)'"
          and out.get("java") == "k(Number) q(String) varargs")
    part("the more general method of the subclass runs silently", out.get("inherited") != "'k(Number)'", ok)
    part("a Java string is ambiguous between class and interface", out.get("interface") != "'q(String)'", ok)
    part("equals(None) on a varargs interface is ambiguous", out.get("none", "").startswith("raised"), ok)
    part("a null cast to Object[] does not run the varargs method", out.get("cast_none") != "'varargs'", ok)


if __name__ == "__main__":
    run()
