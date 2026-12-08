#include <Python.h>
#include <structmember.h>
/* A metatype that extends type with C fields, like JPype's _JClass. */
typedef struct { PyHeapTypeObject ht; void *payload; PyObject *companion; } MetaObject;

static PyObject *Meta_payload(PyObject *self, PyObject *noargs)
{ return PyLong_FromVoidPtr(((MetaObject*) self)->payload); }
static PyObject *Meta_setpayload(PyObject *self, PyObject *arg)
{ ((MetaObject*) self)->payload = PyLong_AsVoidPtr(arg); Py_RETURN_NONE; }
static PyMethodDef metaMethods[] = {
	{"payload", Meta_payload, METH_NOARGS, ""},
	{"setpayload", Meta_setpayload, METH_O, ""},
	{NULL}};
/* Like JPype's PyJPClass_getattro: a C getattro on the metatype. */
static getattrofunc type_getattro;
static PyObject *Meta_getattro(PyObject *self, PyObject *name)
{ return type_getattro(self, name); }
static PyType_Slot metaSlots[] = {{Py_tp_methods, metaMethods}, {Py_tp_getattro, Meta_getattro}, {0, NULL}};
static PyType_Spec metaSpec = {"meta.Meta", sizeof(MetaObject), 0,
	Py_TPFLAGS_DEFAULT | Py_TPFLAGS_BASETYPE, metaSlots};
static PyObject *Meta;

/* Path A: create a class by calling the metatype, as Python would. */
static PyObject *make_by_call(PyObject *mod, PyObject *args)
{ return PyObject_Call(Meta, args, NULL); }

/* Path B: JPype's pre-3.12 path, allocate from the metatype and fill fields. */
static PyObject *make_by_hand(PyObject *mod, PyObject *name)
{
	PyTypeObject *type = (PyTypeObject*) ((PyTypeObject*) Meta)->tp_alloc((PyTypeObject*) Meta, 0);
	if (!type) return NULL;
	PyHeapTypeObject *heap = (PyHeapTypeObject*) type;
	type->tp_flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_BASETYPE | Py_TPFLAGS_HEAPTYPE;
	type->tp_name = PyUnicode_AsUTF8(name);
	heap->ht_qualname = name; Py_INCREF(name);
	heap->ht_name = name; Py_INCREF(name);
	type->tp_bases = PyTuple_Pack(1, (PyObject*) &PyBaseObject_Type);
	type->tp_base = &PyBaseObject_Type; Py_INCREF(type->tp_base);
	type->tp_as_async = &heap->as_async; type->tp_as_buffer = &heap->as_buffer;
	type->tp_as_mapping = &heap->as_mapping; type->tp_as_number = &heap->as_number;
	type->tp_as_sequence = &heap->as_sequence;
	type->tp_basicsize = PyBaseObject_Type.tp_basicsize + sizeof(void*);
	type->tp_alloc = PyType_GenericAlloc;
	if (PyType_Ready(type) < 0) return NULL;
	return (PyObject*) type;
}
static PyMethodDef modMethods[] = {
	{"make_by_call", make_by_call, METH_VARARGS, ""},
	{"make_by_hand", make_by_hand, METH_O, ""},
	{NULL}};
static struct PyModuleDef moddef = {PyModuleDef_HEAD_INIT, "meta", NULL, -1, modMethods};
PyMODINIT_FUNC PyInit_meta(void)
{
	PyObject *m = PyModule_Create(&moddef);
	type_getattro = PyType_Type.tp_getattro;
	PyObject *bases = PyTuple_Pack(1, (PyObject*) &PyType_Type);
	Meta = PyType_FromSpecWithBases(&metaSpec, bases);
	Py_DECREF(bases);
	if (!Meta) return NULL;
	Py_INCREF(Meta); PyModule_AddObject(m, "Meta", Meta);
	return m;
}
