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
#include <jni.h>
#include <Python.h>
#include "jpype.h"
#include "jp_classloader.h"
#include "jp_reference_queue.h"
#include "jp_gc.h"
#include "pyjp.h"

extern "C"
{

static void releasePython(void* host)
{
	Py_XDECREF((PyObject*) host);
}

/*
 * Class:     org_jpype_ref_JPypeReferenceQueue
 * Method:    init
 * Signature: (JLjava/lang/Object;Ljava/lang/reflect/Method;)V
 */
JNIEXPORT void JNICALL Java_org_jpype_ref_NativeReference_init
(JNIEnv *env, jclass clazz, jlong ctx, jobject refqueue, jobject registerID)
{
	auto *context = (JPContext*) ctx;
	// Per-context field (not a file-scope static) - each subinterpreter's
	// NativeReferenceQueue gets its own binding here instead of clobbering
	// a single process-wide slot.  Released in JPContext::detachJVM().
	context->m_ReferenceQueue = env->NewGlobalRef(refqueue);
	context->m_ReferenceQueueRegisterMethod = env->FromReflectedMethod(registerID);
}

JNIEXPORT void JNICALL Java_org_jpype_ref_NativeReference_removeHostReference
(JNIEnv *env, jclass, jlong ctx, jlong host, jlong cleanup)
{
	// Once Python is finalizing, its objects can't be released any more.
	// This happens where the JVM outlives Python, as on Android, if the Java
	// GC queues a reference during exit; the reference is leaked instead.
	// The check only narrows the window: a thread that passes it just before
	// finalization starts still waits for the GIL.  Stopping the worker
	// before exit (see jpype/_core.py) is what closes it.
	// Only reached while the interpreter is finalizing, which a test can't
	// arrange reliably.
	// GCOVR_EXCL_START
#if PY_VERSION_HEX >= 0x030d0000
	if (!Py_IsInitialized() || Py_IsFinalizing())
#else
	if (!Py_IsInitialized() || _Py_IsFinalizing())
#endif
		return;
	// GCOVR_EXCL_STOP

	// Exceptions are not allowed here
	try
	{
		auto *context = (JPContext*) ctx;
		if (context == nullptr || !context->isRunning())
			return;
		// Skip cleanup if Python is shutting down - phantom refs fire during JVM shutdown
		if (context->modulestate->is_shutting_down)
			return;
		JPJavaFrame frame = JPJavaFrame::external(env, context);
		JPPyCallAcquire callback(context->modulestate);
		// Shutting down since the check above; the context frees it.
		if (!callback.acquired())
			return;
		if (cleanup != 0)
		{
			auto func = (JCleanupHook) cleanup;
			(*func)((void*) host);
		}
	} catch (...) // GCOVR_EXCL_LINE
	{
	}
}

/** Triggered whenever the sentinel is deleted
 */
JNIEXPORT void JNICALL Java_org_jpype_ref_NativeReference_wake
(JNIEnv *env, jclass clazz, jlong ctx)
{
	// Exceptions are not allowed here
	try
	{
		auto *context = (JPContext*) ctx;
		if (context == nullptr || !context->isRunning())
			return;
		// Skip GC trigger if Python is shutting down
		if (context->modulestate->is_shutting_down)
			return;
		// triggered() takes the GIL itself, after its cheap throttle check.
		context->m_GC->triggered();
	} catch (...) // GCOVR_EXCL_LINE
	{
	}
}

}

void JPReferenceQueue::registerRef(JPJavaFrame &frame, jobject obj, PyObject* hostRef)
{
	// There are certain calls such as exception handling in which the 
	// Python object is null.  In those cases, we don't need to bind the Java
	// object lifespan and can just ignore it.
	if (hostRef == nullptr)
		return;

	// MATCH TO DECREF IN releasePython -- but releasePython only ever
	// runs via the Java-side reference queue's phantom-ref callback,
	// which requires registration below to have actually succeeded. If
	// it throws instead (queue not installed, or the registration JNI
	// call itself raises), that callback never gets a chance to fire, so
	// the incref must be undone here on the throw path or hostRef leaks
	// permanently.
	Py_INCREF(hostRef);
	try
	{
		registerRef(frame, obj, hostRef, &releasePython);
		// GCOVR_EXCL_START
		// This call's only site (jp_exception.cpp's Python-to-Java
		// exception conversion) is itself wrapped in a separate,
		// pre-existing fail-fast guard that deliberately crashes the
		// process on any exception there -- so this catch is unreachable
		// through that call site without also triggering that guard
		// first. Kept as defense-in-depth for any future caller.
	} catch (...)
	{
		Py_DECREF(hostRef);
		throw;
	}
	// GCOVR_EXCL_STOP
}

void JPReferenceQueue::registerRef(JPJavaFrame &frame, jobject obj, void* host, JCleanupHook func)
{
	JP_TRACE_IN("JPReferenceQueue::registerRef");

	// create the ref ...
	jvalue args[3];
	args[0].l = obj;
	args[1].j = (jlong) host;
	args[2].j = (jlong) func;

	JPContext* context = frame.getContext();
	if (context->m_ReferenceQueue == nullptr)
		JP_RAISE(PyExc_SystemError, "Memory queue not installed");
	JP_TRACE("Register reference");
	frame.CallVoidMethodA(context->m_ReferenceQueue, context->m_ReferenceQueueRegisterMethod, args);
	JP_TRACE_OUT; // GCOVR_EXCL_LINE
}
