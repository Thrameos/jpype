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
broken = []


def part(name, reproduced, control_ok=True):
    if not control_ok:
        print("%s: NOT SHOWN (the control failed)" % name)
        broken.append(name)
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
    sys.exit(2 if broken else 1 if any(found) else 0)


def case_win(tmp, key):
    import types
    import jpype
    jf = sys.modules["jpype._jvmfinder"]
    home = os.path.join(tmp, "jdk-21")
    dll = os.path.join(home, "bin", "server", "jvm.dll")
    os.makedirs(os.path.dirname(dll), exist_ok=True)
    open(dll, "w").close()
    base = "SOFTWARE\\JavaSoft\\" + key
    keys = {base: {"CurrentVersion": "21"},
            base + "\\21": {"RuntimeLib": dll, "JavaHome": home}}
    w = types.ModuleType("winreg")
    w.HKEY_LOCAL_MACHINE = ""

    def open_key(parent, name):
        p = parent + "\\" + name if parent else name
        if p not in keys:
            raise OSError(p)
        return p
    w.OpenKey = open_key
    w.QueryValueEx = lambda h, n: (keys[h][n], 1) if n in keys[h] else open_key(h, n)
    w.CloseKey = lambda h: None
    sys.modules["winreg"] = w
    got = jf.WindowsJVMFinder._get_from_registry()
    result(found=got is not None)


def main(tmp):
    _, control = child(tmp, "win", "JRE")
    status, out = child(tmp, "win", "JDK")
    part("a JDK under JavaSoft\\JDK is not found", status != 0 or not out.get("found"),
         control.get("found") is True)

if __name__ == "__main__":
    run()
