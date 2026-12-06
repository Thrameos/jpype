#include <Python.h>
#include <jni.h>
#ifdef WIN32
#include <Windows.h>
#else
#include <dlfcn.h>
#endif
#include "jpype.h"
#include "pyjp.h"
#include "jp_gc.h"
#include <list>
#include <iostream>
#include <sstream>
#include <cwchar>
#include <cstdlib>
#include <climits>

#ifdef __cplusplus
extern "C" {
#endif

// gcvisitproc callback matching CPython's functional signature
//   rc=1 is keep going
static int jpype_eject_visitor(PyObject* obj, void* arg)
{
	(void) arg;
	if (obj == NULL)
		return 1;

	// PyJPValue_finalize already handles every current per-instance-slot
	// shape (a full inline JPValue on a _JClass type object, a plain
	// jvalue on an ordinary wrapped instance, or nothing at all for a
	// JValueFn-reconstructing family) and is a safe no-op on an object
	// with no Java-side state -- calling it directly here, ahead of the
	// interpreter's own GC/dealloc sweep, disconnects the Java-side
	// global ref before Py_EndInterpreter tears down the heap, so this
	// object's normal tp_finalize (if CPython still reaches it) becomes
	// a safe no-op instead of touching a torn-down context.
	PyJPValue_finalize(obj);
	return 1; // Standard Py_VISIT success signal to keep going
}

static void fail(JNIEnv *env, const char* msg)
{
	// This is a low frequency path so we don't need efficiency.
	jclass runtimeException = env->FindClass("java/lang/RuntimeException");
	env->ThrowNew(runtimeException, msg);
}

static void convertException(JNIEnv *env, JPBaseError& ex)
{
	// This is a low frequency path so we don't need efficiency.
	// We can't use ex.toJava(context) unconditionally because this is part
	// of initialization -- there is no JPContext to pass yet this early
	// (this JNI entry point is the one establishing a JPContext for this
	// interpreter in the first place, not consuming an already-attached
	// one).
	jclass runtimeException = env->FindClass("java/lang/RuntimeException");

	// A Java-originated exception carries its own live jthrowable and
	// never needs a context to rethrow it.
	auto* javaError = dynamic_cast<JPJavaError*>(&ex);
	if (javaError != nullptr)
	{
		env->Throw(javaError->getThrowable());
		return;
	}

	// A JPPythonError has already fetched the Python exception off the
	// thread state; put it back so it can be reported.
	ex.restorePythonError();

	// No guarantees that the exception will make it back so print it first
	PyObject *err = PyErr_Occurred();
	if (err != NULL)
	{
		PyErr_Print();
		env->ThrowNew(runtimeException, "Exception in Python");
	} else
	{
		env->ThrowNew(runtimeException, ex.what());
	}
}

// Calls a no-argument method of the Java side of a context, ignoring a
// failure: used while tearing the context down.
static void callContext(JNIEnv *env, jobject javaContext, const char* method)
{
	jclass cls = env->GetObjectClass(javaContext);
	jmethodID mid = env->GetMethodID(cls, method, "()V");
	if (mid != nullptr)
		env->CallVoidMethod(javaContext, mid);
	env->ExceptionClear();
	env->DeleteLocalRef(cls);
}

#if PY_VERSION_HEX>=0x030c0000
// Tear down a subinterpreter whose startup failed after
// Py_NewInterpreterFromConfig() succeeded.  tstate must be the current
// thread state; the calling thread is left detached.  The Java exception describing the failure is set aside while
// the interpreter is finalized (teardown may release Java references) and
// rethrown afterwards.
static void abortSubInterpreter(JNIEnv *env, PyThreadState *tstate, PyThreadState *bound)
{
	jthrowable pending = env->ExceptionOccurred();
	env->ExceptionClear();

	// If the Java side of the context was created, stop what it started
	// (the reference queue thread, the native class wrappers) while the
	// native context still exists, as close() does.  Those calls take the
	// interpreter's GIL themselves.
	jobject javaContext = nullptr;
	PyJPModuleState* st = nullptr;
	PyObject* name = PyUnicode_FromString("_jpype");
	PyObject* module = name != nullptr ? PyImport_GetModule(name) : nullptr;
	Py_XDECREF(name);
	if (module != nullptr && PyModule_Check(module))
	{
		st = reinterpret_cast<PyJPModuleState*>(PyModule_GetState(module));
		if (st != nullptr && st->context != nullptr && st->context->getJavaContext() != nullptr)
			javaContext = env->NewLocalRef(st->context->getJavaContext());
	}
	Py_XDECREF(module);
	PyErr_Clear();

	// Py_EndInterpreter() requires ours to be the last thread state: free
	// those that threads kept during the failed start, as finishSub() does.
	PyEval_SaveThread();
	JPPy_closeKeptThreadStates(st);
	PyEval_RestoreThread(tstate);
	JPPy_freeKeptThreadStates(st);

	if (javaContext != nullptr)
	{
		PyEval_SaveThread();
		callContext(env, javaContext, "detach");
		callContext(env, javaContext, "releaseNativeClasses");
		PyEval_RestoreThread(tstate);
	}

	// Release the context's Java references, as finishSub() does; the
	// context itself is freed with the module by Py_EndInterpreter().
	if (st != nullptr && st->context != nullptr)
	{
		st->is_shutting_down = true;
		PyUnstable_GC_VisitObjects(jpype_eject_visitor, (void*) env);
		st->context->detachJVM();
	}

	Py_EndInterpreter(tstate);
	PyThreadState_Swap(nullptr);
	JPPy_restoreGILStateBinding(bound);
	if (javaContext != nullptr)
	{
		callContext(env, javaContext, "releaseAfterEnd");
		env->DeleteLocalRef(javaContext);
	}
	if (pending != nullptr)
		env->Throw(pending);
	else
		fail(env, "Subinterpreter start failed");
}
#endif

static wchar_t* toWideString(JNIEnv* env, jstring value)
{
	if (value == nullptr)
		return nullptr;

	jboolean isCopy;
	const char* cstr = env->GetStringUTFChars(value, &isCopy);
	if (cstr == nullptr)
		return nullptr;

	int length = env->GetStringUTFLength(value);
	std::string str = transcribe(cstr, length, JPEncodingJavaUTF8(), JPEncodingUTF8());
	env->ReleaseStringUTFChars(value, cstr);
	wchar_t* wide_str = Py_DecodeLocale(str.c_str(), NULL);
	return wide_str;
}

static PyStatus appendStringArray(
	JNIEnv* env,
	jobjectArray array,
	PyWideStringList* target)
{
	PyStatus status = PyStatus_Ok();

	if (array == nullptr)
		return status;

	jsize items = env->GetArrayLength(array);
	for (jsize i = 0; i < items; ++i)
	{
		jstring value = (jstring) env->GetObjectArrayElement(array, i);
		if (value == nullptr)
			continue;

		wchar_t* wide_str = toWideString(env, value);
		env->DeleteLocalRef(value);
		if (wide_str == nullptr)
			return PyStatus_Error("failed to convert Java string");

		// PyWideStringList_Append() stores its own copy.
		status = PyWideStringList_Append(target, wide_str);
		PyMem_RawFree(wide_str);
		if (PyStatus_Exception(status))
			return status;
	}

	return status;
}

static bool assignWideString(
	JNIEnv* env,
	jstring value,
	wchar_t*& target)
{
	if (value == nullptr)
		return true;

	wchar_t* wide_str = toWideString(env, value);
	if (wide_str == nullptr)
		return false;

	target = wide_str;
	return true;
}

// Resolves both paths to a canonical, symlink-free absolute form before
// comparing, so a bind mount, a relative path, or a symlinked venv doesn't
// produce a false-positive mismatch. Falls back to a literal compare if
// either path can't be resolved (e.g. doesn't exist) -- that's still a
// meaningful signal (they clearly aren't "the same file" if one can't even
// be stat'd), not a reason to skip the check.
static bool sameFile(const char* a, const char* b)
{
#ifdef WIN32
	char ra[MAX_PATH];
	char rb[MAX_PATH];
	char* pa = _fullpath(ra, a, MAX_PATH);
	char* pb = _fullpath(rb, b, MAX_PATH);
	if (pa == nullptr || pb == nullptr)
		return std::string(a) == std::string(b);
	return _stricmp(pa, pb) == 0;
#else
	char ra[PATH_MAX];
	char rb[PATH_MAX];
	char* pa = realpath(a, ra);
	char* pb = realpath(b, rb);
	if (pa == nullptr || pb == nullptr)
		return std::string(a) == std::string(b);
	return std::string(pa) == std::string(pb);
#endif
}

JPContext* launch(JNIEnv* env, jobject interpreter, const char* expectedJpypeLib)
{
	JPContext* context;

	// We need the interpreter copy of these resources
	JPPyObject jpype = JPPyObject::accept(PyImport_ImportModule("jpype"));
	JPPyObject jpypep = JPPyObject::accept(PyImport_ImportModule("_jpype"));

	if (!jpypep.isValid())
	{
		fail(env, "_jpype module not found");
		return nullptr;
	}

	// Import the Python side to create the hooks
	if (!jpype.isValid())
	{
		fail(env, "jpype module not found");
		return nullptr;
	}

	// Consistency guard: Java's installNatives() already dlopen'd a
	// specific _jpype.so via System.load() -- the exact file the detective
	// probe resolved (expectedJpypeLib, passed down from
	// Launcher.getJpypeLibrary()). If Python's own `import _jpype` just
	// above landed on a *different* file (e.g. a stray dev-tree copy
	// shadowing the real install on PYTHONPATH/sys.path), this process now
	// has two independently-loaded copies of the same native code, and
	// every pointer-identity check in the C++ layer (starting with
	// PyJPClass_isWrapperMeta's tp_dealloc comparison) silently breaks --
	// surfacing many frames later as a baffling "Missing Java slot" crash
	// on the very first class constructed, with no hint of the real cause.
	// Catch it here instead, immediately and by name.
	if (expectedJpypeLib != nullptr)
	{
		JPPyObject fileAttr = JPPyObject::accept(PyObject_GetAttrString(jpypep.get(), "__file__"));
		const char* actualPath = fileAttr.isValid() ? PyUnicode_AsUTF8(fileAttr.get()) : nullptr;
		if (actualPath != nullptr && !sameFile(actualPath, expectedJpypeLib))
		{
			std::stringstream ss;
			ss << "_jpype loaded from two different files in the same process: "
				<< "Java's System.load() loaded '" << expectedJpypeLib << "', but "
				<< "Python's own `import _jpype` resolved to '" << actualPath << "'. "
				<< "This leaves two independent copies of the native module loaded "
				<< "at once and corrupts interpreter state. This almost always means "
				<< "a stray _jpype.so/_jpyne.so is shadowing the real install on "
				<< "PYTHONPATH/sys.path -- remove it.";
			fail(env, ss.str().c_str());
			return nullptr;
		}
	}

	// The interpreter specific context will contain our fresh JPContext
	PyJPModuleState* st = reinterpret_cast<PyJPModuleState*>(PyModule_GetState(jpypep.get()));

	// Then attach the private module to the JVM
	context = st->context;

	// JContext needs a back reference to the starting interpreter
	context->m_Interpreter = env->NewGlobalRef(interpreter);

	// It needs to be told Java is already running
	context->attachJVM(env);
	JPJavaFrame frame = JPJavaFrame::external(env, context);

	// CRITICAL: Load resources from _jpype module BEFORE calling initializeResources
	// At this point, jpype._core has created empty placeholder dicts: _jpype._concrete, _protocol, _methods
	// This loads references to those (empty) dicts into the C module state
	PyJPModule_loadResources(jpypep.get(), st);

	// Now that PyJPModule_loadResources() has populated st->gc_callbacks and
	// st->collect, JPGarbageCollection::init can safely register its Python
	// gc hook. This runs once per interpreter (launch() is the single entry
	// point for both the main interpreter and every subinterpreter), so main
	// and each subinterpreter each get their own correctly-hooked instance.
	context->m_GC->init(frame);

	// Initialize the resources in the jpype module
	// This calls _jbridge.initialize() which POPULATES the _concrete, _protocol, _methods dicts
	// Since C module holds references to the same dict objects, it sees the populated entries
	JPPyObject obj = JPPyObject::call(PyObject_GetAttrString(jpype.get(), "_core"));
	JPPyObject obj2 = JPPyObject::call(PyObject_GetAttrString(obj.get(), "initializeResources"));
	JPPyObject obj3 = JPPyObject::call(PyTuple_New(0));
	JPPyObject out = JPPyObject::call(PyObject_Call(obj2.get(), obj3.get(), NULL));

	return context;
}

/* Arguments we need to push in.
 * 
 * A list of module_search_paths so this can be used of limited/embedded deployments.
 * A list of command line arguments so we can execute command line functionality.
 */
JNIEXPORT jobject JNICALL Java_org_jpype_internal_NativeLauncherControl_startMain
(JNIEnv *env, jclass cls, jobjectArray modulePath, jobjectArray args,
	jstring name, jstring home, jstring executable,
	jboolean isolated, jboolean faulthandler, jboolean quiet, jboolean verbose,
	jboolean site_import, jboolean user_site, jboolean bytecode, jobject interpreter,
	jstring expectedJpypeLibrary)
{
	PyStatus status;
	PyConfig config;

	PyGILState_STATE gstate;

	try
	{
		// 1. Basic Init
		if (isolated)
			PyConfig_InitIsolatedConfig(&config);
		else
			PyConfig_InitPythonConfig(&config);

		// 2. Set Booleans
		// The JVM owns SIGINT and SIGTERM; Python's own SIGINT handler would
		// replace the JVM's, so Ctrl-C no longer stopped the JVM.
		config.install_signal_handlers = 0;
		config.faulthandler = faulthandler;
		config.quiet = quiet;
		config.site_import = site_import;
		config.user_site_directory = user_site;
		config.write_bytecode = bytecode;
		config.verbose = verbose;

		// 3. Set Path Inputs (Critical to do BEFORE PyConfig_Read)
		if (!assignWideString(env, name, config.program_name)) goto error_config;
		if (!assignWideString(env, home, config.home)) goto error_config;
		if (!assignWideString(env, executable, config.executable)) goto error_config;
		// prefix/exec_prefix are not accepted as parameters here - Python
		// calculates them itself from 'home'.

		// 4. THE READ: This calculates the default sys.path
		status = PyConfig_Read(&config);
		if (PyStatus_Exception(status)) goto error_config;

		// 5. THE APPEND: Add Java paths to the calculated system paths
		if (modulePath != nullptr)
		{
			// We must set this to 1 to tell Python "I have modified the paths, 
			// don't try to recalculate them during initialization."
			config.module_search_paths_set = 1;
			
			status = appendStringArray(env, modulePath, &config.module_search_paths);
			if (PyStatus_Exception(status)) goto error_config;
		}

		// 6. Set Argv
		if (args != nullptr)
		{
			config.parse_argv = 1;
			status = appendStringArray(env, args, &config.argv);
			if (PyStatus_Exception(status)) goto error_config;
		}

		// 7. Launch
		status = Py_InitializeFromConfig(&config);
		if (PyStatus_Exception(status))
		{
			fprintf(stderr, "Py_InitializeFromConfig failed\n");
			fprintf(stderr, "  func: %s\n", status.func ? status.func : "<null>");
			fprintf(stderr, "  err_msg: %s\n", status.err_msg ? status.err_msg : "<null>");
			fprintf(stderr, "  exitcode: %d\n", status.exitcode);
			goto error_config;
		}

		goto success_config;

error_config:
		PyConfig_Clear(&config);
		fail(env, "configuration failed");
		return nullptr;

success_config:

		PyConfig_Clear(&config);
#if  PY_VERSION_HEX<0x030a0000
		PyEval_InitThreads();
#endif
		gstate = PyGILState_Ensure();

		// Module paths are already in sys.path via config.module_search_paths
		// (step 5 above, before Py_InitializeFromConfig), which
		// Py_InitializeFromConfig applies to sys.path during initialization.
		// Copied out so the JNI string is released even if launch() throws.
		std::string expectedLib;
		if (expectedJpypeLibrary != nullptr)
		{
			const char* cstr = env->GetStringUTFChars(expectedJpypeLibrary, nullptr);
			if (cstr == nullptr)
			{
				// OutOfMemoryError is pending in Java.
				PyEval_SaveThread();
				return nullptr;
			}
			expectedLib = cstr;
			env->ReleaseStringUTFChars(expectedJpypeLibrary, cstr);
		}
		JPContext* context = launch(env, interpreter,
				expectedJpypeLibrary == nullptr ? nullptr : expectedLib.c_str());
		if (context == nullptr)
		{
			// launch() already raised a Java exception (fail()/convertException)
			// on every failure path - just unwind without touching a null
			// context, matching startSubInterpreter's identical check below.
			PyEval_SaveThread();
			return nullptr;
		}
		// Py_InitializeFromConfig() leaves the calling thread already holding
		// the GIL, so the PyGILState_Ensure() above found it already locked
		// and returned PyGILState_LOCKED. Per the GILState API contract,
		// PyGILState_Release(PyGILState_LOCKED) is a deliberate no-op - it
		// restores "prior state," and prior state was locked - so it can
		// never undo the implicit hold from initialization. We must instead
		// explicitly drop the GIL with PyEval_SaveThread() so control
		// actually returns to Java without holding it; otherwise this thread
		// holds the GIL forever and any other thread's first
		// PyGILState_Ensure() blocks indefinitely.
		(void) gstate;
		PyEval_SaveThread();
		return context->getJavaContext();

	} catch (JPBaseError& ex)
	{
		// Reachable only after the PyGILState_Ensure() above succeeded (every
		// earlier failure path uses `goto error_config`/returns directly, not
		// a throw) - so the GIL is always held here. convertException() needs
		// the GIL to inspect the Python exception state, so release it only
		// *after* that call, not before (releasing first crashes inside
		// PyErr_Occurred()). Same leak hazard as the
		// success path above: without this, this thread holds the GIL
		// forever and a later shutdown call on another thread deadlocks.
		convertException(env, ex);
		PyEval_SaveThread();
	}	catch (...)
	{
		fail(env, "C++ exception during start");
		PyEval_SaveThread();
	}
	return nullptr;
}

JNIEXPORT jobject JNICALL Java_org_jpype_internal_NativeLauncherControl_startSubInterpreter
(JNIEnv *env, jclass cls, jobject interpreter,
 jboolean useMainObmalloc, jboolean allowFork, jboolean allowExec,
 jboolean allowThreads, jboolean allowDaemonThreads,
 jboolean checkMultiInterpExtensions, jboolean ownGil)
{
#if PY_VERSION_HEX<0x030c0000
	fail(env, "Subinterpreters not supported");
	return nullptr;
#else

	PyThreadState *tstate = NULL;
	// Creating the subinterpreter binds its thread state to this thread for
	// PyGILState; put back the one that was bound before.
	PyThreadState *bound = PyGILState_GetThisThreadState();
	try
	{
		// CPython's Python/pylifecycle.c's init_interp_settings() enforces
		// exactly one hard cross-field rule: use_main_obmalloc=0 requires
		// check_multi_interp_extensions=1 ("per-interpreter obmalloc does
		// not support single-phase init extension modules" - single-phase
		// modules leak state via PyModuleDef.m_base.m_copy). jpype's
		// SubInterpreterBuilder (org.jpype) validates that same rule
		// Java-side before this call is ever reached, so a violation here
		// would indicate a bug in that validation, not a legitimate caller
		// path. check_multi_interp_extensions=1 additionally requires every
		// extension module the subinterpreter imports (including _jpype
		// itself) to declare multi-phase-init support, so this is
		// reachable for real use now, not just legacy shared-GIL/
		// shared-obmalloc configs.
		PyInterpreterConfig config = {
			.use_main_obmalloc = useMainObmalloc,
			.allow_fork = allowFork,
			.allow_exec = allowExec,
			.allow_threads = allowThreads,
			.allow_daemon_threads = allowDaemonThreads,
			.check_multi_interp_extensions = checkMultiInterpExtensions,
			.gil = ownGil ? PyInterpreterConfig_OWN_GIL : PyInterpreterConfig_DEFAULT_GIL
		};

		// Create the subinterpreter
		PyStatus status = Py_NewInterpreterFromConfig(&tstate, &config);
		if (PyStatus_Exception(status)) {
			std::string msg = "Failed to create subinterpreter";
			if (status.err_msg != nullptr)
			{
				msg += ": ";
				msg += status.err_msg;
			}
			// The failed interpreter's thread state was bound and deleted.
			JPPy_restoreGILStateBinding(bound);
			fail(env, msg.c_str());
			return 0;
		}

		// A subinterpreter re-imports _jpype into its own sys.modules by
		// design (per-interpreter GIL support - see PyJPClass_isWrapperMeta's
		// comment), but always from the one file already `dlopen`'d for the
		// main interpreter -- there's no separate System.load() here to
		// diverge from, so the two-different-files guard in launch() doesn't
		// apply and there's no expected path to pass.
		JPContext* context = launch(env, interpreter, nullptr);
		// launch() already raised a Java exception (fail()/convertException) on
		// any failure path - don't dereference a null context here.
		if (context == nullptr)
		{
			abortSubInterpreter(env, tstate, bound);
			return nullptr;
		}
		// Remember the interpreter's original thread state so finishSub() can
		// reattach to it later instead of creating an orphan-causing second one.
		context->modulestate->root_tstate = tstate;
		// Next, we need to release the state so we can return to Java.
		jobject javaContext = context->getJavaContext();
		PyThreadState_Swap(nullptr);
		JPPy_restoreGILStateBinding(bound);
		return javaContext;
	}
	catch (JPBaseError& ex)
	{
		// Only launch() throws, so the new subinterpreter is current and
		// holds its GIL; report the error, then dispose of the interpreter.
		convertException(env, ex);
	}
	catch (...)
	{
		fail(env, "C++ exception during subinterpreter start");
	}
	// Outside the handlers: ending the interpreter frees the context that
	// a caught JPJavaError releases its reference through.
	if (tstate != NULL)
		abortSubInterpreter(env, tstate, bound);
	return nullptr;
#endif
}


JNIEXPORT void JNICALL Java_org_jpype_internal_NativeLauncherControl_interactive
(JNIEnv *env, jclass cls, jlong ctx)
{
	auto* context = (JPContext*) ctx;
	try
	{
		JPPyCallAcquire callback(context->modulestate);
		if (!callback.acquired())
		{
			fail(env, "Python interpreter is shutting down");
			return;
		}
		PyRun_InteractiveLoop(stdin, "<stdin>");
	} catch (JPBaseError& ex)
	{
		convertException(env, ex);
	}	catch (...)
	{
		fail(env, "C++ exception during interactive");
	}
}

extern "C" PyThreadState* _PyThreadState_GetCurrent(void);

#if PY_VERSION_HEX<0x030d0000
// Before Python 3.13, threading._shutdown() (run by Py_Finalize() and
// Py_EndInterpreter()) waits for the thread that imported threading in that
// interpreter - normally the one that started it - to end, unless it is the
// thread finalizing.  close() may run on another thread while that one is
// still alive in Java, so finalizing waited forever.  Python 3.13 marks the
// main thread done whichever thread finalizes; do the same by releasing its
// lock, which _shutdown() would otherwise wait on.  Releases older than
// 3.9.8 and 3.10.1 have no such check: their _shutdown() releases the lock
// itself and fails if it is already released, so it is left alone there.
static void releaseThreadingMainThread()
{
	static const char* code =
			"import sys\n"
			"t = sys.modules.get('threading')\n"
			"if (t is not None and t.get_ident() != t.main_thread().ident\n"
			"        and 'get_ident' in t._shutdown.__code__.co_names):\n"
			"    lock = getattr(t.main_thread(), '_tstate_lock', None)\n"
			"    if lock is not None and lock.locked():\n"
			"        lock.release()\n";
	PyObject* globals = PyDict_New();
	if (globals == nullptr
			|| PyDict_SetItemString(globals, "__builtins__", PyEval_GetBuiltins()) < 0)
	{
		PyErr_WriteUnraisable(nullptr);
		Py_XDECREF(globals);
		return;
	}
	PyObject* result = PyRun_String(code, Py_file_input, globals, globals);
	if (result == nullptr)
		PyErr_WriteUnraisable(nullptr);
	Py_XDECREF(result);
	Py_DECREF(globals);
}
#endif

// The first things ending an interpreter does, done while Java is still
// attached: wait for its non-daemon threads, then run its atexit
// functions.  Python code in either may use Java, as it may when Python
// hosts the JVM; ending the interpreter then finds both done.  No Java
// class may be created after, so the native class wrappers are released
// here.  The calling thread is attached to the interpreter.
static void runPythonExit(JNIEnv *env, JPContext *context)
{
#if PY_VERSION_HEX<0x030d0000
	releaseThreadingMainThread();
#endif
	// threading._shutdown() itself is left to the interpreter's end: in a
	// subinterpreter a second call fails on the thread that started it.
	// This does what it does first: run threading's own exit hooks (which
	// tell executor workers to stop), then wait for the non-daemon threads
	// other than this one and the main thread.
	static const char* code =
			"import sys, atexit\n"
			"t = sys.modules.get('threading')\n"
			"if t is not None:\n"
			"    hooks = getattr(t, '_threading_atexits', None)\n"
			"    if hooks:\n"
			"        for hook in reversed(hooks):\n"
			"            hook()\n"
			"        hooks.clear()\n"
			"    me = t.current_thread()\n"
			"    main = t.main_thread()\n"
			"    while True:\n"
			"        rest = [x for x in t.enumerate() if x is not me and x is not main and not x.daemon]\n"
			"        if not rest:\n"
			"            break\n"
			"        for x in rest:\n"
			"            x.join()\n"
			"atexit._run_exitfuncs()\n";
	PyObject* globals = PyDict_New();
	if (globals != nullptr
			&& PyDict_SetItemString(globals, "__builtins__", PyEval_GetBuiltins()) == 0)
	{
		PyObject* result = PyRun_String(code, Py_file_input, globals, globals);
		if (result == nullptr)
			PyErr_WriteUnraisable(nullptr);
		Py_XDECREF(result);
	} else
		PyErr_WriteUnraisable(nullptr);
	Py_XDECREF(globals);

	jobject javaContext = context->getJavaContext();
	if (javaContext != nullptr)
	{
		PyThreadState* ts = PyEval_SaveThread();
		callContext(env, javaContext, "releaseNativeClasses");
		PyEval_RestoreThread(ts);
	}
}

JNIEXPORT void JNICALL Java_org_jpype_internal_NativeLauncherControl_finishSub
(JNIEnv *env, jclass cls, jlong ctx)
{
#if PY_VERSION_HEX<0x030c0000
	fail(env, "Subinterpreters not supported");
#else
	JPContext* context = (JPContext*) ctx;
	PyJPModuleState* st = context->modulestate;

	// Py_EndInterpreter requires the calling thread to be attached to the
	// target interpreter via the *current* thread state, AND requires that
	// state to be the interpreter's only remaining thread state. The calling
	// Java thread is usually attached to nothing at all (the common case,
	// since startSubInterpreter() released the GIL before returning to
	// Java), but it may already be attached to this exact subinterpreter
	// (e.g. a callback thread that never left it). Handle both: only
	// reattach (and remember what to restore afterward) if we aren't already
	// attached to the right interpreter - and reattach to the interpreter's
	// own root_tstate (the one Py_NewInterpreterFromConfig originally
	// returned), not a freshly created one, since a fresh one would leave
	// root_tstate as an orphaned second thread state and make
	// Py_EndInterpreter fail with "not the last thread".
	PyThreadState *current = _PyThreadState_GetCurrent();
	PyThreadState *restoreTo = nullptr;
	PyThreadState *tstate;
	// Attaching root_tstate below binds it to this thread for PyGILState;
	// put back the one that was bound before, unless it is one of the
	// interpreter's own, which end with it.
	PyThreadState *bound = PyGILState_GetThisThreadState();
	if (bound != nullptr && bound->interp == st->interp_state)
		bound = nullptr;
	// Threads that kept a thread state of this interpreter leave it to us
	// from now on.  Without the GIL: a thread freeing one at its exit needs it.
	if (current != nullptr)
	{
		PyThreadState* saved = PyEval_SaveThread();
		JPPy_closeKeptThreadStates(st);
		PyEval_RestoreThread(saved);
	}
	else
		JPPy_closeKeptThreadStates(st);
	if (current != nullptr && current->interp == st->interp_state)
	{
		tstate = current;
	}
	else
	{
		tstate = st->root_tstate;
		restoreTo = PyThreadState_Swap(tstate);
	}

	try
	{
		runPythonExit(env, context);

		// Py_EndInterpreter() requires ours to be the last thread state.
		// Before Java detaches: they may hold Java objects.
		JPPy_freeKeptThreadStates(st);

		// Mark interpreter as shutting down - prevents JPPyCallAcquire from trying to acquire GIL
		st->is_shutting_down = true;

		// Boot all resources held by Python objects
		PyUnstable_GC_VisitObjects(jpype_eject_visitor, (void*)env);

		// Boot all class references
		context->detachJVM();

		// Note: Py_EndInterpreter will automatically clear modules
		// initialized in this interpreter (including _jpype)
		Py_EndInterpreter(tstate);

		// Restore whatever the calling thread was attached to before (often
		// nullptr, since Java threads don't otherwise hold a thread state).
		PyThreadState_Swap(restoreTo);
		if (restoreTo == nullptr)
			JPPy_restoreGILStateBinding(bound);
	}
	catch (...)
	{
		// Only the detach throws, before Py_EndInterpreter: if this call
		// attached the thread, detach it so it doesn't keep the GIL.
		fail(env, "Error during subinterpreter shutdown");
		if (tstate != current)
		{
			PyThreadState_Swap(restoreTo);
			if (restoreTo == nullptr)
				JPPy_restoreGILStateBinding(bound);
		}
	}
#endif
}


JNIEXPORT void JNICALL Java_org_jpype_internal_NativeLauncherControl_finishMain
(JNIEnv *env, jclass cls, jlong ctx)
{
	JPContext* context = (JPContext*) ctx;
	// Before taking the GIL, which a thread freeing one at its exit needs:
	// Py_Finalize() frees the thread states Java threads kept.
	JPPy_closeKeptThreadStates(context->modulestate);
	PyGILState_STATE gstate = PyGILState_Ensure();
	try
	{
		runPythonExit(env, context);
		// Mark interpreter as shutting down - prevents JPPyCallAcquire from trying to acquire GIL
		context->modulestate->is_shutting_down = true;
		context->detachJVM();
	} catch (JPBaseError& ex)
	{
		// convertException needs the GIL; release it after, so a failed
		// close doesn't leave this thread holding it.
		convertException(env, ex);
		PyGILState_Release(gstate);
		return;
	}	catch (...)
	{
		fail(env, "C++ exception during finish");
		PyGILState_Release(gstate);
		return;
	}
	Py_Finalize();
}

// Whether this module was built for a free-threaded Python.
JNIEXPORT jboolean JNICALL Java_org_jpype_internal_NativeLauncherControl_isFreeThreaded
(JNIEnv *env, jclass cls)
{
#ifdef Py_GIL_DISABLED
	return JNI_TRUE;
#else
	return JNI_FALSE;
#endif
}

// Whether the calling thread is running Python code in the context's
// interpreter: a thread Python started, or Python code that called Java on
// this thread.  Closing that interpreter from it would wait for itself.
// The context's interpreter, taken while the context is alive: a close
// running on another thread may free the context before isRunningPython
// is asked, which then only compares the address.
JNIEXPORT jlong JNICALL Java_org_jpype_internal_NativeLauncherControl_interpreterAddress
(JNIEnv *env, jclass cls, jlong ctx)
{
	auto* context = (JPContext*) ctx;
	if (context == nullptr || context->modulestate == nullptr)
		return 0;
	return (jlong) context->modulestate->interp_state;
}

JNIEXPORT jboolean JNICALL Java_org_jpype_internal_NativeLauncherControl_isRunningPython
(JNIEnv *env, jclass cls, jlong interpAddress)
{
	if (interpAddress == 0)
		return JNI_FALSE;
#if PY_VERSION_HEX>=0x030c0000
	auto* interp = (PyInterpreterState*) interpAddress;
	PyThreadState* current = _PyThreadState_GetCurrent();
#else
	PyInterpreterState* interp = PyInterpreterState_Main();
	PyThreadState* current = _PyThreadState_UncheckedGet();
#endif
	if (current != nullptr)
		return (current->interp == interp && PyEval_GetFrame() != nullptr) ? JNI_TRUE : JNI_FALSE;
	// Python code calling Java released the GIL, leaving this thread's own
	// thread state bound but detached; attach it to look at its frames.
	PyThreadState* bound = PyGILState_GetThisThreadState();
	if (bound == nullptr || bound->interp != interp)
		return JNI_FALSE;
#if PY_VERSION_HEX>=0x030d0000
	if (Py_IsFinalizing())
#else
	if (_Py_IsFinalizing())
#endif
		return JNI_FALSE;
	PyEval_RestoreThread(bound);
	bool running = PyEval_GetFrame() != nullptr;
	PyEval_SaveThread();
	return running ? JNI_TRUE : JNI_FALSE;
}

// Reports whether the calling thread currently holds the GIL. Callable from
// Java at any point (does not require the GIL itself) so leaked or
// double-released holds on undiscovered code paths can be asserted against
// from a point where Java is guaranteed to already have control back.
JNIEXPORT jboolean JNICALL Java_org_jpype_internal_NativeLauncherControl_isGilHeld
(JNIEnv *env, jclass cls)
{
#if PY_VERSION_HEX>=0x030c0000
	// PyGILState_Check() only reflects PyGILState_Ensure()/Release() calls -
	// its TLS bookkeeping (autoTSSkey) is never touched by the manual
	// PyThreadState_Swap()-based attach/detach that JPPyCallAcquire and
	// startSubInterpreter()/finishSub() use for subinterpreters (see
	// jp_pythontypes.cpp, jp_bridge.cpp). On a thread that has ever called
	// PyGILState_Ensure() for the *main* interpreter (e.g. the JVM thread
	// that called MainInterpreter.start()) and later merely swaps in and
	// back out of a subinterpreter's raw thread state, PyGILState_Check()
	// keeps reporting the stale main-interpreter "locked" state even after
	// the subinterpreter swap has correctly detached - a false positive,
	// not a real leak (proven directly by
	// SubInterpreterNGTest#testConcurrentThreadDoesNotBlockAfterSubEval: a
	// second thread's independent GIL acquisition never blocks on it).
	//
	// _PyThreadState_GetCurrent() instead reports genuine attach state for
	// *any* attach mechanism (PyGILState_Ensure included - it also ends up
	// setting the current thread state), so it is the correct check for
	// both the main-interpreter and subinterpreter code paths. (Declared
	// extern "C" above, near finishSub().)
	return (_PyThreadState_GetCurrent() != nullptr) ? JNI_TRUE : JNI_FALSE;
#else
	// Pre-3.12: no subinterpreter support, no manual thread-state swapping -
	// PyGILState_Check() is the documented, reliable check.
	return PyGILState_Check() ? JNI_TRUE : JNI_FALSE;
#endif
}

#ifdef __cplusplus
}
#endif
