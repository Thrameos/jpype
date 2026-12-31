"""A proxy of a class-path interface and a platform-loader interface.

Run: python repro.py        (JAVA_HOME set)
Each try is a new process. Exit code 1: reproduced, 0: not, 2: not shown.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TRIES = 20


def child(mode, classes):
    import jpype
    jpype.startJVM(classpath=[classes])

    class Base(object):
        @jpype.JOverride
        def name(self):
            return "ok"

        @jpype.JOverride
        def run(self):
            pass

        @jpype.JOverride
        def acceptsURL(self, url):
            return False

        @jpype.JOverride
        def connect(self, url, props):
            return None

        @jpype.JOverride
        def getMajorVersion(self):
            return 1

        @jpype.JOverride
        def getMinorVersion(self):
            return 0

        @jpype.JOverride
        def getPropertyInfo(self, url, props):
            return None

        @jpype.JOverride
        def jdbcCompliant(self):
            return False

        @jpype.JOverride
        def getParentLogger(self):
            return None

    other = {"driver": "java.sql.Driver", "runnable": "java.lang.Runnable"}[mode]
    cls = jpype.JImplements("Named", other)(Base)
    try:
        got = str(jpype.JClass("Named").use(cls()))
        print("RESULT", got)
    except Exception as ex:
        print("RESULT", type(ex).__name__, str(ex)[:200].replace("\n", " "))


def main():
    import jpype
    print("JPype", jpype.__version__)
    javac = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.check_call([javac, "-d", tmp, os.path.join(HERE, "Named.java")])
        counts = {}
        for mode in ("driver", "runnable"):
            failures, sample = 0, None
            for _ in range(TRIES):
                p = subprocess.run([sys.executable, os.path.abspath(__file__), mode, tmp],
                                   capture_output=True, text=True, timeout=120, cwd=tmp)
                got = [l[7:].strip() for l in p.stdout.splitlines() if l.startswith("RESULT ")]
                got = got[0] if got else "exit %s" % p.returncode
                if got != "ok":
                    failures += 1
                    sample = got
            counts[mode] = failures
            print("Named + %s: %d of %d failed" % (mode, failures, TRIES), sample or "")
    if counts["runnable"]:
        print("NOT SHOWN: control failed")
        return 2
    print("REPRODUCED" if counts["driver"] else "NOT REPRODUCED")
    return 1 if counts["driver"] else 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        child(sys.argv[1], sys.argv[2])
    else:
        sys.exit(main())
