package org.jpype.proxy;

import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.util.Map;
import org.jpype.internal.NativeContext;
import org.jpype.internal.VirtualThreads;
import python.lang.PyBuiltIn;
import python.lang.PyKwArgs;
import python.lang.PyObject;

public class ProxyInstance implements InvocationHandler
{

  private final ProxyType type;
  final long instance; // JPProxy*
  // A Java interface laid over a Python object spreads varargs (and splits
  // off a trailing PyKwArgs): interfaces extending PyObject, a Python
  // callable converted to a functional interface, and the backends.  Python
  // implementing a Java interface receives the varargs array as one
  // argument, as Java passes it.
  private final boolean spread;

  /**
   * The native proxy, or 0 once its interpreter is being ended, which frees
   * it; this handler, and exceptions holding it, can outlive that.
   */
  long liveInstance()
  {
    return type.context.isNativeAlive() ? instance : 0L;
  }

  public ProxyInstance(ProxyType type, long instance, boolean spread)
  {
    this.type = type;
    this.instance = instance;
    this.spread = spread || type.isPythonView();
  }

  public ProxyType getType()
  {
    return type;
  }

  @Override
  public Object invoke(Object proxy, Method method, Object[] args) throws Throwable
  {
    // A virtual thread must not wait for the GIL or run native code on its
    // carrier: a worker makes the call.
    if (VirtualThreads.isVirtual(Thread.currentThread()))
      return VirtualThreads.handoff(() -> invoke(proxy, method, args));
    NativeContext context = type.context;
    if (context.isShutdown())
      throw new RuntimeException("Proxy called during shutdown");

    // Everything below can call into Python (method names are interned as
    // Python strings on first use), so all of it counts as a call: closing
    // the interpreter waits for it, and refuses it once closing has begun.
    context.enterCall();
    try
    {
      return invokeEntered(proxy, method, args);
    } finally
    {
      context.exitCall();
    }
  }

  private Object invokeEntered(Object proxy, Method method, Object[] args) throws Throwable
  {
    // equals and hashCode keep Java's contracts for Python objects; a
    // user's own proxy (not a PyObject) decides them itself.
    if (method.getDeclaringClass() == Object.class && proxy instanceof PyObject)
    {
      Object result = ObjectContract.invoke(proxy, method.getName(), args);
      if (result != ObjectContract.PYTHON)
        return result;
    }
    MethodDescriptor md = type.getMethodDescriptor(method);
    if (md.bypass)
      return md.defaultHandler.bindTo(proxy).invokeWithArguments(args);

    // Flatten varargs and split off a trailing PyKwArgs marker (if any) so
    // the downcall array is [positional..., key0, value0, key1, value1, ...].
    Object[] flat = args;
    int posCount = 0;
    int kwCount = 0;

    if (args != null)
    {
      posCount = args.length;
      Object tail = posCount > 0 ? args[posCount - 1] : null;
      if (spread && method.isVarArgs() && tail != null && tail.getClass().isArray())
      {
        // Reflect.Proxy packs the varargs tail into a single array element;
        // unpack it (primitive arrays too) so a caller-supplied PyKwArgs
        // (always the last variadic element) can be found and spliced out
        // below.
        int count = java.lang.reflect.Array.getLength(tail);
        int fixedCount = posCount - 1;
        posCount = fixedCount + count;
        flat = new Object[posCount];
        System.arraycopy(args, 0, flat, 0, fixedCount);
        for (int i = 0; i < count; ++i)
          flat[fixedCount + i] = java.lang.reflect.Array.get(tail, i);
      }

      if (spread && posCount > 0 && flat[posCount - 1] instanceof PyKwArgs)
      {
        PyKwArgs kw = (PyKwArgs) flat[posCount - 1];
        posCount--;
        kwCount = kw.size();
        Object[] combined = new Object[posCount + 2 * kwCount];
        System.arraycopy(flat, 0, combined, 0, posCount);
        int idx = posCount;
        for (Map.Entry<String, Object> e : kw.entrySet())
        {
          combined[idx++] = e.getKey();
          combined[idx++] = e.getValue();
        }
        flat = combined;
      }
    }

    int total = flat == null ? 0 : flat.length;
    long[] scratch = take(total);
    for (int i = 0; i < total; ++i)
    {
      long cls = type.typeManager.findClassForObject(flat[i]);
      if (cls == 0L && md.parameterTypes.length > 0)
        cls = md.parameterTypes[Math.min(i, md.parameterTypes.length - 1)];
      scratch[i] = cls;
    }

    // Resolve method parameter and return types
    Object result;
    try
    {
      result = hostInvoke(md.name, instance, md.returnType, scratch, flat, posCount, kwCount);
    } finally
    {
      release(scratch);
    }

    if (result != scratch)
      return result;

    // Handle default methods in interfaces.  InvocationHandler.invokeDefault
    // (Java 16+) can replace this once older Java versions are dropped.
    if (md.defaultHandler != null)
      return md.defaultHandler.bindTo(proxy).invokeWithArguments(args);

    throw new NoSuchMethodError(method.getName());
  }

  private static final int INITIAL_SIZE = 16;

  private static final ThreadLocal<long[]> CACHE = new ThreadLocal<>();

  /**
   * Takes the current thread's scratch array, at least 'requiredSize' long.
   * It stays taken until {@link #release(long[])}: a call nested in this one
   * (Python code run while it converts) gets an array of its own instead of
   * overwriting this call's types.
   *
   * @param requiredSize the length needed.
   * @return the array.
   */
  static long[] take(int requiredSize)
  {
    long[] current = CACHE.get();
    if (current == null || current.length < requiredSize)
      return new long[Math.max(requiredSize, INITIAL_SIZE)];
    CACHE.set(null);
    return current;
  }

  static void release(long[] scratch)
  {
    CACHE.set(scratch);
  }

  /**
   * Native method to invoke a method on the Python object.
   *
   * @param name is the name of the method to invoke.
   * @param pyObject is the instance ID of the Python object.
   * @param returnType is the return type of the method.
   * @param argsTypes is the types of the method parameters, indexed the same
   * as {@code args}.
   * @param args is the positional arguments followed by, if
   * {@code numKeyword > 0}, {@code numKeyword} flattened
   * {@code (String key, Object value)} pairs
   * (length == {@code numPositional + 2 * numKeyword}).
   * @param numPositional is the number of leading positional arguments in
   * {@code args}.
   * @param numKeyword is the number of trailing keyword-argument pairs in
   * {@code args}.
   * @return the result of the method invocation or argsTypes on a missing impl.
   */
  private static native Object hostInvoke(long name, long pyObject,
          long returnType, long[] argsTypes, Object[] args, int numPositional, int numKeyword);

  public static PyBuiltIn get(Object obj)
  {
    return ((ProxyInstance) Proxy.getInvocationHandler(obj)).type.builtin;
  }

}
