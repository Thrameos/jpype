#include <Python.h>
/* Request SIGINT the way JPype does on PyPy (_thread.interrupt_main), then
 * ask PyErr_CheckSignals() from C whether a signal is pending. */
static PyObject *interrupt_then_check(PyObject *m, PyObject *unused)
{
	PyObject *thread = PyImport_ImportModule("_thread");
	if (thread == NULL) return NULL;
	PyObject *r = PyObject_CallMethod(thread, "interrupt_main", NULL);
	Py_DECREF(thread);
	if (r == NULL) return NULL;
	Py_DECREF(r);
	int rc = PyErr_CheckSignals();
	PyObject *pending = PyErr_Occurred();
	PyObject *out = Py_BuildValue("(is)", rc, pending ? ((PyTypeObject*) pending)->tp_name : "none");
	PyErr_Clear();
	return out;
}
static PyMethodDef mm[] = {{"interrupt_then_check", interrupt_then_check, METH_NOARGS, ""}, {NULL}};
static struct PyModuleDef md = {PyModuleDef_HEAD_INIT, "checksig", NULL, -1, mm};
PyMODINIT_FUNC PyInit_checksig(void) { return PyModule_Create(&md); }
