import ctypes, sys
ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
import jpype
jpype.startJVM(classpath=[sys.argv[1]])
T = jpype.JClass("org.jpype.javadoc.JavadocTransformer")
W = jpype.JClass("org.jpype.javadoc.JavadocTransformer$Workspace").class_.getDeclaredConstructor(jpype.JClass("java.lang.Class"))
W.setAccessible(True)
for name in ("Plain", "\u00c9tude"):
    cls = jpype.JClass(name).class_
    print(ascii(name), "#f ->", T().toReference(W.newInstance(cls), "#f"), flush=True)
