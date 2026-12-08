/* A C heap type with the slots of JPype's array type: sq_length,
 * mp_subscript and mp_ass_subscript.  The calls are made on an instance of
 * the C type and of a Python subclass of it. */
#include <Python.h>

static Py_ssize_t length(PyObject *self) { return 3; }
static PyObject *subscript(PyObject *self, PyObject *key)
{
	Py_ssize_t i = PyNumber_AsSsize_t(key, PyExc_IndexError);
	if (i == -1 && PyErr_Occurred())
		return NULL;
	if (i < 0 || i >= 3)
	{
		PyErr_SetString(PyExc_IndexError, "index out of range");
		return NULL;
	}
	return PyLong_FromSsize_t(i * 10);
}
static int assign(PyObject *self, PyObject *key, PyObject *v) { return 0; }

static PyType_Slot slots[] = {
	{Py_sq_length, (void*) length},
	{Py_mp_subscript, (void*) subscript},
	{Py_mp_ass_subscript, (void*) assign},
	{0}};
static PyType_Spec spec = {"seqsub.Base", 0, 0,
	Py_TPFLAGS_DEFAULT | Py_TPFLAGS_BASETYPE, slots};

static PyObject *error(void)
{
	PyObject *t, *v, *tb;
	PyErr_Fetch(&t, &v, &tb);
	PyObject *s = PyUnicode_FromFormat("%s: %S", ((PyTypeObject*) t)->tp_name, v);
	Py_XDECREF(t);
	Py_XDECREF(v);
	Py_XDECREF(tb);
	return s;
}

static PyObject *calls(PyObject *m, PyObject *o)
{
	int check = PySequence_Check(o);
	Py_ssize_t n = PySequence_Size(o);
	PyObject *size = (n < 0) ? error() : PyLong_FromSsize_t(n);
	PyObject *item = PySequence_GetItem(o, 1);
	if (item == NULL)
		item = error();
	return Py_BuildValue("{sisNsN}", "PySequence_Check", check,
			"PySequence_Size", size, "PySequence_GetItem(o, 1)", item);
}

static PyMethodDef mm[] = {{"calls", calls, METH_O, ""}, {NULL}};
static struct PyModuleDef md = {PyModuleDef_HEAD_INIT, "seqsub", NULL, -1, mm};
PyMODINIT_FUNC PyInit_seqsub(void)
{
	PyObject *m = PyModule_Create(&md);
	if (m == NULL)
		return NULL;
	PyObject *t = PyType_FromSpec(&spec);
	if (t == NULL || PyModule_AddObject(m, "Base", t) < 0)
	{
		Py_XDECREF(t);
		Py_DECREF(m);
		return NULL;
	}
	return m;
}
