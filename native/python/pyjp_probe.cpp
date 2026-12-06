/*****************************************************************************
	Licensed under the Apache License, Version 2.0 (the "License");
	you may not use this file except in compliance with the License.
	You may obtain a copy of the License at

		http://www.apache.org/licenses/LICENSE-2.0

	Unless required by applicable law or agreed to in writing, software
	distributed under the License is distributed on an "AS IS" BASIS,
	WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
	See the License for the specific language governing permissions and
	limitations under the License.

	See NOTICE file for details.
 *****************************************************************************/
#include "jpype.h"
#include "pyjp.h"
#include "jp_primitive_accessor.h"
#include "jp_gc.h"
#include "jp_proxy.h"
#include <set>
#include <vector>
#include <algorithm>

#ifdef WIN32
#include <Windows.h>
#endif

#ifdef __cplusplus
extern "C" {
#endif

// True if type is a subclass of abc; an ABC can be absent (nullptr).
// A __subclasscheck__ that raises propagates its exception.
static bool isSubclassOf(PyTypeObject *type, PyObject *abc)
{
	if (abc == nullptr)
		return false;
	int ret = PyObject_IsSubclass((PyObject*) type, abc);
	if (ret < 0)
		JP_RAISE_PYTHON();
	return ret != 0;
}

static void interrogate(PyJPModuleState* st, JPPyObject& interfaces, PyTypeObject *type)
{
	bool is_callable = (type->tp_call != nullptr);
	// Every heap type has a tp_as_buffer struct; the slot says whether the
	// type exports a buffer (a class with __buffer__ fills it on 3.12+).
	bool is_buffer = (type->tp_as_buffer != nullptr && type->tp_as_buffer->bf_getbuffer != nullptr);

	bool as_float = (type->tp_as_number != nullptr) && (type->tp_as_number->nb_float != nullptr);
	bool as_int = (type->tp_as_number != nullptr) && (type->tp_as_number->nb_int != nullptr);

	bool as_index = (PyObject_HasAttrString((PyObject*) type, "__index__") != 0);

	// High-speed subclass validations utilizing our pre-cached ABC objects
	bool is_collection = isSubclassOf(type, st->abc_collection);
	bool is_container = isSubclassOf(type, st->abc_container);
	bool is_sequence = isSubclassOf(type, st->abc_sequence);
	bool is_mapping = isSubclassOf(type, st->abc_mapping);
	bool is_set = isSubclassOf(type, st->abc_set);
	bool is_mutable_set = isSubclassOf(type, st->abc_mutable_set);
	bool is_generator = isSubclassOf(type, st->abc_generator);
	bool is_iterable = isSubclassOf(type, st->abc_iterable);
	bool is_iterator = isSubclassOf(type, st->abc_iterator);
	bool is_awaitable = isSubclassOf(type, st->abc_awaitable);
	bool is_coroutine = isSubclassOf(type, st->abc_coroutine);

	bool nb_or = (type->tp_as_number != nullptr) && (type->tp_as_number->nb_or != nullptr);

	JPPyObject cls;

	// We always add PyObject methods
	PyObject *object = PyDict_GetItem(st->concreteDict, (PyObject*) &PyBaseObject_Type); // borrowed
	if (object != nullptr)
		PyList_Append(interfaces.get(), object);

	// PyIter (and PyGenerator, which extends it) does not Java-extend
	// PyIterable, even though every Python iterator/generator structurally
	// satisfies Iterable too (collections.abc.Iterator/Generator both
	// subclass Iterable). Adding both interfaces to the same proxy makes
	// their independently-declared iter()/iterator() methods collide:
	// ProxyType::isBetter() treats them as genuinely unrelated and lets
	// PyIterable's plain default win over PyGenerator's deliberately
	// abstract, native-forcing iter() - whose default body then calls back
	// into iter()/iterator() forever, blowing the native stack (SIGSEGV).
	// Suppress is_iterable whenever
	// is_iterator already holds so the two interfaces are never combined.
	//
	// PyMutableSet DOES Java-extend PyAbstractSet (a real interface
	// subtype, not an independent pair like Iterable/Iterator), so there's
	// no method-collision risk in principle - but suppress is_set whenever
	// is_mutable_set already holds anyway, for the same "keep the matched
	// interface set minimal/most-specific" reason abstract_set doesn't get
	// added redundantly alongside e.g. a concrete set match elsewhere.
	bool flags[16] = {
		is_callable, is_buffer, is_sequence, is_mapping,
		is_iterable && !is_iterator, is_iterator, is_generator, is_coroutine,
		is_awaitable, is_set && !is_mutable_set, is_collection, is_container,
		as_index, (as_int || as_float), (!as_int && !as_float && nb_or),
		is_mutable_set
	};

	for (int i = 0; i < 16; ++i)
	{
		if (flags[i] && st->protocol_pipeline[i] != nullptr)
			PyList_Append(interfaces.get(), st->protocol_pipeline[i]);
	}
}

bool finalizeInterfaces(PyJPModuleState* st, JPPyObject& existing_interfaces, JPPyObject& interfaces)
{
	// Convert the list of interfaces into a tuple
	//   ::call will throw so no need to check isValid
	JPPyObject interfaces_tuple = JPPyObject::call(PyList_AsTuple(interfaces.get()));

	// Perform lookup in cacheInterfacesDict
	PyObject* item = PyDict_GetItem(st->cacheInterfacesDict, interfaces_tuple.get()); // Borrowed reference
	if (item == nullptr)
	{
		// If the tuple does not exist, insert it as both the key and value
		if (PyDict_SetItem(st->cacheInterfacesDict, interfaces_tuple.get(), interfaces_tuple.get()) == -1)
			return false;

		// Wrap the newly inserted item in JPPyObject
		existing_interfaces = JPPyObject::use(interfaces_tuple.get());
	}
	else
	{
		// Wrap the borrowed reference
		existing_interfaces = JPPyObject::use(item);
	}
	return true;
}

bool finalizeMethods(PyJPModuleState* st, JPPyObject& existing_methods, JPPyObject& existing_interfaces)
{
	// First consult the methods cache for the tuple
	PyObject* methods_item = PyDict_GetItem(st->cacheMethodsDict, existing_interfaces.get()); // Borrowed reference
	if (methods_item == nullptr)
	{
		// Create a new dictionary for methods
		JPPyObject new_methods = JPPyObject::call(PyDict_New());

		// The table of an interface overrides those of the interfaces it
		// extends, whatever order they were found in (a concrete match comes
		// before its superinterfaces): apply the extended ones first.
		// Unrelated interfaces keep their order.
		PyObject* it = existing_interfaces.get();
		Py_ssize_t tuple_size = PyTuple_Size(it);
		std::vector<std::pair<int, PyObject*>> ordered;
		for (Py_ssize_t i = 0; i < tuple_size; ++i)
		{
			PyObject* interf = PyTuple_GetItem(it, i); // Borrowed reference
			if (interf == nullptr)
				return false;
			int extended = 0;
			for (Py_ssize_t j = 0; j < tuple_size; ++j)
			{
				PyObject* other = PyTuple_GetItem(it, j); // Borrowed reference
				if (other != interf && PyType_Check(interf) && PyType_Check(other)
						&& PyType_IsSubtype((PyTypeObject*) interf, (PyTypeObject*) other))
					extended++;
			}
			ordered.emplace_back(extended, interf);
		}
		std::stable_sort(ordered.begin(), ordered.end(),
				[](const std::pair<int, PyObject*>& a, const std::pair<int, PyObject*>& b) {
					return a.first < b.first;
				});
		for (const auto& entry : ordered)
		{
			PyObject* interf = entry.second;
			PyObject* methods_item = PyDict_GetItem(st->methodsDict, interf); // Borrowed reference
			if (methods_item != nullptr)
			{
				JPPyObject methods = JPPyObject::use(methods_item);
				if (PyDict_Update(new_methods.get(), methods.get()) == -1)
					return false;
			}
		}

		// Insert the new methods dictionary into cacheMethodsDict
		if (PyDict_SetItem(st->cacheMethodsDict, existing_interfaces.get(), new_methods.get()) == -1)
			return false;

		existing_methods = new_methods;
	}
	else
	{
		// Wrap the borrowed reference
		existing_methods = JPPyObject::use(methods_item);
	}
	return true;
}


// Helper function to recursively crawl the interface tree
void collectInterfacesRecursive(JPClass* currentClass, std::set<JPClass*>& visited, std::vector<JPClass*>& orderedList)
{
	if (currentClass == nullptr)
		return;

	// Fetch the explicit list of interfaces declared directly by this class/interface
	const std::vector<JPClass*>& intf_list = currentClass->getInterfaces();
	
	for (JPClass* intf : intf_list)
	{
		if (visited.find(intf) != visited.end())
			continue;
		if (!intf->isPython())
			continue;
		// Mark it as visited to avoid infinite recursion loops 
		visited.insert(intf);
		
		// Push it to our flat ordered collection list
		orderedList.push_back(intf);
		
		// Recursively collect all parents/extended interfaces of THIS interface
		collectInterfacesRecursive(intf, visited, orderedList);
	}
}

// Returns a new reference and can set exceptions
PyObject* PyJP_probe(PyJPModuleState* st, PyTypeObject *type)
{
	// We would start by checking the cache here.  PyObject_GetItem returns
	// a new reference, which is passed on to the caller.
	// Not JPPyObject::accept, which would clear the error looked at below.
	PyObject *cached = PyObject_GetItem(st->cacheDict, (PyObject*) type);
	if (cached != nullptr)
		return cached;
	// A miss is KeyError.  Anything else is a lazy registration the cache
	// made on the miss failing, reported once (see _LazyCache).
	if (!PyErr_ExceptionMatches(PyExc_KeyError))
		return nullptr;
	PyErr_Clear();

	// Safety check: Ensure our late-binding ready() milestone was reached
	if (st->abc_sequence == nullptr)
	{
		PyErr_SetString(PyExc_RuntimeError,
				"JPype Engine Error: ready() checkpoint was not initialized.");
		return nullptr;
	}

	// So first method is to search for a concrete which isn't object
	PyObject *mro = type->tp_mro;
	Py_ssize_t sz = PyTuple_Size(mro);

	JPPyObject interfaces = JPPyObject::accept(PyList_New(0));
	JPPyObject existing_interfaces;
	JPPyObject existing_methods;

	// 2. SHORT-CIRCUIT MECHANISM: Scan MRO for an exact concrete match
	// Skip the very last element, which is always object
	PyObject *concrete_match = nullptr;
	for (Py_ssize_t i = 0; i < sz - 1; ++i)
	{
		PyObject *mro_class = PyTuple_GetItem(mro, i); // borrowed
		PyObject *found = PyDict_GetItem(st->concreteDict, mro_class); // borrowed

		if (found != nullptr)
		{
			concrete_match = found;
			break;
		}
	}

	if (concrete_match != nullptr)
	{
		JPJavaFrame frame = JPJavaFrame::outer(st->context);
		JPClass* targetClass = PyJPClass_getJPClass((PyObject*) concrete_match);
		if (targetClass == nullptr)
		{
			// If the type mapping data isn't initialized yet, clear error and force fallback
			PyErr_Clear();
			concrete_match = nullptr;
		}
		else
		{
			// 1. Append the concrete base interface behavior we matched in the MRO
			PyList_Append(interfaces.get(), concrete_match);

			// 2. Set up collections to capture the deep dependency graph
			std::set<JPClass*> visitedInterfaces;
			std::vector<JPClass*> deepInterfaceList;

			// 3. Crawl recursively up the tree starting from our matched class context
			collectInterfacesRecursive(targetClass, visitedInterfaces, deepInterfaceList);

			// 4. Safely convert and append all discovered interfaces back into Python space
			for (JPClass* intf : deepInterfaceList)
			{
				PyTypeObject* py_intf = intf->getHost();
				if (py_intf != nullptr)
				{
					PyList_Append(interfaces.get(), (PyObject*) py_intf);
				}
			}
		}
	}

	if (concrete_match == nullptr)
	{
		// Fallback to structural duck-typing analysis
		interrogate(st, interfaces, type);

		// Also pick up a concrete registration for the type's outermost
		// base class (the MRO entry just before object).
		if (sz > 1)
		{
			PyObject *primary = PyTuple_GetItem(mro, sz - 2); // borrowed
			JPPyObject cls = JPPyObject::use(PyDict_GetItem(st->concreteDict, primary));
			if (cls.isValid())
				PyList_Append(interfaces.get(), cls.get());
		}
	}

	// Process pipeline compilation stages safely tracking return results
	if (!finalizeInterfaces(st, existing_interfaces, interfaces))
		return nullptr;

	if (!finalizeMethods(st, existing_methods, existing_interfaces))
		return nullptr;

	// Build the final target tuple package
	JPPyObject result = JPPyObject::call(PyTuple_New(2));
	if (!result.isValid())
		return nullptr;

	PyTuple_SetItem(result.get(), 0, existing_interfaces.keep()); // Reference transferred
	PyTuple_SetItem(result.get(), 1, existing_methods.keep());

	// Cache the resolved blueprint for instantaneous future lookups
	if (PyObject_SetItem(st->cacheDict, (PyObject*) type, result.get()) == -1)
		return nullptr;

	return result.keep();
}


// Returns a new reference and can set exceptions
PyObject* PyJP_pyobject(PyJPModuleState* st, PyTypeObject *target_type, PyObject *object_to_cast)
{
	JPClass* targetClass = PyJPClass_getJPClass((PyObject*) target_type);
	if (targetClass == nullptr)
		return nullptr;

	JPContext* context = st->context;
	if (context == nullptr)
	{
		PyErr_SetString(PyExc_RuntimeError, "JPype module context is not available");
		return nullptr;
	}

	JPJavaFrame frame = JPJavaFrame::outer(context);

	if (object_to_cast == Py_None)
	{
		jvalue v;
		v.l = 0;
		return targetClass->convertToPythonObject(frame, v, true).keep();
	}

	// Probe using the targeted type class to find matching method definitions
	// Not accept(), which would clear the error returned with nullptr.
	PyObject *probed = PyJP_probe(st, Py_TYPE(object_to_cast));
	if (probed == nullptr)
		return nullptr;
	JPPyObject probe_result = JPPyObject::accept(probed);
	if (!probe_result.isValid())
		return nullptr;

	// Extract the resolved Java class and method pointers from the probe tuple
	JPPyObject jcls = JPPyObject::use(PyTuple_GetItem(probe_result.get(), 0));
	JPPyObject meth = JPPyObject::use(PyTuple_GetItem(probe_result.get(), 1));

	bool type_matched = false;
	if (PyTuple_Check(jcls.get()))
	{
		Py_ssize_t size = PyTuple_Size(jcls.get());
		for (Py_ssize_t i = 0; i < size; ++i)
		{
			if (PyTuple_GetItem(jcls.get(), i) == (PyObject*) target_type)
			{
				type_matched = true;
				break;
			}
		}
	}
	else if (jcls.get() == (PyObject*) target_type)
	{
		type_matched = true;
	}

	if (!type_matched)
	{
		const char* source_name = Py_TYPE(object_to_cast)->tp_name;
		const char* target_name = target_type->tp_name;

		PyErr_Format(PyExc_TypeError,
			"Type mismatch on cast: Python object of type '%s' does not satisfy type '%s'.",
			source_name, target_name);
		return nullptr;
	}

	// Pack arguments securely: (object_to_cast, dispatch_meth, target_jcls, convert_flag)
	JPPyObject proxy_args = JPPyObject::accept(
			PyTuple_Pack(4, object_to_cast, meth.get(), jcls.get(), Py_True));
	if (!proxy_args.isValid())
		return nullptr;

	// Create the specialized JPProxy type instance
	JPPyObject proxy_instance = JPPyObject::accept(
			st->PyJPProxy_Type->tp_new(st->PyJPProxy_Type, proxy_args.get(), nullptr));
	if (!proxy_instance.isValid())
		return nullptr;

	JPProxy *proxy = PyJPProxy_getJPProxy(st, proxy_instance.get());
	if (proxy == nullptr)
		return nullptr;

	// Fetch the live JNI local/global reference structure
	jvalue v = proxy->getProxy(frame);

	// Convert using the exact target class type, not a generic context type
	// This takes two JNI round trips (class lookup, then assignability);
	// the backend could do the check in one by taking the target class.
	JPClass* clz = frame.findClassForObject(v.l);
	if (frame.IsAssignableFrom(clz->getJavaClass(frame), targetClass->getJavaClass(frame)) != 1)
	{
		PyErr_SetString(PyExc_TypeError, "Type mismatch on cast");
		return nullptr;
	}

	return targetClass->convertToPythonObject(frame, v, true).keep();
}

#ifdef __cplusplus
}
#endif
