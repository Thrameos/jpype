#include <Python.h>
static PyObject *checkbuf(PyObject *m, PyObject *o) { return PyBool_FromLong(PyObject_CheckBuffer(o)); }
static PyObject *getbuf_full_ro(PyObject *m, PyObject *o)
{ Py_buffer v; if (PyObject_GetBuffer(o, &v, PyBUF_FULL_RO) < 0) return NULL;
  PyObject *r = Py_BuildValue("(in)", v.ndim, v.shape ? v.shape[0] : (Py_ssize_t) -1); PyBuffer_Release(&v); return r; }
static PyObject *getitem(PyObject *m, PyObject *args)
{ PyObject *o; Py_ssize_t i; if (!PyArg_ParseTuple(args, "On", &o, &i)) return NULL; return PySequence_GetItem(o, i); }
static PyMethodDef mm[] = {{"checkbuf", checkbuf, METH_O, ""}, {"getbuf_full_ro", getbuf_full_ro, METH_O, ""}, {"getitem", getitem, METH_VARARGS, ""}, {NULL}};
static struct PyModuleDef md = {PyModuleDef_HEAD_INIT, "capi3", NULL, -1, mm};
PyMODINIT_FUNC PyInit_capi3(void) { return PyModule_Create(&md); }
