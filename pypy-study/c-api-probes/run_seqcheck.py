import sys, seqcheck
class Sub(seqcheck.Base):
    pass
n = sys.implementation.name
print(n, "PySequence_Check(Base())", seqcheck.check(seqcheck.Base()))
print(n, "PySequence_Check(Python subclass of Base)", seqcheck.check(Sub()))
