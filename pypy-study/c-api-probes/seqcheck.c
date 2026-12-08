/* A heap type with only mp_subscript + sq_length (like JPype's array base),
 * subclassed in Python.  Does PySequence_Check report it as a sequence? */
#include <Python.h>
static PyObject *getitem(PyObject *self, PyObject *key) { Py_INCREF(key); return key; }
static Py_ssize_t length(PyObject *self) { return 3; }
static PyType_Slot slots[] = {{Py_mp_subscript, getitem}, {Py_sq_length, length}, {0, NULL}};
static PyType_Spec spec = {"seqcheck.Base", sizeof(PyObject), 0, Py_TPFLAGS_DEFAULT | Py_TPFLAGS_BASETYPE, slots};
static PyObject *seqcheck(PyObject *m, PyObject *o) { return PyBool_FromLong(PySequence_Check(o)); }
static PyMethodDef mm[] = {{"check", seqcheck, METH_O, ""}, {NULL}};
static struct PyModuleDef md = {PyModuleDef_HEAD_INIT, "seqcheck", NULL, -1, mm};
PyMODINIT_FUNC PyInit_seqcheck(void)
{
	PyObject *m = PyModule_Create(&md);
	PyModule_AddObject(m, "Base", PyType_FromSpec(&spec));
	return m;
}
