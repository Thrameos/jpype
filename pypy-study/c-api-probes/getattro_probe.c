#include <Python.h>
static PyObject *probe(PyObject *m, PyObject *a)
{ return PyUnicode_FromFormat("%s", PyBaseObject_Type.tp_getattro == PyObject_GenericGetAttr ? "generic" : "not PyObject_GenericGetAttr"); }
static PyMethodDef mm[] = {{"probe", probe, METH_NOARGS, ""}, {NULL}};
static struct PyModuleDef md = {PyModuleDef_HEAD_INIT, "gprobe", NULL, -1, mm};
PyMODINIT_FUNC PyInit_gprobe(void) { return PyModule_Create(&md); }
