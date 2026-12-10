/* ****************************************************************************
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
**************************************************************************** */
package org.jpype.extension;

import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.WeakHashMap;
import org.jpype.JPypeContext;

/**
 * Validates extension class declarations and defines them through the
 * active ClassEmitter.
 *
 * Every refusal is an IllegalArgumentException whose message names the
 * reason; the Python front end re-raises it as TypeError. An unsupported
 * runtime is an UnsupportedOperationException.
 */
public final class Factory
{

  static final String EMITTER = "org.jpype.extension.classfile.ClassFileEmitter";
  public static final String HANDLE_FIELD = "jpype$handle";
  public static final String CLASS_HANDLE_FIELD = "jpype$classHandle";

  private static ClassEmitter emitter;
  private static final Map<Class<?>, DelegateProvider> providers = new WeakHashMap<>();

  private Factory()
  {
  }

//<editor-fold desc="runtime gate" defaultstate="collapsed">
  /**
   * Reason extensions are unavailable on this runtime, or null.
   */
  public static String unsupportedReason()
  {
    if (emitter != null)
      return null;
    String vm = System.getProperty("java.vm.name", "");
    if (vm.contains("Dalvik"))
      return "Defining Java classes from Python is not supported on Android: "
              + "the Android runtime (ART) cannot load JVM bytecode generated at run time";
    int feature = javaFeatureVersion();
    if (feature < 24)
      return "Defining Java classes from Python requires a JVM with the "
              + "java.lang.classfile API (JDK 24 or later); this JVM is Java " + feature;
    try
    {
      Class.forName(EMITTER, false, Factory.class.getClassLoader());
    } catch (ClassNotFoundException ex)
    {
      return "This JPype build does not include the JDK 24 class-file backend "
              + "(org.jpype.jar was compiled with a JDK older than 24)";
    }
    return null;
  }

  static int javaFeatureVersion()
  {
    String spec = System.getProperty("java.specification.version", "0");
    if (spec.startsWith("1."))
      spec = spec.substring(2);
    try
    {
      return Integer.parseInt(spec);
    } catch (NumberFormatException ex)
    {
      return 0;
    }
  }

  /**
   * Install an alternative backend (dex, J2NI). The default is created on
   * first use.
   */
  public static synchronized void setEmitter(ClassEmitter e)
  {
    emitter = e;
  }

  static synchronized ClassEmitter getEmitter()
  {
    if (emitter != null)
      return emitter;
    String reason = unsupportedReason();
    if (reason != null)
      throw new UnsupportedOperationException(reason);
    try
    {
      emitter = (ClassEmitter) Class.forName(EMITTER, true, Factory.class.getClassLoader())
              .getDeclaredConstructor().newInstance();
    } catch (ReflectiveOperationException ex)
    {
      throw new UnsupportedOperationException("Unable to load class-file backend", ex);
    }
    return emitter;
  }
//</editor-fold>
//<editor-fold desc="hooks called by generated code" defaultstate="collapsed">

  /** Called first by every generated constructor. */
  public static Object newHandle(Class<?> cls)
  {
    return provider(cls).newInstanceHandle(cls);
  }

  /** Called by the static initializer of classes with static hooks. */
  public static Object newClassHandle(Class<?> cls)
  {
    return provider(cls).newClassHandle(cls);
  }

  private static DelegateProvider provider(Class<?> cls)
  {
    DelegateProvider p;
    synchronized (providers)
    {
      p = providers.get(cls);
    }
    if (p == null)
      throw new IllegalStateException("No delegate registered for " + cls.getName());
    return p;
  }

  public static boolean isExtension(Class<?> cls)
  {
    return cls != null && cls.getClassLoader() instanceof ExtensionClassLoader;
  }
//</editor-fold>

  /**
   * Validate, generate, define and initialize an extension class.
   */
  public static Class<?> define(ClassDecl decl, DelegateProvider provider) throws Exception
  {
    ClassEmitter e = getEmitter();
    resolve(decl);
    ExtensionClassLoader loader = new ExtensionClassLoader(defaultParent(), peers(decl));
    Class<?> cls = e.emit(decl, loader);
    synchronized (providers)
    {
      providers.put(cls, provider);
    }
    // Initialize now so verification errors surface at definition time.
    return Class.forName(cls.getName(), true, loader);
  }

