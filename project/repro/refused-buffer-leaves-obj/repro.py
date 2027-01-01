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


SENTINEL = 0x5a
PyBUF_SIMPLE, PyBUF_WRITABLE, PyBUF_ND, PyBUF_FULL_RO = 0, 1, 0x8, 0x11c


def refused(obj, flags):
    """Ask for a buffer with a struct that holds junk, as an unset one does.

    Returns what is left in view->obj after a refusal.
    """
    import ctypes

    class Py_buffer(ctypes.Structure):
        _fields_ = [("buf", ctypes.c_void_p), ("obj", ctypes.c_void_p),
                    ("rest", ctypes.c_char * 200)]
    get = ctypes.pythonapi.PyObject_GetBuffer
    get.argtypes = [ctypes.py_object, ctypes.c_void_p, ctypes.c_int]
    view = Py_buffer()
    ctypes.memset(ctypes.byref(view), SENTINEL, ctypes.sizeof(view))
    try:
        get(obj, ctypes.byref(view), flags)
        return "given"
    except BaseException as ex:
        left = "NULL" if not view.obj else hex(view.obj)
        return "NULL" if not view.obj else hex(view.obj)


def case_refused(tmp, which):
    jpype = start(tmp, "-XX:-CreateCoredumpOnCrash")
    objects = {
        "memoryview": (lambda: memoryview(b"abc"), PyBUF_WRITABLE),
        "primitive": (lambda: jpype.JArray(jpype.JInt)(4), PyBUF_WRITABLE),
        "primitive-strides": (lambda: jpype.JArray(jpype.JInt)(4)[::2], PyBUF_SIMPLE),
        "object-array": (lambda: jpype.JClass("java.lang.Object")[2], PyBUF_FULL_RO),
        "nested": (lambda: jpype.JArray(jpype.JInt, 2)([[1], [2, 3]]), PyBUF_FULL_RO),
        "bytebuffer": (lambda: jpype.JClass("java.nio.ByteBuffer").allocate(4), PyBUF_FULL_RO),
    }
    make, flags = objects[which]
    result(left=refused(make(), flags))


def main(tmp):
    status, out = child(tmp, "refused", "memoryview")
    control = status == 0 and out.get("left") == "NULL"
    bad = []
    for which in ("primitive", "primitive-strides", "object-array", "nested", "bytebuffer"):
        print("  " + which)
        _, out = child(tmp, "refused", which)
        if out.get("left") not in (None, "NULL"):
            bad.append(which)
    part("view->obj left unset after a refused request: %s" % ", ".join(bad),
         bool(bad), control)


if __name__ == "__main__":
    run()
