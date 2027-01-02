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


depth = 0


def down():
    """ Count one level, and report it while the process still lives. """
    global depth
    depth += 1
    if depth % 50 == 0:
        os.write(1, ("RESULT " + json.dumps({"depth reached": depth}) + "\n").encode())


def case_python(tmp):
    """ The control: the same through a function of Python written in C. """
    start(tmp)
    import operator

    class X:
        def __index__(self):
            down()
            return operator.index(self)
    result(end=attempt(lambda: operator.index(X())))


def case_proxy(tmp):
    """ Python, Java and Python again. """
    jpype = start(tmp)
    Function = jpype.JClass("java.util.function.Function")

    def again(v):
        down()
        return f.apply(v)
    f = jpype.JObject(jpype.JProxy(Function, dict={"apply": again}), Function)
    result(end=attempt(lambda: f.apply("x")))


def main(tmp):
    print("plain Python:")
    r, c = child(tmp, "python")
    ok = r == 0 and "RecursionError" in c.get("end", "")
    for case in ("proxy",):
        print(case + ":")
        r, o = child(tmp, case)
        part(case, r != 0, ok)


run()
