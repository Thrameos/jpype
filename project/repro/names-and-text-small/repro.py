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


NAMES = ["java.lang.Runnable", "java.util.concurrent.Callable", "java.lang.Comparable",
         "java.io.Serializable", "java.lang.AutoCloseable"]


def case_names(tmp):
    jpype = start(tmp)
    E = jpype.JClass("java.lang.RuntimeException")
    proxy = jpype.JProxy([jpype.JClass(n) for n in NAMES], dict={})
    obj = jpype.JObject(proxy, jpype.JClass("java.lang.Object"))
    P = jpype.JPackage("rp")
    result(trailing=attempt(lambda: jpype.JClass("java.lang.String.").class_.getName()),
           plain=attempt(lambda: str(jpype.JClass("java.lang.String").class_.getName())),
           message=E().message(), said=str(E("said").message()),
           order=[str(c.getName()) for c in obj.getClass().getInterfaces()],
           a=dir(getattr(P, "print_")), listed=dir(P))


def main(tmp):
    javac = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
    for pkg, cls in (("print", "One"), ("print_", "Two")):
        src = os.path.join(tmp, cls + ".java")
        with open(src, "w") as f:
            f.write("package rp.%s; public class %s {}" % (pkg, cls))
        subprocess.run([javac, "-d", tmp, src], check=True)
    _, out = child(tmp, "names")
    part("a trailing dot is ignored", "raised" not in out.get("trailing", "raised"),
         "java.lang.String" in out.get("plain", ""))
    part("message() is the text None", out.get("message") == "None", out.get("said") == "said")
    part("the interfaces of a JProxy lose their order", out.get("order") != NAMES)
    part("packages print and print_ share one name", len(out.get("listed", [])) < 2)


if __name__ == "__main__":
    run()
