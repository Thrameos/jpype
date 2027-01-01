import ctypes
import glob
import json
import os
import subprocess
import sys
import tempfile

try:
    ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)  # no core dump from a crashing child
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))


def javac(out, files=None, tool="javac", extra=()):
    files = files or glob.glob(os.path.join(HERE, "**", "*.java"), recursive=True)
    exe = os.path.join(os.environ["JAVA_HOME"], "bin", tool)
    subprocess.run([exe, "-d", out] + list(extra) + files, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def child(tmp, case, *args, timeout=60):
    """Run one case in its own process.  Returns the result dict."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp, case] + list(args)
    try:
        p = subprocess.run(cmd, cwd=tmp, timeout=timeout, text=True,
                           errors="backslashreplace",
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        print("    HANG")
        return {}
    out = {}
    for line in p.stdout.splitlines():
        if line.startswith("RESULT "):
            out = json.loads(line[7:])
    for key, value in out.items():
        print("    %s: %s" % (key, value))
    if p.returncode != 0:
        print("    exit status %s: %s" % (p.returncode, p.stderr.strip().splitlines()[-3:]))
    return out


def result(**kw):
    print("RESULT " + json.dumps(kw))
    sys.stdout.flush()


def attempt(f):
    """The value of f() as text, or the exception it raised."""
    try:
        return repr(f())
    except BaseException as ex:
        lines = str(ex).strip().splitlines() or [""]
        return "raised %s: %s" % (type(ex).__name__, lines[0][:160])


found = []


def part(name, reproduced, control_ok=True):
    if not control_ok:
        print("%s: NOT SHOWN (the control failed)" % name)
        found.append(True)
        return
    found.append(reproduced)
    print("%s: %s" % (name, "REPRODUCED" if reproduced else "NOT REPRODUCED"))

def case_go(tmp):
    import jpype
    jpype.startJVM(classpath=[tmp])
    boom = jpype.JClass("rp.Boom")
    out = {}
    for label, name, fail in [("with cause", "rp.A", boom.cause),
                              ("own exception", "rp.B", boom.own)]:
        @jpype.JImplementationFor(name)
        class C:
            def __jclass_init__(self, fail=fail):
                fail()

        for i in (1, 2):
            try:
                jpype.JClass(name)
                out["%s %d" % (label, i)] = ["no error"]
            except BaseException as ex:
                java = isinstance(ex, jpype.JException)
                out["%s %d" % (label, i)] = [
                    type(ex).__name__,
                    str(ex.getCause()) if java else "-",
                    java and "rp.Boom." in str(ex.stacktrace())]
    result(**out)


def main(tmp):
    javac(tmp)
    out = child(tmp, "go")
    a1, a2 = out.get("with cause 1", [None] * 3), out.get("with cause 2", [None] * 3)
    b1, b2 = out.get("own exception 1", [None] * 3), out.get("own exception 2", [None] * 3)
    ok = "IOException" in str(a1[1:2]) and a1[2] is True and b1[0] == "rp.Boom.Own"
    part("the cause and the Java stack are lost", a2 != ["no error"] and a2[1:] != a1[1:], ok)
    part("another exception type is raised", b2[0] == "RuntimeError", ok)


def run():
    if sys.argv[1:2] == ["--child"]:
        globals()["case_" + sys.argv[3]](sys.argv[2], *sys.argv[4:])
        return
    with tempfile.TemporaryDirectory() as tmp:
        main(tmp)
    sys.exit(1 if any(found) else 0)


if __name__ == "__main__":
    run()
