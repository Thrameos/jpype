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


def child(tmp, case, env=None, flags=(), timeout=60):
    """Run one case in its own process.  Returns (exit status, result dict)."""
    cmd = [sys.executable] + list(flags) + [os.path.abspath(__file__), "--child", tmp, case]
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
        return repr(f())
    except BaseException as ex:
        return "raised %s: %s" % (type(ex).__name__, str(ex)[:200])


found = []


def part(name, reproduced, control_ok=True):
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
    import jpype.types
    kwargs.setdefault("classpath", [tmp])
    jpype.startJVM(*args, **kwargs)
    return jpype


def run():
    if sys.argv[1:2] == ["--child"]:
        tmp, case = sys.argv[2], sys.argv[3]
        sys.modules["__main__"].__dict__["case_" + case](tmp)
        return
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        sys.modules["__main__"].main(tmp)
    # 1: a fault is there.  2: nothing shown because a control failed.  0: gone.
    sys.exit(1 if any(found) else 2 if None in found else 0)


def case_lib(tmp):
    import ctypes
    ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    import jpype
    path = os.path.join(tmp, "libjvm.so")
    with open(path, "wb") as f:
        f.write(bytes(5000))
    result(lib=attempt(lambda: jpype.startJVM(path)))


def case_c(tmp):
    jpype = start(tmp)
    import _jpype
    java = jpype.java
    result(report=str(java.lang.String("abc").substring.matchReport(1)),
           derived=str(java.util.Collections.unmodifiableList.matchReport(java.util.ArrayList())))
    n = jpype.JObject(None, java.util.ArrayList)
    result(null_object=attempt(lambda: n.iterator()), null_int=attempt(lambda: n.size()))
    result(anonymous=str(jpype.JClass("Target").make().getClass().__class__.__name__),
           wrapper=type(jpype.JClass("Target").make()).__name__)
    s = java.lang.String("a")
    result(cancast=attempt(lambda: (java.lang.Object._canConvertToJava(s), java.lang.Object._canCast(s))))

    class B:
        def __bool__(self):
            raise KeyError("b")
    result(stack=attempt(lambda: _jpype.enableStacktraces(B())))


def main(tmp):
    _, out = child(tmp, "c")
    _, lib = child(tmp, "lib")
    part("(a) matchReport of a bound method", "IMPLICIT" not in out.get("report", "") and
         "EXACT" not in out.get("report", ""))
    part("(a) separator and UNKNOWN", "(intint)" in out.get("report", "") or "UNKNOWN" in out.get("derived", ""))
    part("(b) reason of the loader lost", "Errno 0" in lib.get("lib", ""))
    part("(c) two error types", "ValueError" in out.get("null_object", ""),
         "NullPointerException" in out.get("null_int", ""))
    part("(d) null$Anonymous", "null$" in out.get("wrapper", ""))
    part("(e) _canCast", out.get("cancast") == "('derived', False)")
    part("(f) SystemError", "SystemError" in out.get("stack", ""))


if __name__ == "__main__":
    run()
