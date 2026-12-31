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


import traceback
import operator


class Bad:
    def __index__(self):
        raise ValueError("boom inside the callback")


class Src:
    pass


def describe(f):
    try:
        f()
    except BaseException as e:
        text = "".join(traceback.format_exception(type(e), e, e.__traceback__))
        return {"error": "%s: %s" % (type(e).__name__, e),
                "frame_shown": "in __index__" in text or "in convert" in text}
    return {"error": None, "frame_shown": False}


def case_go(tmp, which):
    import jpype
    jpype.startJVM(classpath=[tmp])
    T = jpype.JClass("Target")
    if which == "python":
        def f():
            operator.index(Bad())
    elif which == "argument":
        def f():
            T.takeInt(Bad())
    elif which == "element":
        def f():
            jpype.JArray(jpype.JInt)(1)[0] = Bad()
    else:
        @jpype.JConversion(jpype.JClass("Target$Box"), exact=Src)
        def convert(jcls, obj):
            raise ValueError("boom inside the callback")

        def f():
            T.takeBox(Src())
    result(**describe(f))


def main(tmp):
    print("python %d.%d" % sys.version_info[:2])
    _, control = child(tmp, "go", "python")
    ok = control.get("frame_shown") is True
    for which, label in [("argument", "__index__ on a method argument"),
                         ("element", "__index__ on an array element"),
                         ("conversion", "JConversion function that raises")]:
        _, out = child(tmp, "go", which)
        part(label, out.get("frame_shown") is False, ok and bool(out.get("error")))


if __name__ == "__main__":
    run()