  static ClassLoader defaultParent()
  {
    try
    {
      return JPypeContext.getInstance().getClassLoader();
    } catch (Throwable ex)
    {
      return Factory.class.getClassLoader();
    }
  }

//<editor-fold desc="resolution" defaultstate="collapsed">
  /**
   * Check the declaration against the Java language and module rules and
   * fill in everything the emitter needs. Public for tests and for
   * build-time backends that only need the resolved model.
   */
  public static void resolve(ClassDecl decl)
  {
    decl.javaName = javaName(decl.module, decl.qualname);
    decl.interfaces.clear();
    decl.accessors.clear();
    Class<?> base = null;
    for (Class<?> c : decl.bases)
    {
      checkSubclassable(c);
      if (c.isInterface())
      {
        decl.interfaces.add(c);
        continue;
      }
      if (base != null)
        throw new IllegalArgumentException("Only one Java base class is allowed, got "
                + base.getName() + " and " + c.getName());
      base = c;
    }
    if (base == null)
      base = Object.class;
    decl.base = base;

    for (FieldDecl f : decl.fields)
    {
      if (Modifier.isFinal(f.modifiers) && !f.isStatic())
        throw new IllegalArgumentException("Field '" + f.name + "': final instance fields are not supported "
                + "(they can only be assigned by constructor bytecode)");
      if (f.value != null && !f.isStatic())
        throw new IllegalArgumentException("Field '" + f.name + "': only static fields may have an initial value");
      checkAccessible(f.type, "field '" + f.name + "'");
    }

    boolean hasCtor = false;
    for (MethodDecl m : decl.methods)
    {
      for (ParameterDecl p : m.parameters)
        checkAccessible(p.type, "parameter '" + p.name + "' of " + m.name);
      checkAccessible(m.ret.type, "return type of " + m.name);
      if (m.isConstructor())
      {
        hasCtor = true;
        resolveConstructor(decl, m);
      } else
        resolveMethod(decl, m);
    }
    if (!hasCtor)
      throw new IllegalArgumentException("An extension class must declare at least one Java constructor");
    checkAbstract(decl);
    addAccessors(decl);
  }

  static String javaName(String module, String qualname)
  {
    StringBuilder sb = new StringBuilder("jpype.ext.");
    String m = (module == null || module.isEmpty()) ? "anonymous" : module;
    for (String part : m.split("\\."))
      sb.append(identifier(part)).append('.');
    String[] parts = qualname.split("\\.");
    for (int i = 0; i < parts.length; ++i)
    {
      if (i > 0)
        sb.append('$');
      sb.append(identifier(parts[i]));
    }
    return sb.toString();
  }

  private static String identifier(String s)
  {
    StringBuilder sb = new StringBuilder();
    for (char c : s.toCharArray())
      sb.append(Character.isJavaIdentifierPart(c) ? c : '_');
    if (sb.length() == 0 || !Character.isJavaIdentifierStart(sb.charAt(0)))
      sb.insert(0, '_');
    return sb.toString();
  }

  /**
   * Only what ordinary Java code in another package and the unnamed module
   * could subclass.
   */
  static void checkSubclassable(Class<?> c)
  {
    String what = c.getName();
    if (c.isPrimitive() || c.isArray())
      throw new IllegalArgumentException("Cannot extend " + what + ": not a class or interface");
    if (c.isAnnotation())
      throw new IllegalArgumentException("Cannot extend " + what + ": it is an annotation type");
    if (c.isEnum() || c == Enum.class)
      throw new IllegalArgumentException("Cannot extend " + what + ": enums cannot be extended");
    if (isRecordLike(c))
      throw new IllegalArgumentException("Cannot extend " + what + ": records are final");
    if (!c.isInterface() && Modifier.isFinal(c.getModifiers()))
      throw new IllegalArgumentException("Cannot extend " + what + ": it is final");
    if (isSealed(c))
      throw new IllegalArgumentException("Cannot extend " + what + ": it is sealed and a generated class cannot be a permitted subclass");
    if (!Modifier.isPublic(c.getModifiers()))
      throw new IllegalArgumentException("Cannot extend " + what + ": it is not public, so it is not visible outside its package");
    if (c.getEnclosingClass() != null && !Modifier.isStatic(c.getModifiers()) && !c.isInterface())
      throw new IllegalArgumentException("Cannot extend " + what + ": inner (non-static nested) classes are not supported");
    checkAccessible(c, "base");
    if (!c.isInterface() && Throwable.class.isAssignableFrom(c))
      throw new IllegalArgumentException("Cannot extend " + what + ": Throwable subclasses are not supported");
  }

