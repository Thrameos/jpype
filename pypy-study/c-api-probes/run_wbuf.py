# A writable buffer request on an object whose buffer is read-only.
import wbuf

try:
    wbuf.w(b"abc")
except Exception as ex:
    print(type(ex).__name__, ex)
