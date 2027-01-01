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


def render(tmp, sources):
    """javac and javadoc of the given sources; returns the class path."""
    files = []
    for name, text in sources.items():
        path = os.path.join(tmp, "src", "jd", name + ".java")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write("package jd;\n" + text)
        files.append(path)
    cp = [os.path.join(tmp, "classes"), os.path.join(tmp, "api")]
    javac(cp[0], files)
    subprocess.run([jdk("javadoc"), "-quiet", "-Xdoclint:none", "-d", cp[1]] + files,
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return cp


def case_c(tmp, name, member="", first=""):
    jpype = start(tmp, classpath=[os.path.join(tmp, "classes"), os.path.join(tmp, "api")])
    if first:
        jpype.JClass(first).__doc__
    obj = jpype.JClass(name)
    if member:
        obj = getattr(obj, member)
    result(doc=str(obj.__doc__))


def doc(tmp, *args):
    return " ".join(child(tmp, "c", *args)[1].get("doc", "").split())


def main(tmp):
    render(tmp, {'Plain': '/** See {@linkplain jd.Code the helper} first. */\npublic class Plain {}\n', 'Code': '/** Press <code>enter</code> to go on. */\npublic class Code {}\n', 'Mail': '/** Ask <a href="mailto:list@example.org">the mailing list</a> first. */\npublic class Mail {}\n', 'Web': '/** See <a href="http://example.org/">the manual</a> first. */\npublic class Web {}\n'})
    web = doc(tmp, "jd.Web")
    ok = "the manual" in web
    part("the words of {@linkplain} are lost", "the helper" not in doc(tmp, "jd.Plain"), ok)
    part("the words of a mailto link are lost", "the mailing list" not in doc(tmp, "jd.Mail"), ok)


if __name__ == "__main__":
    run()
