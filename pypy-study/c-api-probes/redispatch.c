/* Heap types whose C slots call the base type's slot function directly, as
 * JPype's int, float, str and object subclasses do. */
#include <Python.h>

static PyObject *int_repr(PyObject *self) { return PyLong_Type.tp_repr(self); }
static PyObject *int_str(PyObject *self) { return PyLong_Type.tp_str(self); }
static Py_hash_t int_hash(PyObject *self) { return PyLong_Type.tp_hash(self); }
static PyObject *int_int(PyObject *self) { return PyLong_Type.tp_as_number->nb_int(self); }
static PyObject *int_index(PyObject *self) { return PyLong_Type.tp_as_number->nb_index(self); }
static PyObject *float_repr(PyObject *self) { return PyFloat_Type.tp_repr(self); }
static PyObject *str_repr(PyObject *self) { return PyUnicode_Type.tp_repr(self); }
static PyObject *obj_getattro(PyObject *self, PyObject *name)
{
	return PyBaseObject_Type.tp_getattro(self, name);
}

static PyType_Slot intSlots[] = {
	{Py_tp_repr, (void*) int_repr},
	{Py_tp_str, (void*) int_str},
	{Py_tp_hash, (void*) int_hash},
	{Py_nb_int, (void*) int_int},
	{Py_nb_index, (void*) int_index},
	{0}};
static PyType_Spec intSpec = {"redispatch.Int", 0, 0,
	Py_TPFLAGS_DEFAULT | Py_TPFLAGS_BASETYPE, intSlots};

static PyType_Slot floatSlots[] = {{Py_tp_repr, (void*) float_repr}, {0}};
static PyType_Spec floatSpec = {"redispatch.Float", 0, 0,
	Py_TPFLAGS_DEFAULT | Py_TPFLAGS_BASETYPE, floatSlots};

static PyType_Slot strSlots[] = {{Py_tp_repr, (void*) str_repr}, {0}};
static PyType_Spec strSpec = {"redispatch.Str", 0, 0,
	Py_TPFLAGS_DEFAULT | Py_TPFLAGS_BASETYPE, strSlots};

static PyType_Slot objSlots[] = {{Py_tp_getattro, (void*) obj_getattro}, {0}};
static PyType_Spec objSpec = {"redispatch.Obj", sizeof(PyObject), 0,
	Py_TPFLAGS_DEFAULT | Py_TPFLAGS_BASETYPE, objSlots};

static int add(PyObject *m, const char *name, PyType_Spec *spec, PyTypeObject *base)
{
	PyObject *bases = PyTuple_Pack(1, (PyObject*) base);
	if (bases == NULL)
		return -1;
	PyObject *t = PyType_FromSpecWithBases(spec, bases);
	Py_DECREF(bases);
	if (t == NULL)
		return -1;
	return PyModule_AddObject(m, name, t);
}

static struct PyModuleDef md = {PyModuleDef_HEAD_INIT, "redispatch", NULL, -1, NULL};
PyMODINIT_FUNC PyInit_redispatch(void)
{
	PyObject *m = PyModule_Create(&md);
	if (m == NULL)
		return NULL;
	if (add(m, "Int", &intSpec, &PyLong_Type) < 0
			|| add(m, "Float", &floatSpec, &PyFloat_Type) < 0
			|| add(m, "Str", &strSpec, &PyUnicode_Type) < 0
			|| add(m, "Obj", &objSpec, &PyBaseObject_Type) < 0)
	{
		Py_DECREF(m);
		return NULL;
	}
	return m;
}
