#include <Python.h>
/* concat(a, b): PyUnicode_Concat.  seqsize(o): PySequence_Size.  bufsize(o): buffer length. */
static PyObject *concat(PyObject *m, PyObject *args)
{ PyObject *a, *b; if (!PyArg_ParseTuple(args, "OO", &a, &b)) return NULL; return PyUnicode_Concat(a, b); }
static PyObject *seqsize(PyObject *m, PyObject *o)
{ return PyLong_FromSsize_t(PySequence_Size(o)); }
static PyObject *bufsize(PyObject *m, PyObject *o)
{ Py_buffer v; if (PyObject_GetBuffer(o, &v, PyBUF_SIMPLE) < 0) return NULL; Py_ssize_t n = v.len; PyBuffer_Release(&v); return PyLong_FromSsize_t(n); }
static PyMethodDef mm[] = {{"concat", concat, METH_VARARGS, ""}, {"seqsize", seqsize, METH_O, ""}, {"bufsize", bufsize, METH_O, ""}, {NULL}};
static struct PyModuleDef md = {PyModuleDef_HEAD_INIT, "capi2", NULL, -1, mm};
PyMODINIT_FUNC PyInit_capi2(void) { return PyModule_Create(&md); }
