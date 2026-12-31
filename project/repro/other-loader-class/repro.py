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


def case_go(tmp, where):
    import jpype
    jpype.startJVM(classpath=[os.path.join(tmp, "cp")])
    if where == "classpath":
        C = jpype.JClass("Known")
        name = "Known"
    else:
        url = jpype.JClass("java.io.File")(os.path.join(tmp, "other")).toURI().toURL()
        loader = jpype.JClass("java.net.URLClassLoader")([url])
        C = jpype.JClass(loader.loadClass("Hidden"))
        name = "Hidden"
    Array = jpype.JClass("java.lang.reflect.Array")
    out = {"newInstance": attempt(lambda: len(Array.newInstance(C.class_, 2))),
           "JArray(C)": attempt(lambda: len(jpype.JArray(C)(2))),
           "C[2]": attempt(lambda: len(C[2]))}

    def customize():
        @jpype.JImplementationFor(name)
        class Extra:
            def extra(self):
                return "extra"
        return C().extra()
    out["JImplementationFor"] = attempt(customize)

    def customize_wrapper():
        @jpype.JImplementationFor(C)
        class More:
            def more(self):
                return "more"
        return C().more()
    out["JImplementationFor(C), for information"] = attempt(customize_wrapper)
    result(**out)


def main(tmp):
    for sub, name in [("cp", "Known"), ("other", "Hidden")]:
        src = os.path.join(tmp, name + ".java")
        with open(src, "w") as f:
            f.write("public class %s {}\n" % name)
        javac = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
        subprocess.run([javac, "-d", os.path.join(tmp, sub), src], check=True)
    _, control = child(tmp, "go", "classpath")
    _, out = child(tmp, "go", "loader")
    for key, good in [("JArray(C)", "2"), ("C[2]", "2"), ("JImplementationFor", "'extra'")]:
        part("%s on a class of another loader fails" % key, out.get(key) != good,
             control.get(key) == good and out.get("newInstance") == "2")


if __name__ == "__main__":
    run()
