#include <Python.h>
#define CHK(T, S) PyList_Append(out, Py_BuildValue("(ssi)", #T, #S, T.S != NULL))
static PyObject *probe(PyObject *m, PyObject *a)
{
	PyObject *out = PyList_New(0);
	CHK(PyType_Type, tp_setattro); CHK(PyType_Type, tp_traverse); CHK(PyType_Type, tp_init);
	CHK(PyType_Type, tp_getattro); CHK(PyType_Type, tp_clear);
	CHK(PyLong_Type, tp_richcompare); CHK(PyLong_Type, tp_new); CHK(PyLong_Type, tp_str);
	CHK(PyLong_Type, tp_repr); CHK(PyLong_Type, tp_hash);
	CHK(PyFloat_Type, tp_richcompare); CHK(PyFloat_Type, tp_str); CHK(PyFloat_Type, tp_repr);
	CHK(PyFloat_Type, tp_new); CHK(PyFloat_Type, tp_hash);
	CHK(PyUnicode_Type, tp_richcompare); CHK(PyUnicode_Type, tp_repr); CHK(PyUnicode_Type, tp_hash);
	CHK(PyBaseObject_Type, tp_getattro);
	return out;
}
static PyMethodDef mm[] = {{"probe", probe, METH_NOARGS, ""}, {NULL}};
static struct PyModuleDef md = {PyModuleDef_HEAD_INIT, "slots", NULL, -1, mm};
PyMODINIT_FUNC PyInit_slots(void) { return PyModule_Create(&md); }
