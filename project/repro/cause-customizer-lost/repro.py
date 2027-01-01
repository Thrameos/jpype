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
def thrown(tmp, failing):
    import traceback
    import jpype
    jpype.startJVM(classpath=[tmp])
    if failing != "none":
        @jpype.JImplementationFor("demo." + failing)
        class _Failing:
            def __jclass_init__(cls):
                raise ValueError("customizer failed")
    Source = jpype.JClass("demo.Source")
    seen = []
    for _ in range(2):
        try:
            (Source.deep if failing == "Deep" else Source.direct)()
        except BaseException as ex:
            text = "".join(traceback.format_exception(type(ex), ex, ex.__traceback__))
            seen.append({"type": type(ex).__name__, "cause": ex.__cause__ is not None,
                         "context": ex.__context__ is not None,
                         "java frames": "Source.java" in text,
                         "says why": "customizer failed" in text})
    return seen


def main(tmp):
    good = child(tmp, "thrown", "none")
    ok = isinstance(good, list) and good[0]["cause"] and good[0]["java frames"]
    for failing, label in (("Cause", "customizer of the cause"),
                           ("Deep", "customizer of the cause's cause")):
        got = child(tmp, "thrown", failing)
        lost = isinstance(got, list) and not (got[0]["cause"] or got[0]["java frames"]
                                              or got[0]["says why"])
        part(label, lost, ok, "first %s, second %s" % tuple(got) if isinstance(got, list) else got)


if __name__ == "__main__":
    run(main)
