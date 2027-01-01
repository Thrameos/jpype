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


NAMES = ["java.lang.String", "java.lang.Object", "java.lang.Integer", "java.lang.Long",
         "java.util.List", "java.util.Map", "java.lang.Number", "java.lang.Runnable",
         "java.lang.Thread", "java.lang.Math", "java.util.Set", "java.lang.Double"]


def case_python(tmp):
    import threading
    jpype = start(tmp, "-Xmx512m")
    H = jpype.JClass("Race")
    Arr = jpype.JClass("java.lang.reflect.Array")
    H.f(lambda: 1)
    errors, stop = [], []

    def read():
        while not stop:
            try:
                H.f(lambda: 1)
            except Exception as ex:
                errors.append(type(ex).__name__)

    readers = [threading.Thread(target=read) for _ in range(3)]
    for t in readers:
        t.start()
    for name in NAMES:
        c = jpype.JClass(name).class_
        for _ in range(250):
            c = Arr.newInstance(c, 0).getClass()
    stop.append(1)
    for t in readers:
        t.join()
    result(errors=len(errors), first=str(errors[:1]))


def case_java(tmp):
    jpype = start(tmp, "-Xmx512m")
    tm = jpype.JClass("org.jpype.JPypeContext").getInstance().getTypeManager()
    result(errors=int(jpype.JClass("Race").run(tm)))


def main(tmp):
    status, out = child(tmp, "python", timeout=300)
    part("a Python call raises while classes are wrapped", status != 0 or out.get("errors", 0) > 0)
    status, out = child(tmp, "java", timeout=300)
    part("interfaceParameterCount raises for a Java reader", status != 0 or out.get("errors", 0) > 0)

if __name__ == "__main__":
    run()
