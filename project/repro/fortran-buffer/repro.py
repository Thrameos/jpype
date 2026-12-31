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


# PyBUF_F_CONTIGUOUS asks for a Fortran ordered buffer (includes PyBUF_STRIDES)
F_CONTIGUOUS = 0x0040 | 0x0010 | 0x0008
RECORDS_RO = 0x0018 | 0x0004


def ask(obj, flags):
    # PyObject_GetBuffer by way of ctypes, for every Python version
    import ctypes

    class Py_buffer(ctypes.Structure):
        _fields_ = [("buf", ctypes.c_void_p), ("obj", ctypes.c_void_p),
                    ("len", ctypes.c_ssize_t), ("itemsize", ctypes.c_ssize_t),
                    ("readonly", ctypes.c_int), ("ndim", ctypes.c_int),
                    ("format", ctypes.c_char_p),
                    ("shape", ctypes.POINTER(ctypes.c_ssize_t)),
                    ("strides", ctypes.POINTER(ctypes.c_ssize_t)),
                    ("suboffsets", ctypes.c_void_p),
                    ("internal", ctypes.c_void_p)]
    view = Py_buffer()
    get = ctypes.pythonapi.PyObject_GetBuffer
    get.argtypes = [ctypes.py_object, ctypes.POINTER(Py_buffer), ctypes.c_int]
    try:
        get(obj, ctypes.byref(view), flags)
    except Exception as e:
        return {"granted": False, "error": "%s: %s" % (type(e).__name__, e)}
    out = {"granted": True, "shape": view.shape[:view.ndim], "strides": view.strides[:view.ndim]}
    ctypes.pythonapi.PyBuffer_Release(ctypes.byref(view))
    return out


def case_go(tmp, which):
    if which == "numpy":
        import numpy
        obj = numpy.arange(6, dtype=numpy.int32).reshape(2, 3)
    else:
        import jpype
        jpype.startJVM()
        obj = jpype.JArray(jpype.JInt, 2)([[0, 1, 2], [3, 4, 5]])
    out = ask(obj, F_CONTIGUOUS | 0x0004)
    out["plain_strides"] = ask(obj, RECORDS_RO)["strides"]
    if sys.version_info >= (3, 12):
        try:
            m = obj.__buffer__(F_CONTIGUOUS | 0x0004)
            out["by___buffer__"] = "granted, strides %s, f_contiguous %s" % (m.strides, m.f_contiguous)
        except Exception as e:
            out["by___buffer__"] = "%s: %s" % (type(e).__name__, e)
    result(**out)


def main(tmp):
    _, control = child(tmp, "go", "numpy")
    rc, out = child(tmp, "go", "java")
    part("a Fortran order request on int[2][3] is answered with C order strides",
         bool(out.get("granted")) and out.get("strides") == [12, 4],
         control.get("granted") is False)


if __name__ == "__main__":
    run()
