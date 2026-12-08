/* A type exporting a read-only strided buffer: every second int of six. */
#include <Python.h>

typedef struct
{
	PyObject_HEAD
	int data[6];
	Py_ssize_t shape[1];
	Py_ssize_t strides[1];
} Strided;

static int getbuffer(PyObject *self, Py_buffer *view, int flags)
{
	Strided *s = (Strided*) self;
	if ((flags & PyBUF_STRIDES) != PyBUF_STRIDES)
	{
		PyErr_SetString(PyExc_BufferError, "strided buffer");
		return -1;
	}
	s->shape[0] = 3;
	s->strides[0] = 2 * sizeof(int);
	view->buf = s->data;
	view->obj = Py_NewRef(self);
	view->len = 3 * sizeof(int);
	view->itemsize = sizeof(int);
	view->readonly = 1;
	view->ndim = 1;
	view->format = (flags & PyBUF_FORMAT) ? "i" : NULL;
	view->shape = s->shape;
	view->strides = s->strides;
	view->suboffsets = NULL;
	view->internal = NULL;
	return 0;
}

static PyObject *make(PyTypeObject *type, PyObject *args, PyObject *kw)
{
	Strided *s = (Strided*) type->tp_alloc(type, 0);
	if (s != NULL)
		for (int i = 0; i < 6; i++)
			s->data[i] = i;
	return (PyObject*) s;
}

static PyType_Slot slots[] = {
	{Py_tp_new, (void*) make},
	{Py_bf_getbuffer, (void*) getbuffer},
	{0}};
static PyType_Spec spec = {"strided.Strided", sizeof(Strided), 0, Py_TPFLAGS_DEFAULT, slots};

static struct PyModuleDef md = {PyModuleDef_HEAD_INIT, "strided", NULL, -1, NULL};
PyMODINIT_FUNC PyInit_strided(void)
{
	PyObject *m = PyModule_Create(&md);
	if (m == NULL)
		return NULL;
	PyObject *t = PyType_FromSpec(&spec);
	if (t == NULL || PyModule_AddObject(m, "Strided", t) < 0)
	{
		Py_XDECREF(t);
		Py_DECREF(m);
		return NULL;
	}
	return m;
}