  /**
   * The type must be accessible from the unnamed module of the extension
   * loader: public, and in a package its module exports unconditionally.
   */
  static void checkAccessible(Class<?> c, String role)
  {
    while (c.isArray())
      c = c.getComponentType();
    if (c.isPrimitive())
      return;
    if (!Modifier.isPublic(c.getModifiers()))
      throw new IllegalArgumentException("Cannot use " + c.getName() + " as " + role + ": it is not public");
    Module module = c.getModule();
    String pkg = c.getPackageName();
    if (module.isNamed() && !module.isExported(pkg))
      throw new IllegalArgumentException("Cannot use " + c.getName() + " as " + role + ": package " + pkg
              + " is not exported by module " + module.getName());
  }

  static boolean isSealed(Class<?> c)
  {
    try
    {
      return (Boolean) Class.class.getMethod("isSealed").invoke(c);
    } catch (ReflectiveOperationException ex)
    {
      return false;  // before Java 17
    }
  }

  static boolean isRecordLike(Class<?> c)
  {
    Class<?> s = c.getSuperclass();
    return s != null && "java.lang.Record".equals(s.getName());
  }

  private static void resolveConstructor(ClassDecl decl, MethodDecl m)
  {
    if (m.isStatic())
      throw new IllegalArgumentException("Constructors cannot be static");
    Class<?>[] params = m.parameterTypes();
    Constructor<?> match = null;
    Constructor<?> noarg = null;
    for (Constructor<?> c : decl.base.getDeclaredConstructors())
    {
      int mods = c.getModifiers();
      if (!Modifier.isPublic(mods) && !Modifier.isProtected(mods))
        continue;
      if (java.util.Arrays.equals(c.getParameterTypes(), params))
        match = c;
      if (c.getParameterCount() == 0)
        noarg = c;
    }
    m.superConstructor = match != null ? match : noarg;
    if (m.superConstructor == null)
      throw new IllegalArgumentException("Constructor " + signature(m) + " has no matching public or protected "
              + "constructor in " + decl.base.getName() + " and the base has no accessible no-argument constructor");
  }

  private static void resolveMethod(ClassDecl decl, MethodDecl m)
  {
    Class<?>[] params = m.parameterTypes();
    List<Method> candidates = new ArrayList<>();
    for (Class<?> t : hierarchy(decl))
      for (Method b : t.getDeclaredMethods())
        if (b.getName().equals(m.name) && b.getParameterCount() == params.length && !b.isSynthetic())
          candidates.add(b);

    for (Method b : candidates)
    {
      int bm = b.getModifiers();
      boolean exact = java.util.Arrays.equals(b.getParameterTypes(), params);
      if (Modifier.isPrivate(bm))
      {
        if (exact && m.override)
          throw new IllegalArgumentException(signature(m) + " cannot override private method " + b);
        continue;
      }
      boolean packagePrivate = !Modifier.isPublic(bm) && !Modifier.isProtected(bm);
      if (packagePrivate)
      {
        if (exact && m.override)
          throw new IllegalArgumentException(signature(m) + " cannot override package-private method " + b
                  + ": it is not visible from another package");
        continue;
      }
      if (exact && Modifier.isStatic(bm))
        throw new IllegalArgumentException(signature(m) + " cannot override or hide static method " + b);
      if (exact && m.isStatic())
        throw new IllegalArgumentException("Static " + signature(m) + " cannot hide instance method " + b);
      if (m.isStatic() || Modifier.isStatic(bm))
        continue;

      boolean sameDescriptor = exact && b.getReturnType() == m.ret.type;
      boolean covariant = exact && !sameDescriptor && isReturnCompatible(b.getReturnType(), m.ret.type);
      boolean generic = !exact && m.override && isBridgeable(b, m);
      if (exact && !sameDescriptor && !covariant)
        throw new IllegalArgumentException(signature(m) + " has a return type incompatible with " + b);
      if (!exact && !generic)
        continue;

      if (Modifier.isFinal(bm))
        throw new IllegalArgumentException(signature(m) + " cannot override final method " + b);
      if (weaker(m.modifiers, bm))
        throw new IllegalArgumentException(signature(m) + " cannot reduce the visibility of " + b);
      if (exact && m.overrides == null)
        m.overrides = b;
      if (!sameDescriptor && !containsDescriptor(m.bridges, b))
        m.bridges.add(b);
    }
    // A bridge whose descriptor equals a declared method is not needed.
    m.bridges.removeIf(b -> declares(decl, b));
    if (m.override && m.overrides == null && m.bridges.isEmpty())
      throw new IllegalArgumentException(signature(m) + " is marked @JOverride but overrides no "
              + "public or protected method of " + decl.base.getName() + " or its interfaces");
  }

