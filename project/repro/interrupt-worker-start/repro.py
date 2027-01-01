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


def interrupted(tmp, name, *args):
    """Start a child, send it SIGINT one second after it says READY."""
    import signal
    import time
    p = subprocess.Popen(command(tmp, name, *args), cwd=tmp, text=True,
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        for line in p.stdout:
            if line.startswith("READY"):
                break
        time.sleep(1.0)
        p.send_signal(signal.SIGINT)
        out = p.communicate(timeout=40)[0]
    except subprocess.TimeoutExpired:
        p.kill()
        p.communicate()
        return {"died": "HANG"}
    finally:
        if p.poll() is None:
            p.kill()
    return parse(p.returncode, out, "")


@case
def blocked(tmp, starter, call):
    import threading
    import time
    import jpype

    def start():
        jpype.startJVM(interrupt=False)

    if starter == "main":
        start()
    else:
        t = threading.Thread(target=start)
        t.start()
        t.join()
    Thread = jpype.JClass("java.lang.Thread")
    lock = jpype.JClass("java.lang.Object")()

    def wait():
        with jpype.synchronized(lock):
            lock.wait(6000)

    ops = {"sleep": lambda: Thread.sleep(6000), "wait": wait,
           "time.sleep": lambda: time.sleep(6)}
    seen = "returned"
    print("READY", flush=True)
    t0 = time.time()
    try:
        ops[call]()
        time.sleep(0.2)
    except KeyboardInterrupt:
        seen = "KeyboardInterrupt"
    except BaseException as ex:
        seen = type(ex).__name__
    result = {"seen": seen, "after": round(time.time() - t0, 1)}
    print("\nRESULT " + json.dumps(result), flush=True)
    os._exit(0)


def main(tmp):
    for call in ("sleep", "wait"):
        good = interrupted(tmp, "blocked", "main", call)
        bad = interrupted(tmp, "blocked", "worker", call)
        ok = good.get("seen") == "KeyboardInterrupt" and good.get("after", 9) < 3
        part("Thread.sleep" if call == "sleep" else "Object.wait",
             bad.get("after", 0) > 4, ok,
             "started on a worker: %s; started on main: %s" % (bad, good))


if __name__ == "__main__":
    run(main)
