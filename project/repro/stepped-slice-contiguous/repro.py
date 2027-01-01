import ctypes
import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = {}
PARTS = []


def case(fn):
    CASES[fn.__name__] = fn
    return fn


def javac(out):
    tool = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
    files = glob.glob(os.path.join(HERE, "**", "*.java"), recursive=True)
    if files:
        subprocess.run([tool, "-d", out] + files, check=True)


def command(tmp, name, *args):
    return [sys.executable, os.path.abspath(__file__), "--child", tmp, name] + list(args)


def parse(returncode, out, err):
    for line in out.splitlines():
        if line.startswith("RESULT "):
            return json.loads(line[7:])
    return {"died": "exit %s %s" % (returncode, err.strip()[-300:])}


def child(tmp, name, *args, timeout=60):
    """Run one case in its own process and return what it printed as JSON."""
    try:
        p = subprocess.run(command(tmp, name, *args), cwd=tmp, timeout=timeout,
                           text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        return {"died": "HANG"}
    return parse(p.returncode, p.stdout, p.stderr)


def attempt(fn):
    """'ok <value>' or 'error <type>: <first line of the message>'."""
    try:
        value = fn()
    except BaseException as ex:
        text = str(ex).strip().split("\n")[0]
        return "error %s: %s" % (type(ex).__name__, text[:120])
    return "ok %s" % (str(value)[:200],)


def part(name, reproduced, control_ok, seen):
    if not control_ok:
        word = "NOT SHOWN (the control failed)"
    else:
        word = "REPRODUCED" if reproduced else "NOT REPRODUCED"
    PARTS.append(control_ok and reproduced)
    print("%-30s %s | %s" % (name, word, seen))


def run(main):
    if sys.argv[1:2] == ["--child"]:
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
        result = CASES[sys.argv[3]](sys.argv[2], *sys.argv[4:])
        print("\nRESULT " + json.dumps(result), flush=True)
        return
    with tempfile.TemporaryDirectory() as tmp:
        javac(tmp)
        main(tmp)
    sys.exit(1 if any(PARTS) else 0)


class Buffer(ctypes.Structure):
    _fields_ = [("buf", ctypes.c_void_p), ("obj", ctypes.c_void_p),
                ("len", ctypes.c_ssize_t), ("itemsize", ctypes.c_ssize_t),
                ("readonly", ctypes.c_int), ("ndim", ctypes.c_int),
                ("format", ctypes.c_char_p), ("shape", ctypes.c_void_p),
                ("strides", ctypes.c_void_p), ("suboffsets", ctypes.c_void_p),
                ("internal", ctypes.c_void_p)]


def linear(obj, flags):
    """Read a buffer as a consumer that asked for contiguous memory may: len bytes from buf."""
    get = ctypes.pythonapi.PyObject_GetBuffer
    get.argtypes = [ctypes.py_object, ctypes.POINTER(Buffer), ctypes.c_int]
    release = ctypes.pythonapi.PyBuffer_Release
    release.argtypes = [ctypes.POINTER(Buffer)]
    view = Buffer()
    get(obj, ctypes.byref(view), flags)
    try:
        data = ctypes.string_at(view.buf, view.len)
        return list(memoryview(data).cast("i"))
    finally:
        release(ctypes.byref(view))


@case
def views(tmp):
    import numpy as np
    import jpype
    jpype.startJVM()
    flags = {"C": 0x38, "F": 0x58, "ANY": 0x98}
    array = jpype.JArray(jpype.JInt)(list(range(8)))
    got = {name: attempt(lambda: linear(array[::2], value)) for name, value in flags.items()}
    got["control"] = attempt(lambda: linear(array[1:5], flags["C"]))
    got["numpy"] = attempt(lambda: linear(np.arange(8, dtype=np.int32)[::2], flags["C"]))
    got["ordinary"] = [np.ascontiguousarray(array[::2]).tolist(),
                       list(memoryview(bytes(array[::2])).cast("i"))]
    return got


def main(tmp):
    got = child(tmp, "views")
    ok = got.get("control") == "ok [1, 2, 3, 4]" and got.get("numpy", "").startswith("error")
    for name in ("C", "F", "ANY"):
        part("%s_CONTIGUOUS on a[::2]" % name, got.get(name, "").startswith("ok"), ok, got.get(name))
    print("  numpy.ascontiguousarray and bytes give", got.get("ordinary"))


if __name__ == "__main__":
    run(main)
