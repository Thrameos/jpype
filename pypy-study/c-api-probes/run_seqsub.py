# The sequence API on a C type with the slots of JPype's array type, and on
# a Python subclass of it (as JPype's Java array classes are).
import sys
import seqsub


class Sub(seqsub.Base):
    pass


for label, obj in [("C type", seqsub.Base()), ("Python subclass", Sub())]:
    for call, result in sorted(seqsub.calls(obj).items()):
        print("%-15s %-26s %s" % (label, call, result))
