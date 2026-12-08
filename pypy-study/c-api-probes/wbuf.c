#include <Python.h>
static PyObject *w(PyObject *m, PyObject *o){ Py_buffer v; if (PyObject_GetBuffer(o,&v,PyBUF_WRITABLE)<0) return NULL; PyBuffer_Release(&v); Py_RETURN_NONE; }
static PyMethodDef mm[]={{"w",w,METH_O,""},{NULL}};
static struct PyModuleDef md={PyModuleDef_HEAD_INIT,"wbuf",NULL,-1,mm};
PyMODINIT_FUNC PyInit_wbuf(void){return PyModule_Create(&md);}
