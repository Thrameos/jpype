import os
import subprocess
import sys
import tempfile

import jpype

HERE = os.path.dirname(os.path.abspath(__file__))


def call(f):
    try:
        return str(f(1))
    except TypeError as ex:
        return "TypeError: " + str(ex).splitlines()[0]


with tempfile.TemporaryDirectory() as tmp:
    javac = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
    subprocess.run([javac, "-d", tmp, os.path.join(HERE, "Overloads.java")], check=True)
    jpype.startJVM(classpath=[tmp])
    Overloads = jpype.JClass("Overloads")
    names = ["intOrLong", "longOrDouble", "same"]
    java = dict(zip(names, str(Overloads.java()).split()))
    found = {name: call(getattr(Overloads, name)) for name in names}
    jpype.shutdownJVM()

for name in names:
    print("%s(1): Java runs %s, JPype: %s" % (name, java[name], found[name]))
if found["same"] != java["same"]:
    print("NOT SHOWN (the control failed)")
    sys.exit(2)
wrong = [name for name in names if found[name] != java[name]]
print("REPRODUCED" if wrong else "NOT REPRODUCED")
sys.exit(1 if wrong else 0)
