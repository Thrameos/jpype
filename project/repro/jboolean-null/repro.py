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
def nulls(tmp):
    import jpype
    from jpype import JObject, JClass
    jpype.startJVM()

    def null(name):
        return JObject(None, JClass("java.lang." + name))

    return {"JBoolean": attempt(lambda: jpype.JBoolean(null("Boolean"))),
            "parameter": attempt(lambda: jpype.JArray(jpype.JBoolean)(1).__setitem__(0, null("Boolean"))),
            "None": attempt(lambda: jpype.JBoolean(None))}


@case
def jint(tmp):
    import jpype
    jpype.startJVM()
    null = jpype.JObject(None, jpype.JClass("java.lang.Integer"))
    return {"JInt": attempt(lambda: jpype.JInt(null))}


def main(tmp):
    got = child(tmp, "nulls")
    ok = got.get("parameter", "").startswith("error")
    print("  JInt of a null Integer:", child(tmp, "jint").get("JInt", "the process died"))
    part("JBoolean(null Boolean)", got.get("JBoolean") == "ok False", ok, got)


if __name__ == "__main__":
    run(main)
