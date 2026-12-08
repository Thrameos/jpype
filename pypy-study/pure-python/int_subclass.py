# int.__int__(self) / int.__index__(self) on an int subclass that overrides
# __int__ dispatch back to the override on PyPy (RecursionError); CPython
# returns the plain int.  float.__float__/float.__int__ are fine on both.
import sys
class I(int):
    def __int__(self): return int.__int__(self)
class J(int):
    def __int__(self): return int.__index__(self)
for C in (I, J):
    try: print(sys.implementation.name, C.__name__, int(C(6)))
    except RecursionError: print(sys.implementation.name, C.__name__, "RecursionError")
