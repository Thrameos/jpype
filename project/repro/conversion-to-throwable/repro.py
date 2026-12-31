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


def case_go(tmp, registered):
    import jpype
    jpype.startJVM(classpath=[tmp])
    T = jpype.JClass("Target")
    if registered == "yes":
        @jpype.JConversion("java.lang.Throwable", instanceof=jpype.JClass("java.util.ArrayList"))
        def convert(jcls, obj):
            return jpype.JClass("java.lang.Exception")("from a list")
    String = jpype.JClass("java.lang.String")
    out = {}
    try:
        out["received"] = str(T.take(String))
        out["accepted"] = True
    except Exception as e:
        out["received"] = "%s: %s" % (type(e).__name__, str(e)[:100])
        out["accepted"] = False
    if registered == "yes":
        out["list_converts"] = attempt(lambda: str(T.take(jpype.JClass("java.util.ArrayList")())))
    result(**out)


def main(tmp):
    _, control = child(tmp, "go", "no")
    _, out = child(tmp, "go", "yes")
    part("a JClass is passed where Java declares Throwable", out.get("accepted") is True,
         control.get("accepted") is False)


if __name__ == "__main__":
    run()
