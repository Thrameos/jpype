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


def case_go(tmp, which):
    import jpype
    import numpy
    jpype.startJVM()
    void = jpype.JClass("java.lang.Void").TYPE
    data = numpy.array([1, 2, 3], dtype=numpy.int32)

    def f():
        if which == "int":
            return list(jpype.JArray.of(data, dtype=jpype.JInt))
        if which == "void":
            return jpype.JArray.of(data, dtype=void)
        if which == "JArray":
            return jpype.JArray(void)(3)
        return jpype.JClass("java.lang.reflect.Array").newInstance(void, 3)
    try:
        v = f()
        result(raised=False, value=str(v)[:100])
    except BaseException as e:
        result(raised=True, type=type(e).__name__, message=str(e)[:200],
               cause=repr(e.__cause__ or e.__context__)[:200])


def main(tmp):
    _, control = child(tmp, "go", "int")
    child(tmp, "go", "reflect")
    child(tmp, "go", "JArray")
    rc, out = child(tmp, "go", "void")
    part("JArray.of(a, dtype=void) gives no TypeError or ValueError",
         rc != 0 or out.get("type") not in ("TypeError", "ValueError"),
         control.get("raised") is False)


if __name__ == "__main__":
    run()