  private static boolean declares(ClassDecl decl, Method b)
  {
    for (MethodDecl m : decl.methods)
      if (m.name.equals(b.getName()) && java.util.Arrays.equals(m.parameterTypes(), b.getParameterTypes())
              && m.ret.type == b.getReturnType())
        return true;
    return false;
  }

  private static boolean containsDescriptor(List<Method> list, Method b)
  {
    for (Method x : list)
      if (java.util.Arrays.equals(x.getParameterTypes(), b.getParameterTypes()) && x.getReturnType() == b.getReturnType())
        return true;
    return false;
  }

  private static boolean isReturnCompatible(Class<?> baseRet, Class<?> ret)
  {
    if (baseRet.isPrimitive() || ret.isPrimitive())
      return baseRet == ret;
    return baseRet.isAssignableFrom(ret);
  }

  /** Erased generic override: every base parameter accepts ours. */
  private static boolean isBridgeable(Method b, MethodDecl m)
  {
    Class<?>[] bp = b.getParameterTypes();
    for (int i = 0; i < bp.length; ++i)
    {
      Class<?> p = m.parameters[i].type;
      if (bp[i].isPrimitive() || p.isPrimitive())
      {
        if (bp[i] != p)
          return false;
      } else if (!bp[i].isAssignableFrom(p))
        return false;
    }
    return isReturnCompatible(b.getReturnType(), m.ret.type);
  }

  private static boolean weaker(int mine, int theirs)
  {
    return rank(mine) < rank(theirs);
  }

  private static int rank(int mods)
  {
    if (Modifier.isPublic(mods))
      return 3;
    if (Modifier.isProtected(mods))
      return 2;
    if (Modifier.isPrivate(mods))
      return 0;
    return 1;
  }

  /** Superclasses (excluding Object last) then all superinterfaces. */
  static List<Class<?>> hierarchy(ClassDecl decl)
  {
    LinkedHashSet<Class<?>> out = new LinkedHashSet<>();
    Deque<Class<?>> work = new ArrayDeque<>();
    for (Class<?> c = decl.base; c != null; c = c.getSuperclass())
      work.add(c);
    work.addAll(decl.interfaces);
    while (!work.isEmpty())
    {
      Class<?> c = work.poll();
      if (!out.add(c))
        continue;
      for (Class<?> i : c.getInterfaces())
        work.add(i);
    }
    return new ArrayList<>(out);
  }

  /** Every abstract method must be implemented, as javac would require. */
  private static void checkAbstract(ClassDecl decl)
  {
    for (Class<?> t : hierarchy(decl))
    {
      for (Method b : t.getDeclaredMethods())
      {
        if (!Modifier.isAbstract(b.getModifiers()) || b.isSynthetic())
          continue;
        boolean pp = !Modifier.isPublic(b.getModifiers()) && !Modifier.isProtected(b.getModifiers());
        if (pp)
          throw new IllegalArgumentException("Cannot extend " + decl.base.getName() + ": abstract method " + b
                  + " is package-private and cannot be implemented from another package");
        if (implemented(decl, b))
          continue;
        throw new IllegalArgumentException("Abstract method " + b + " must be implemented");
      }
    }
  }

