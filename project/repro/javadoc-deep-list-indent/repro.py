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


def case_doc(tmp):
    import ctypes
    if sys.platform == "linux":
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    import jpype
    jpype.startJVM(classpath=[os.path.join(tmp, "c"), os.path.join(tmp, "api")])
    lines = str(jpype.JClass("jd.P").deep.__doc__).splitlines()
    result(**{"l%d" % i: next((len(s) - len(s.lstrip()) for s in lines if s.strip() == "- level%d" % i), -1)
              for i in (0, 5, 12)})


def main(tmp):
    text = "x"
    for i in range(13):
        text = "<ul><li>level%d\n   * %s</li></ul>" % (12 - i, text)
    os.makedirs(os.path.join(tmp, "src"))
    path = os.path.join(tmp, "src", "P.java")
    with open(path, "w") as f:
        f.write("package jd;\npublic class P {\n  /**\n   * Nested.\n   * %s\n   */\n"
                "  public static void deep() {}\n}\n" % text)
    jdk = os.path.join(os.environ["JAVA_HOME"], "bin")
    subprocess.run([os.path.join(jdk, "javac"), "-d", os.path.join(tmp, "c"), path], check=True)
    subprocess.run([os.path.join(jdk, "javadoc"), "-quiet", "-Xdoclint:none", "-d",
                    os.path.join(tmp, "api"), path], check=True, stdout=subprocess.DEVNULL)
    status, out = child(tmp, "doc")
    ok = status == 0 and out.get("l5", -1) > out.get("l0", -1) >= 0
    part("level 12 is indented less than level 5", out.get("l12", 99) < out.get("l5", 0), ok)

if __name__ == "__main__":
    run()
