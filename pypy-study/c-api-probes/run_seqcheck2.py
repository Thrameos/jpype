import sys, seqcheck
from collections.abc import Sequence
n = sys.implementation.name
class Before(seqcheck.Base):
    pass
Sequence.register(seqcheck.Base)
class After(seqcheck.Base):
    pass
class Generic(seqcheck.Base):
    def __getitem__(self, i):
        return i
print(n, "subclass made before Sequence.register(Base):", seqcheck.check(Before()))
print(n, "subclass made after Sequence.register(Base): ", seqcheck.check(After()))
print(n, "subclass defining __getitem__ in Python:     ", seqcheck.check(Generic()))
