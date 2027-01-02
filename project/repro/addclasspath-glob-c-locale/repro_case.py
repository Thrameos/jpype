import ctypes, sys, os, tempfile, zipfile, shutil
ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
import jpype

# usage: repro.py bad|good   (run with LC_ALL=C)
# addClassPath("dir/*") after the start, with one name the locale can not encode
d = tempfile.mkdtemp()
def jar(name, mark):
    with open(os.path.join(os.fsencode(d), name), "wb") as f, zipfile.ZipFile(f, "w") as z:
        z.writestr(mark, "x")
for i in range(12):
    jar(b"j%02d.jar" % i, "m%02d.txt" % i)
if sys.argv[1] == "bad":
    jar("\u00e9.jar".encode("utf-8"), "bad.txt")
jpype.startJVM()
try:
    jpype.addClassPath(d + "/*")
    print("added")
except Exception as ex:
    print("raised", type(ex).__name__)
cl = jpype.JClass("org.jpype.JPypeContext").getInstance().getClassLoader()
print("missing", sum(cl.getResource("m%02d.txt" % i) is None for i in range(12)), "of 12")
shutil.rmtree(os.fsencode(d))
