import sys, capi3
class Q(bytes):
    def __len__(self):
        return 5
n = sys.implementation.name
for label, o in (("bytes", b"abc"), ("bytes subclass", Q(b"abc"))):
    print(n, label, "PyObject_CheckBuffer:", capi3.checkbuf(o))
    try: print(n, label, "GetBuffer(FULL_RO) ndim/shape:", capi3.getbuf_full_ro(o))
    except Exception as e: print(n, label, "GetBuffer(FULL_RO):", type(e).__name__, e)
    try: print(n, label, "PySequence_GetItem(o, 3):", capi3.getitem(o, 3))
    except Exception as e: print(n, label, "PySequence_GetItem(o, 3):", type(e).__name__, e)
