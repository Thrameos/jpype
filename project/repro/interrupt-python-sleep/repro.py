import ctypes
import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = {}
PARTS = []


def case(fn):
    CASES[fn.__name__] = fn
    return fn


def javac(out):
    tool = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
    files = glob.glob(os.path.join(HERE, "**", "*.java"), recursive=True)
    if files:
        subprocess.run([tool, "-d", out] + files, check=True)


def command(tmp, name, *args):
    return [sys.executable, os.path.abspath(__file__), "--child", tmp, name] + list(args)


def parse(returncode, out, err):
    for line in out.splitlines():
        if line.startswith("RESULT "):
            return json.loads(line[7:])
    return {"died": "exit %s %s" % (returncode, err.strip()[-300:])}


def child(tmp, name, *args, timeout=60):
    """Run one case in its own process and return what it printed as JSON."""
    try:
        p = subprocess.run(command(tmp, name, *args), cwd=tmp, timeout=timeout,
                           text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        return {"died": "HANG"}
    return parse(p.returncode, p.stdout, p.stderr)


def attempt(fn):
    """'ok <value>' or 'error <type>: <first line of the message>'."""
    try:
        value = fn()
    except BaseException as ex:
        text = str(ex).strip().split("\n")[0]
        return "error %s: %s" % (type(ex).__name__, text[:120])
    return "ok %s" % (str(value)[:200],)


def part(name, reproduced, control_ok, seen):
    if not control_ok:
        word = "NOT SHOWN (the control failed)"
    else:
        word = "REPRODUCED" if reproduced else "NOT REPRODUCED"
    PARTS.append(control_ok and reproduced)
    print("%-30s %s | %s" % (name, word, seen))


def run(main):
    if sys.argv[1:2] == ["--child"]:
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
        result = CASES[sys.argv[3]](sys.argv[2], *sys.argv[4:])
        print("\nRESULT " + json.dumps(result), flush=True)
        return
    with tempfile.TemporaryDirectory() as tmp:
        javac(tmp)
        main(tmp)
    sys.exit(1 if any(PARTS) else 0)


@case
def sleep(tmp, mode):
    import signal
    import threading
    import time
    import jpype
    if mode == "jvm":
        jpype.startJVM(interrupt=False)
    threading.Timer(1.0, os.kill, (os.getpid(), signal.SIGINT)).start()
    seen = "returned"
    t0 = time.time()
    try:
        time.sleep(6)
        time.sleep(0.1)
    except KeyboardInterrupt:
        seen = "KeyboardInterrupt"
    result = {"seen": seen, "after": round(time.time() - t0, 1)}
    print("\nRESULT " + json.dumps(result), flush=True)
    os._exit(0)


def main(tmp):
    plain = child(tmp, "sleep", "plain")
    jvm = child(tmp, "sleep", "jvm")
    ok = plain.get("seen") == "KeyboardInterrupt" and plain.get("after", 9) < 3
    part("time.sleep", jvm.get("after", 0) > 4, ok,
         "with the JVM: %s; plain Python: %s" % (jvm, plain))


if __name__ == "__main__":
    run(main)
