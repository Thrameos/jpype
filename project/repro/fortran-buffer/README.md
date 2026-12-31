# A Fortran order buffer request is answered in C order

Wrong: a request with `PyBUF_F_CONTIGUOUS` on an `int[2][3]` is granted, with C order
strides (12, 4) and `f_contiguous` False.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the request is refused.
Seen: granted, 3 of 3 runs.
Control: numpy refuses the same request on a C ordered array ("not Fortran contiguous").
The changelog says these buffers are C contiguous; it says nothing of such a request.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
