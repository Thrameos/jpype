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


def jdk(tool):
    return os.path.join(os.environ["JAVA_HOME"], "bin", tool)


def javac(out, files=None):
    files = files or glob.glob(os.path.join(HERE, "**", "*.java"), recursive=True)
    subprocess.run([jdk("javac"), "-d", out] + files, check=True)


def child(tmp, name, *args, timeout=60):
    """Run one case in its own process and return what it printed as JSON."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp, name]
    try:
        p = subprocess.run(cmd + list(args), cwd=tmp, timeout=timeout, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        return {"died": "HANG"}
    for line in p.stdout.splitlines():
        if line.startswith("RESULT "):
            return json.loads(line[7:])
    return {"died": "exit %s %s" % (p.returncode, p.stderr.strip()[-300:])}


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
    print("%-28s %s | %s" % (name, word, seen))


def run(main):
    if sys.argv[1:2] == ["--child"]:
        result = CASES[sys.argv[3]](sys.argv[2], *sys.argv[4:])
        print("\nRESULT " + json.dumps(result))
        return
    with tempfile.TemporaryDirectory() as tmp:
        main(tmp)
    sys.exit(1 if any(PARTS) else 0)


CALLS = {
    "JClass('.')": lambda j: j.JClass("."),
    "JClass('no.Such')": lambda j: j.JClass("no.Such"),
    "JClass('int')": lambda j: j.JClass("int"),
    "JArray('int')": lambda j: j.JArray("int"),
    "JArray(JInt)": lambda j: j.JArray(j.JInt),
    "JClass('java.util.Map.Entry')": lambda j: j.JClass("java.util.Map.Entry"),
    "JArray('java.util.Map.Entry')": lambda j: j.JArray("java.util.Map.Entry"),
    "JArray('java.util.Map$Entry')": lambda j: j.JArray("java.util.Map$Entry"),
    "JArray('java.lang.String')": lambda j: j.JArray("java.lang.String"),
    "JArray('no.Such')": lambda j: j.JArray("no.Such"),
    "JArray(5)": lambda j: j.JArray(5),
    "JArray(object())": lambda j: j.JArray(object()),
}


@case
def call(tmp, key):
    import jpype
    jpype.startJVM()
    return attempt(lambda: CALLS[key](jpype))


def main(tmp):
    got = {k: str(child(tmp, "call", k)) for k in CALLS}
    for k, v in got.items():
        print("  %-32s %s" % (k, v))

    def ok(k):
        return got[k].startswith("ok")

    def type_error(k):
        return got[k].startswith("error TypeError")
    part("JClass('.')", not type_error("JClass('.')"),
         got["JClass('no.Such')"].startswith("error"),
         "%s; unknown name gives %s" % (got["JClass('.')"], got["JClass('no.Such')"][:40]))
    part("JArray('int')", not ok("JArray('int')"), ok("JArray(JInt)") and ok("JClass('int')"),
         got["JArray('int')"])
    part("JArray dotted inner class", not ok("JArray('java.util.Map.Entry')"),
         ok("JClass('java.util.Map.Entry')") and ok("JArray('java.util.Map$Entry')"),
         got["JArray('java.util.Map.Entry')"])
    part("JArray(5) not TypeError", not type_error("JArray(5)"),
         ok("JArray(JInt)"), got["JArray(5)"])
    part("JArray unknown name", not type_error("JArray('no.Such')"),
         ok("JArray('java.lang.String')"), got["JArray('no.Such')"])


if __name__ == "__main__":
    run(main)
