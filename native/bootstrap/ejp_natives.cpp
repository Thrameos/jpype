/*
This is a fake module which is installed with the _jpype module to hold the prelaunch hooks.
*/
#ifdef WIN32
#include <Windows.h>
#else
#if defined(_HPUX) && !defined(_IA64)
#include <dl.h>
#else
#include <dlfcn.h>
#endif // HPUX
#endif
#include <jni.h>
#include <iostream>
#include <string>

#ifdef __cplusplus
extern "C" {
#endif

void* PyInit__jpypeb()
{	
	return nullptr;
}

/* Stock System.loadLibrary() does not work for us because they load the
   shared library with local flags.  We need a load which supports shared
   used with all Python modules.
*/
JNIEXPORT void JNICALL Java_org_jpype_BootstrapLoader_loadLibrary
(JNIEnv *env, jclass clazz, jstring lib)
{
    const char *path = env->GetStringUTFChars(lib, nullptr);
	if (path == nullptr)
		return;  // OutOfMemoryError is pending
	void *handle = nullptr;
#ifdef WIN32
	// it is not clear if Windows needs a bootstrap load
	handle = (void*) 1;
#else
#if defined(_HPUX) && !defined(_IA64)
	handle = shl_load(path, BIND_DEFERRED | BIND_VERBOSE, 0L);
#else
    handle = dlopen(path, RTLD_GLOBAL | RTLD_LAZY);
#endif
#endif
	if (handle == nullptr)
	{
		// The reason the library could not be loaded, not a later
		// unresolved symbol.
		std::string msg = "Unable to load ";
		msg += path;
#if !defined(WIN32) && !(defined(_HPUX) && !defined(_IA64))
		const char *err = dlerror();
		if (err != nullptr)
		{
			msg += ": ";
			msg += err;
		}
#endif
		env->ReleaseStringUTFChars(lib, path);
		jclass ule = env->FindClass("java/lang/UnsatisfiedLinkError");
		if (ule != nullptr)
			env->ThrowNew(ule, msg.c_str());
		return;
	}
	env->ReleaseStringUTFChars(lib, path);
	// The handle is kept loaded for the life of the process.
}

#ifdef __cplusplus
}
#endif