  private static boolean implemented(ClassDecl decl, Method b)
  {
    for (MethodDecl m : decl.methods)
    {
      if (m.overrides != null && m.overrides.getName().equals(b.getName())
              && java.util.Arrays.equals(m.overrides.getParameterTypes(), b.getParameterTypes()))
        return true;
      for (Method x : m.bridges)
        if (x.getName().equals(b.getName()) && java.util.Arrays.equals(x.getParameterTypes(), b.getParameterTypes()))
          return true;
    }
    // A concrete method inherited from a superclass or a default method.
    for (Class<?> c = decl.base; c != null; c = c.getSuperclass())
    {
      try
      {
        Method x = c.getDeclaredMethod(b.getName(), b.getParameterTypes());
        if (!Modifier.isAbstract(x.getModifiers()))
          return true;
      } catch (NoSuchMethodException ex)
      {
        // continue up
      }
    }
    for (Class<?> t : hierarchy(decl))
    {
      if (!t.isInterface() || t == b.getDeclaringClass() || !b.getDeclaringClass().isAssignableFrom(t))
        continue;
      try
      {
        Method x = t.getDeclaredMethod(b.getName(), b.getParameterTypes());
        if (x.isDefault())
          return true;
      } catch (NoSuchMethodException ex)
      {
        // continue
      }
    }
    return false;
  }

  /**
   * Accessors for inherited protected members, so Python code in the class
   * reaches them through inheritance only.
   */
  private static void addAccessors(ClassDecl decl)
  {
    Set<String> declaredFields = new HashSet<>();
    for (FieldDecl f : decl.fields)
      declaredFields.add(f.name);
    Set<String> seenFields = new HashSet<>();
    for (Class<?> c = decl.base; c != null && c != Object.class; c = c.getSuperclass())
    {
      for (Field f : c.getDeclaredFields())
      {
        if (!Modifier.isProtected(f.getModifiers()) || f.isSynthetic())
          continue;
        if (declaredFields.contains(f.getName()) || !seenFields.add(f.getName()))
          continue;
        decl.accessors.add(new AccessorDecl(AccessorDecl.Kind.GET, f));
        if (!Modifier.isFinal(f.getModifiers()))
          decl.accessors.add(new AccessorDecl(AccessorDecl.Kind.SET, f));
      }
    }
    Set<String> seenMethods = new HashSet<>();
    for (Class<?> c = decl.base; c != null && c != Object.class; c = c.getSuperclass())
    {
      for (Method m : c.getDeclaredMethods())
      {
        int mods = m.getModifiers();
        if (!Modifier.isProtected(mods) || Modifier.isStatic(mods) || Modifier.isAbstract(mods) || m.isSynthetic())
          continue;
        String key = m.getName() + java.util.Arrays.toString(m.getParameterTypes());
        if (!seenMethods.add(key))
          continue;
        decl.accessors.add(new AccessorDecl(AccessorDecl.Kind.SUPER, m));
      }
    }
  }

  private static List<ClassLoader> peers(ClassDecl decl)
  {
    LinkedHashSet<ClassLoader> out = new LinkedHashSet<>();
    List<Class<?>> types = new ArrayList<>(java.util.Arrays.asList(decl.bases));
    for (FieldDecl f : decl.fields)
      types.add(f.type);
    for (MethodDecl m : decl.methods)
    {
      types.add(m.ret.type);
      types.addAll(java.util.Arrays.asList(m.parameterTypes()));
      types.addAll(java.util.Arrays.asList(m.exceptions));
    }
    for (Class<?> t : types)
    {
      while (t.isArray())
        t = t.getComponentType();
      ClassLoader l = t.getClassLoader();
      if (l != null)
        out.add(l);
    }
    return new ArrayList<>(out);
  }

  static String signature(MethodDecl m)
  {
    StringBuilder sb = new StringBuilder(m.isConstructor() ? "__init__" : m.name).append('(');
    for (int i = 0; i < m.parameters.length; ++i)
    {
      if (i > 0)
        sb.append(", ");
      sb.append(m.parameters[i].type.getName());
    }
    return sb.append(')').toString();
  }
//</editor-fold>
}
