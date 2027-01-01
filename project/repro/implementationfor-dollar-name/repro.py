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

def case_go(tmp, sep):
    import jpype
    name = "rp.Outer%sInner" % sep

    @jpype.JImplementationFor(name)
    class C:
        def hi(self):
            return "hi"

    jpype.startJVM(classpath=[tmp])

    inner = jpype.JClass("rp.Outer$Inner")

    @jpype.JConversion(name, exact=int)
    def conv(jcls, obj):
        return inner()

    result(customizer=attempt(lambda: inner().hi()),
           conversion=attempt(lambda: type(jpype.JObject(3, inner)).__name__))


def main(tmp):
    javac(tmp)
    dot = child(tmp, "go", ".")
    dollar = child(tmp, "go", "$")
    part("the customizer is not applied", "AttributeError" in dollar.get("customizer", ""),
         dot.get("customizer") == "'hi'")
    part("the conversion is not applied", "TypeError" in dollar.get("conversion", ""),
         dot.get("conversion") == "'rp.Outer.Inner'")


def run():
    if sys.argv[1:2] == ["--child"]:
        globals()["case_" + sys.argv[3]](sys.argv[2], *sys.argv[4:])
        return
    with tempfile.TemporaryDirectory() as tmp:
        main(tmp)
    sys.exit(1 if any(found) else 0)


if __name__ == "__main__":
    run()
