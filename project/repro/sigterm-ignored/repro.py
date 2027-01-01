import ctypes
import glob
import json
import os
import subprocess
import sys
import tempfile

try:
    ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)  # no core dump from a crashing child
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))


def javac(out, files=None, tool="javac", extra=()):
    files = files or glob.glob(os.path.join(HERE, "**", "*.java"), recursive=True)
    exe = os.path.join(os.environ["JAVA_HOME"], "bin", tool)
    subprocess.run([exe, "-d", out] + list(extra) + files, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def child(tmp, case, *args, timeout=60):
    """Run one case in its own process.  Returns the result dict."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp, case] + list(args)
    try:
        p = subprocess.run(cmd, cwd=tmp, timeout=timeout, text=True,
                           errors="backslashreplace",
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        print("    HANG")
        return {}
    out = {}
    for line in p.stdout.splitlines():
        if line.startswith("RESULT "):
            out = json.loads(line[7:])
    for key, value in out.items():
        print("    %s: %s" % (key, value))
    if p.returncode != 0:
        print("    exit status %s: %s" % (p.returncode, p.stderr.strip().splitlines()[-3:]))
    return out


def result(**kw):
    print("RESULT " + json.dumps(kw))
    sys.stdout.flush()


def attempt(f):
    """The value of f() as text, or the exception it raised."""
    try:
        return repr(f())
    except BaseException as ex:
        lines = str(ex).strip().splitlines() or [""]
        return "raised %s: %s" % (type(ex).__name__, lines[0][:160])


found = []


def part(name, reproduced, control_ok=True):
    if not control_ok:
        print("%s: NOT SHOWN (the control failed)" % name)
        found.append(True)
        return
    found.append(reproduced)
    print("%s: %s" % (name, "REPRODUCED" if reproduced else "NOT REPRODUCED"))

def case_go(tmp, mode):
    import signal
    import time
    import jpype
    if mode != "nojvm":
        jpype.startJVM(interrupt=mode == "true")
    if mode == "handler":
        signal.signal(signal.SIGTERM, lambda *a: sys.exit(7))
    print("ready", flush=True)
    if mode == "java":
        try:
            jpype.JClass("java.lang.Thread").sleep(3000)
        except Exception as ex:
            print("Java sleep raised", type(ex).__name__, flush=True)
    end = time.time() + 3
    while time.time() < end:
        time.sleep(0.1)
    print("survived", flush=True)


def term(tmp, mode):
    import signal
    import time
    p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--child", tmp, "go", mode],
                         cwd=tmp, text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        while p.stdout.readline().strip() not in ("ready", ""):
            pass
        time.sleep(1)
        p.send_signal(signal.SIGTERM)
        out = p.communicate(timeout=20)[0]
    except subprocess.TimeoutExpired:
        p.kill()
        out = p.communicate()[0]
    finally:
        if p.poll() is None:
            p.kill()
    out = out.strip().replace("\n", " | ")[:200]
    print("    %s: exit status %s %s" % (mode, p.returncode, out))
    return p.returncode, out


def main(tmp):
    got = {m: term(tmp, m) for m in ("nojvm", "true", "false", "java", "handler")}
    ok = got["nojvm"][0] != 0 and got["true"][0] != 0 and got["handler"][0] == 7
    part("the process survives SIGTERM", "survived" in got["false"][1], ok)
    part("a blocking Java call raises InterruptedException",
         "InterruptedException" in got["java"][1], ok)


def run():
    if sys.argv[1:2] == ["--child"]:
        globals()["case_" + sys.argv[3]](sys.argv[2], *sys.argv[4:])
        return
    with tempfile.TemporaryDirectory() as tmp:
        main(tmp)
    sys.exit(1 if any(found) else 0)


if __name__ == "__main__":
    run()
