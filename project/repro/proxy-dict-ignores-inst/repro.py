import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def jdk(tool):
    return os.path.join(os.environ["JAVA_HOME"], "bin", tool)


def javac(out, files):
    subprocess.run([jdk("javac"), "-d", out] + files, check=True)


def build(tmp):
    src = glob.glob(os.path.join(HERE, "*.java"))
    if src:
        javac(tmp, src)


def child(tmp, case, *args, env=None, timeout=60):
    """Run one case in its own process.  Returns (exit status, result dict)."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp, case] + list(args)
    try:
        p = subprocess.run(cmd, cwd=tmp, timeout=timeout, text=True,
                           errors="backslashreplace", env=dict(os.environ, **(env or {})),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        print("    %s: no end after %d s" % (case, timeout))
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
        return "%s" % (repr(f()),)
    except BaseException as ex:
        return "raised %s: %s" % (type(ex).__name__, str(ex).split("\n")[0][:200])


found = []


def part(name, reproduced, control_ok):
    if not control_ok:
        print("%s: NOT SHOWN (the control failed)" % name)
        found.append(None)
        return
    found.append(reproduced)
    print("%s: %s" % (name, "REPRODUCED" if reproduced else "NOT REPRODUCED"))


def start(tmp, *args, **kwargs):
    import ctypes
    if sys.platform == "linux":
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    import jpype
    import jpype.imports
    import jpype.types
    kwargs.setdefault("classpath", [tmp])
    jpype.startJVM(*args, **kwargs)
    return jpype


def run():
    if sys.argv[1:2] == ["--child"]:
        tmp, case = sys.argv[2], sys.argv[3]
        sys.modules["__main__"].__dict__["case_" + case](tmp, *sys.argv[4:])
        return
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        sys.modules["__main__"].main(tmp)
    # 1: the fault is there.  2: nothing shown because a control failed.  0: gone.
    sys.exit(1 if any(found) else 2 if None in found else 0)


def case_p(tmp, how):
    jpype = start(tmp)
    X = jpype.JClass("X")

    class Impl:
        def required(self):
            return 7

        def optional(self):
            return 7

    if how == "inst":
        p = jpype.JProxy(X, inst=Impl())
    elif how == "dict":
        p = jpype.JProxy(X, dict={"required": lambda self: 7, "optional": lambda self: 7}, inst=Impl())
    else:
        # the methods are only on the instance
        p = jpype.JProxy(X, dict={}, inst=Impl())
    o = jpype.JObject(p, X)
    result(required=attempt(lambda: int(o.required())), optional=attempt(lambda: int(o.optional())))


def main(tmp):
    src = os.path.join(tmp, "X.java")
    with open(src, "w") as f:
        f.write("public interface X { int required(); default int optional() { return -1; } }")
    javac(tmp, [src])
    _, inst = child(tmp, "p", "inst")
    _, in_dict = child(tmp, "p", "dict")
    _, out = child(tmp, "p", "fallback")
    ok = all(c.get(k) == "7" for c in (inst, in_dict) for k in ("required", "optional"))
    part("a method missing from dict is not looked up in inst", out.get("required") != "7", ok)
    part("the Java default runs instead of the method of inst", out.get("optional") != "7", ok)


if __name__ == "__main__":
    run()
