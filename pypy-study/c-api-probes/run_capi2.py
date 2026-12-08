import sys, capi2
class S(str):
    def __add__(self, other):
        return capi2.concat(self, other)
class Q(bytes):
    def __len__(self):
        return 5
name = sys.implementation.name
try:
    print(name, "PyUnicode_Concat(str subclass with __add__, str):", repr(S("x") + "y"))
except RecursionError:
    print(name, "PyUnicode_Concat(str subclass with __add__, str): RecursionError")
print(name, "PySequence_Size(bytes subclass, __len__ -> 5):", capi2.seqsize(Q(b"abc")))
