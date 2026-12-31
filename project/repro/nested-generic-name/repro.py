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


NAMES = [
    "java.util.List<java.util.Map<java.lang.String,java.lang.Object>>",
    "java.util.Map<java.lang.String,java.lang.Object>",
    "java.util.List<java.util.List<java.lang.String>>",
    "java.util.Map<java.lang.String,java.util.List<java.lang.Object>>",
    "java.util.Map<java.util.Map<java.lang.String,java.lang.Object>,java.lang.Object>",
    "java.util.List<java.lang.String,java.lang.Object>",
]


@case
def all_(tmp):
    import jpype
    jpype.startJVM()
    return {n: attempt(lambda: jpype.JClass(n).class_.getName()) for n in NAMES}


def main(tmp):
    got = child(tmp, "all_")
    if "died" in got:
        print(got)
        return
    for k, v in got.items():
        print("  %-84s %s" % (k, v))
    control = got[NAMES[1]].startswith("ok") and got[NAMES[2]].startswith("ok")
    part("List<Map<K,V>>", not got[NAMES[0]].startswith("ok"), control, got[NAMES[0]])
    part("Map<K,List<V>>", not got[NAMES[3]].startswith("ok"), control, got[NAMES[3]])
    part("Map<Map<K,V>,V>", not got[NAMES[4]].startswith("ok"), control, got[NAMES[4]])
    part("wrong count accepted", got[NAMES[5]].startswith("ok"), control, got[NAMES[5]])


if __name__ == "__main__":
    run(main)
