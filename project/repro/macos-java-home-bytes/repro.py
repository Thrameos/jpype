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


def case_mac(tmp, where):
    import platform
    import jpype
    jf = sys.modules["jpype._jvmfinder"]
    os.environ.pop("JAVA_HOME", None)
    home = os.path.join(tmp, "jdk-" + where)
    lib = os.path.join(home, "lib", "libjli.dylib")
    os.makedirs(os.path.dirname(lib), exist_ok=True)
    open(lib, "w").close()
    known = os.path.dirname(home) if where == "known" else os.path.join(tmp, "none")
    platform.mac_ver = lambda: ("14.2.1", ("", "", ""), "arm64")
    subprocess.check_output = lambda *a, **k: home.encode() + b"\n"

    class Finder(jf.DarwinJVMFinder):
        _locations = (known,)
        _java = os.path.join(tmp, "no-java")
    got = Finder().get_jvm_path()
    result(type=type(got).__name__, is_library=os.fsdecode(got) == os.path.realpath(lib))


def main(tmp):
    tmp = os.path.realpath(tmp)
    _, control = child(tmp, "mac", "known")
    status, out = child(tmp, "mac", "fallback")
    part("java_home's folder is returned as bytes",
         status != 0 or out.get("type") != "str" or not out.get("is_library"),
         control.get("type") == "str" and control.get("is_library") is True)

if __name__ == "__main__":
    run()
