import gc
import glob
import json
import os
import subprocess
import sys
import tempfile
import time
import types
import weakref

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


def start(tmp):
    import ctypes
    if sys.platform == "linux":
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    import jpype
    import jpype.types
    jpype.startJVM(classpath=[tmp])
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


def number():
    class A:
        def __float__(self):
            return 7.0
    return A


def index():
    class A:
        def __index__(self):
            return 7

        def __int__(self):
            return 7
    return A


def case_classes(tmp):
    jpype = start(tmp)
    Math = jpype.JClass("java.lang.Math")

    def choose(cls):
        return type(Math.abs(cls())).__name__

    # control: the same two calls while the first class is still alive
    first = number()
    choose(first)
    control = choose(index())
    del first
    seen = {}
    for _ in range(5000):
        first = number()
        address = id(first)
        choose(first)
        del first
        gc.collect()
        second = index()
        if id(second) == address:
            name = choose(second)
            seen[name] = seen.get(name, 0) + 1
            if sum(seen.values()) == 50:
                break
        del second
    result(control=control, reused=seen)


ONE = compile("def g(x): pass", "one", "exec").co_consts[0]
ANY = compile("def g(*a): pass", "any", "exec").co_consts[0]


def case_code(tmp, kind):
    """A function or a bound method of compiled code.  Its key is the address of the
    code object, or of the function behind the method."""
    jpype = start(tmp)
    T = jpype.JClass("Target")
    System = jpype.JClass("java.lang.System")

    class Holder:
        pass
    holder = Holder()

    if kind == "function":
        def make(code):
            part = code.replace()
            return part, lambda: types.FunctionType(part, {})
    else:
        def make(code):
            part = types.FunctionType(code, {})
            return part, lambda: types.MethodType(part, holder)

    part, wrap = make(ANY)
    control = attempt(lambda: str(T.f(wrap())))
    del part, wrap
    seen = {}
    for _ in range(100):
        part, wrap = make(ONE)
        address = id(part)
        T.f(wrap())
        ref = weakref.ref(part)
        del part, wrap
        # Java holds the proxy of the callable until its own collection
        for _ in range(100):
            System.gc()
            gc.collect()
            if ref() is None:
                break
            time.sleep(0.01)
        hold = []
        for _ in range(100):
            part, wrap = make(ANY)
            if id(part) == address:
                name = attempt(lambda: str(T.f(wrap())))[:30]
                seen[name] = seen.get(name, 0) + 1
                break
            hold.append((part, wrap))
        part = wrap = hold = None
        if sum(seen.values()) == 10:
            break
    result(control=control, reused=seen)


def main(tmp):
    _, out = child(tmp, "classes", timeout=120)
    seen = out.get("reused", {})
    part("a class at the address of a deleted one gets its overload",
         any(k != "JInt" for k in seen), out.get("control") == "JInt" and bool(seen))
    for kind, name in (("function", "a function"), ("method", "a bound method")):
        _, out = child(tmp, "code", kind, timeout=120)
        seen = out.get("reused", {})
        part("%s at a reused address gets the overload of the deleted one" % name,
             any(not k.startswith("raised") for k in seen),
             out.get("control", "").startswith("raised TypeError") and bool(seen))


if __name__ == "__main__":
    run()
