# A contiguous buffer request on a stepped slice is granted

Wrong: `a[::2]` of a primitive array grants `PyBUF_C_CONTIGUOUS`, `F_CONTIGUOUS` and
`ANY_CONTIGUOUS` with a strided view. A consumer that then reads `len` bytes from `buf`
gets 0,1,2,3 instead of 0,2,4,6.
Run: `python repro.py` with `JAVA_HOME` set and numpy present.
Expected: `BufferError`, as numpy gives.
Seen: the request is granted.
Control: `a[1:5]` reads right; numpy refuses the same request.
`memoryview`, `bytes` and `numpy.ascontiguousarray` do not ask this way and give right data.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
