# Subclassing pickle.Unpickler and calling pickle.Unpickler.__init__ (what
# jpype.pickle.JUnpickler does) fails on PyPy: _pickle.Unpickler defines
# __new__ but no __init__, so the call reaches object.__init__.
import io, pickle, sys
class U(pickle.Unpickler):
    def __init__(self, f, *a, **k):
        pickle.Unpickler.__init__(self, f, *a, **k)
try:
    print(sys.implementation.name, U(io.BytesIO(pickle.dumps(1))).load())
except TypeError as e:
    print(sys.implementation.name, "TypeError:", e)
