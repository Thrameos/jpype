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
package org.jpype.extension.classfile;

import java.lang.classfile.Annotation;
import java.lang.classfile.AnnotationElement;
import java.lang.classfile.AnnotationValue;
import java.lang.classfile.ClassBuilder;
import java.lang.classfile.ClassFile;
import java.lang.classfile.CodeBuilder;
import java.lang.classfile.TypeKind;
import java.lang.classfile.attribute.ConstantValueAttribute;
import java.lang.classfile.attribute.ExceptionsAttribute;
import java.lang.classfile.attribute.RuntimeVisibleAnnotationsAttribute;
import java.lang.classfile.attribute.RuntimeVisibleParameterAnnotationsAttribute;
import java.lang.constant.ClassDesc;
import java.lang.constant.ConstantDesc;
import java.lang.constant.ConstantDescs;
import java.lang.constant.MethodTypeDesc;
import java.lang.reflect.Array;
import java.lang.reflect.Constructor;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import org.jpype.extension.AccessorDecl;
import org.jpype.extension.AnnotationDecl;
import org.jpype.extension.ClassDecl;
import org.jpype.extension.ClassEmitter;
import org.jpype.extension.ExtensionClassLoader;
import org.jpype.extension.Factory;
import org.jpype.extension.FieldDecl;
import org.jpype.extension.JavaDecl;
import org.jpype.extension.MethodDecl;
import org.jpype.extension.ParameterDecl;

/**
 * JVM backend: generates the hook interface and the extension class with
 * java.lang.classfile (final in JDK 24) and defines both in the class's
 * dedicated ExtensionClassLoader.
 *
 * Compiled at release 24 into the same jar as the rest of JPype (which stays
 * at its lower release level) and only loaded reflectively by Factory after
 * a runtime version check.
 */
public final class ClassFileEmitter implements ClassEmitter
{

  private static final ClassDesc CD_FACTORY = ClassDesc.of(Factory.class.getName());
  private static final MethodTypeDesc MTD_NEW_HANDLE = MethodTypeDesc.of(ConstantDescs.CD_Object, ConstantDescs.CD_Class);
  private static final int ACC_HIDDEN_FIELD = ClassFile.ACC_PRIVATE | ClassFile.ACC_FINAL | ClassFile.ACC_SYNTHETIC;

  public ClassFileEmitter()
  {
  }

  @Override
  public Class<?> emit(ClassDecl decl, ExtensionClassLoader loader)
  {
    ClassDesc self = ClassDesc.of(decl.getJavaName());
    ClassDesc hooks = ClassDesc.of(decl.getHooksName());
    byte[] hooksBytes = ClassFile.of().build(hooks, cb -> buildHooks(cb, decl));
    loader.define(decl.getHooksName(), hooksBytes);
    byte[] bytes = ClassFile.of().build(self, cb -> buildClass(cb, decl, self, hooks));
    return loader.define(decl.getJavaName(), bytes);
  }

//<editor-fold desc="hook interface" defaultstate="collapsed">
  /**
   * One abstract method per declared constructor/method. The first
   * parameter is the Java instance (or the Class for static hooks). Every
   * hook declares Throwable so a delegate can throw any exception the
   * Java method may throw without it being wrapped.
   */
  private static void buildHooks(ClassBuilder cb, ClassDecl decl)
  {
    cb.withFlags(ClassFile.ACC_PUBLIC | ClassFile.ACC_INTERFACE | ClassFile.ACC_ABSTRACT);
    for (MethodDecl m : decl.getMethods())
    {
      cb.withMethod(m.hookName(), hookType(m), ClassFile.ACC_PUBLIC | ClassFile.ACC_ABSTRACT,
              mb -> mb.with(ExceptionsAttribute.ofSymbols(ConstantDescs.CD_Throwable)));
    }
  }

  static MethodTypeDesc hookType(MethodDecl m)
  {
    ClassDesc[] params = new ClassDesc[m.parameters.length + 1];
    params[0] = ConstantDescs.CD_Object;
    for (int i = 0; i < m.parameters.length; ++i)
      params[i + 1] = desc(m.parameters[i].type);
    return MethodTypeDesc.of(m.isConstructor() ? ConstantDescs.CD_void : desc(m.ret.type), params);
  }
//</editor-fold>
//<editor-fold desc="class" defaultstate="collapsed">

  private static void buildClass(ClassBuilder cb, ClassDecl decl, ClassDesc self, ClassDesc hooks)
  {
    cb.withFlags(ClassFile.ACC_PUBLIC | ClassFile.ACC_SUPER);
    cb.withSuperclass(desc(decl.getBase()));
    cb.withInterfaceSymbols(decl.getInterfaces().stream().map(ClassFileEmitter::desc).toArray(ClassDesc[]::new));
    annotate(cb, decl);

    cb.withField(Factory.HANDLE_FIELD, ConstantDescs.CD_Object, ACC_HIDDEN_FIELD);
    if (decl.hasStaticHooks())
    {
      cb.withField(Factory.CLASS_HANDLE_FIELD, ConstantDescs.CD_Object, ACC_HIDDEN_FIELD | ClassFile.ACC_STATIC);
      cb.withMethodBody(ConstantDescs.CLASS_INIT_NAME, ConstantDescs.MTD_void, ClassFile.ACC_STATIC, code ->
      {
        code.ldc(self);
        code.invokestatic(CD_FACTORY, "newClassHandle", MTD_NEW_HANDLE);
        code.putstatic(self, Factory.CLASS_HANDLE_FIELD, ConstantDescs.CD_Object);
        code.return_();
      });
    }

    for (FieldDecl f : decl.getFields())
    {
      cb.withField(f.name, desc(f.type), fb ->
      {
        fb.withFlags(f.modifiers);
        if (f.value != null)
          fb.with(ConstantValueAttribute.of(constant(f.type, f.value)));
        List<Annotation> a = annotations(f);
        if (!a.isEmpty())
          fb.with(RuntimeVisibleAnnotationsAttribute.of(a));
      });
    }

    for (MethodDecl m : decl.getMethods())
    {
      if (m.isConstructor())
        constructor(cb, decl, m, self, hooks);
      else
        method(cb, m, self, hooks);
      for (Method b : m.getBridges())
        bridge(cb, m, b, self);
    }

    for (AccessorDecl a : decl.getAccessors())
      accessor(cb, decl, a);
  }

  /**
   * The handle is stored before the superclass constructor runs, which the
   * verifier allows for a field declared in this class. Virtual calls made
   * by the base constructor therefore already reach the delegate.
   */
  private static void constructor(ClassBuilder cb, ClassDecl decl, MethodDecl m, ClassDesc self, ClassDesc hooks)
  {
    MethodTypeDesc type = MethodTypeDesc.of(ConstantDescs.CD_void, params(m));
    Constructor<?> sup = m.getSuperConstructor();
    boolean forward = sup.getParameterCount() == m.parameters.length;
    cb.withMethod(ConstantDescs.INIT_NAME, type, m.modifiers, mb ->
    {
      decorate(mb, m);
      mb.withCode(code ->
      {
        code.aload(0);
        code.ldc(self);
        code.invokestatic(CD_FACTORY, "newHandle", MTD_NEW_HANDLE);
        code.putfield(self, Factory.HANDLE_FIELD, ConstantDescs.CD_Object);
        code.aload(0);
        if (forward)
          loadParams(code, m);
        code.invokespecial(desc(decl.getBase()), ConstantDescs.INIT_NAME,
                MethodTypeDesc.of(ConstantDescs.CD_void, descs(sup.getParameterTypes())));
        callHook(code, m, self, hooks);
        code.return_();
      });
    });
  }

  private static void method(ClassBuilder cb, MethodDecl m, ClassDesc self, ClassDesc hooks)
  {
    MethodTypeDesc type = MethodTypeDesc.of(desc(m.ret.type), params(m));
    cb.withMethod(m.name, type, m.modifiers, mb ->
    {
      decorate(mb, m);
      mb.withCode(code ->
      {
        callHook(code, m, self, hooks);
        returnValue(code, m.ret.type);
      });
    });
  }

  private static void callHook(CodeBuilder code, MethodDecl m, ClassDesc self, ClassDesc hooks)
  {
    if (m.isStatic())
    {
      code.getstatic(self, Factory.CLASS_HANDLE_FIELD, ConstantDescs.CD_Object);
      code.checkcast(hooks);
      code.ldc(self);
    } else
    {
      code.aload(0);
      code.getfield(self, Factory.HANDLE_FIELD, ConstantDescs.CD_Object);
      code.checkcast(hooks);
      code.aload(0);
    }
    loadParams(code, m);
    code.invokeinterface(hooks, m.hookName(), hookType(m));
  }

  /** Bridge from an erased or covariant base descriptor to the declared method. */
  private static void bridge(ClassBuilder cb, MethodDecl m, Method b, ClassDesc self)
  {
    MethodTypeDesc type = MethodTypeDesc.of(desc(b.getReturnType()), descs(b.getParameterTypes()));
    int flags = ClassFile.ACC_PUBLIC | ClassFile.ACC_BRIDGE | ClassFile.ACC_SYNTHETIC;
    cb.withMethodBody(m.name, type, flags, code ->
    {
      code.aload(0);
      Class<?>[] bp = b.getParameterTypes();
      for (int i = 0; i < bp.length; ++i)
      {
        Class<?> target = m.parameters[i].type;
        code.loadLocal(TypeKind.from(desc(bp[i])), code.parameterSlot(i));
        if (!target.isPrimitive() && target != bp[i])
          code.checkcast(desc(target));
      }
      code.invokevirtual(self, m.name, MethodTypeDesc.of(desc(m.ret.type), params(m)));
      returnValue(code, b.getReturnType());
    });
  }

  /**
   * Private members that reach inherited protected members from inside the
   * subclass, so the access is checked by the JVM exactly as for javac
   * output.
   */
  private static void accessor(ClassBuilder cb, ClassDecl decl, AccessorDecl a)
  {
    ClassDesc owner = desc(decl.getBase());
    boolean isStatic = a.isStatic();
    int flags = ClassFile.ACC_PRIVATE | (isStatic ? ClassFile.ACC_STATIC : 0);
    switch (a.kind)
    {
      case GET:
      {
        ClassDesc ft = desc(a.field().getType());
        cb.withMethodBody(a.name, MethodTypeDesc.of(ft), flags, code ->
        {
          if (isStatic)
            code.getstatic(owner, a.field().getName(), ft);
          else
          {
            code.aload(0);
            code.getfield(owner, a.field().getName(), ft);
          }
          returnValue(code, a.field().getType());
        });
        break;
      }
      case SET:
      {
        ClassDesc ft = desc(a.field().getType());
        cb.withMethodBody(a.name, MethodTypeDesc.of(ConstantDescs.CD_void, ft), flags, code ->
        {
          if (isStatic)
          {
            code.loadLocal(TypeKind.from(ft), code.parameterSlot(0));
            code.putstatic(owner, a.field().getName(), ft);
          } else
          {
            code.aload(0);
            code.loadLocal(TypeKind.from(ft), code.parameterSlot(0));
            code.putfield(owner, a.field().getName(), ft);
          }
          code.return_();
        });
        break;
      }
      case SUPER:
      {
        Method t = a.method();
        MethodTypeDesc type = MethodTypeDesc.of(desc(t.getReturnType()), descs(t.getParameterTypes()));
        cb.withMethodBody(a.name, type, flags, code ->
        {
          code.aload(0);
          Class<?>[] p = t.getParameterTypes();
          for (int i = 0; i < p.length; ++i)
            code.loadLocal(TypeKind.from(desc(p[i])), code.parameterSlot(i));
          code.invokespecial(owner, t.getName(), type);
          returnValue(code, t.getReturnType());
        });
        break;
      }
    }
  }
//</editor-fold>
//<editor-fold desc="helpers" defaultstate="collapsed">

  private static void loadParams(CodeBuilder code, MethodDecl m)
  {
    for (int i = 0; i < m.parameters.length; ++i)
      code.loadLocal(TypeKind.from(desc(m.parameters[i].type)), code.parameterSlot(i));
  }

  private static void returnValue(CodeBuilder code, Class<?> type)
  {
    if (type == Void.TYPE)
      code.return_();
    else
      code.return_(TypeKind.from(desc(type)));
  }

  private static void decorate(java.lang.classfile.MethodBuilder mb, MethodDecl m)
  {
    if (m.exceptions.length > 0)
      mb.with(ExceptionsAttribute.ofSymbols(descs(m.exceptions)));
    List<Annotation> a = annotations(m);
    if (!a.isEmpty())
      mb.with(RuntimeVisibleAnnotationsAttribute.of(a));
    boolean any = false;
    List<List<Annotation>> pa = new ArrayList<>();
    for (ParameterDecl p : m.parameters)
    {
      List<Annotation> l = annotations(p);
      any |= !l.isEmpty();
      pa.add(l);
    }
    if (any)
      mb.with(RuntimeVisibleParameterAnnotationsAttribute.of(pa));
  }

  private static void annotate(ClassBuilder cb, ClassDecl decl)
  {
    List<Annotation> a = annotations(decl);
    if (!a.isEmpty())
      cb.with(RuntimeVisibleAnnotationsAttribute.of(a));
  }

  private static List<Annotation> annotations(JavaDecl d)
  {
    List<Annotation> out = new ArrayList<>();
    for (AnnotationDecl a : d.getAnnotations())
    {
      List<AnnotationElement> elements = new ArrayList<>();
      for (Map.Entry<String, Object> e : a.getElements().entrySet())
        elements.add(AnnotationElement.of(e.getKey(), value(a.elementType(e.getKey()), e.getValue())));
      out.add(Annotation.of(desc(a.type), elements));
    }
    return out;
  }

  private static AnnotationValue value(Class<?> type, Object v)
  {
    if (type.isArray())
    {
      List<AnnotationValue> items = new ArrayList<>();
      if (v.getClass().isArray())
        for (int i = 0; i < Array.getLength(v); ++i)
          items.add(value(type.getComponentType(), Array.get(v, i)));
      else
        items.add(value(type.getComponentType(), v));
      return AnnotationValue.ofArray(items);
    }
    if (type == Class.class)
      return AnnotationValue.ofClass(desc((Class<?>) v));
    if (type.isEnum())
      return AnnotationValue.ofEnum(desc(type), ((Enum<?>) v).name());
    if (type == Character.TYPE)
      return AnnotationValue.ofChar((Character) v);
    if (type == Boolean.TYPE)
      return AnnotationValue.ofBoolean((Boolean) v);
    if (type == Byte.TYPE)
      return AnnotationValue.ofByte(((Number) v).byteValue());
    if (type == Short.TYPE)
      return AnnotationValue.ofShort(((Number) v).shortValue());
    if (type == Integer.TYPE)
      return AnnotationValue.ofInt(((Number) v).intValue());
    if (type == Long.TYPE)
      return AnnotationValue.ofLong(((Number) v).longValue());
    if (type == Float.TYPE)
      return AnnotationValue.ofFloat(((Number) v).floatValue());
    if (type == Double.TYPE)
      return AnnotationValue.ofDouble(((Number) v).doubleValue());
    if (type == String.class)
      return AnnotationValue.ofString(v.toString());
    throw new IllegalArgumentException("Unsupported annotation element type " + type.getName());
  }

  private static ConstantDesc constant(Class<?> type, Object v)
  {
    if (type == String.class)
      return v.toString();
    if (type == Long.TYPE)
      return ((Number) v).longValue();
    if (type == Float.TYPE)
      return ((Number) v).floatValue();
    if (type == Double.TYPE)
      return ((Number) v).doubleValue();
    if (type == Boolean.TYPE)
      return ((Boolean) v) ? 1 : 0;
    if (type == Character.TYPE)
      return (int) (Character) v;
    if (type.isPrimitive())
      return ((Number) v).intValue();
    throw new IllegalArgumentException("Only primitive and String static fields may have an initial value");
  }

  private static ClassDesc[] params(MethodDecl m)
  {
    ClassDesc[] out = new ClassDesc[m.parameters.length];
    for (int i = 0; i < out.length; ++i)
      out[i] = desc(m.parameters[i].type);
    return out;
  }

  private static ClassDesc[] descs(Class<?>[] types)
  {
    ClassDesc[] out = new ClassDesc[types.length];
    for (int i = 0; i < out.length; ++i)
      out[i] = desc(types[i]);
    return out;
  }

  static ClassDesc desc(Class<?> c)
  {
    return ClassDesc.ofDescriptor(c.descriptorString());
  }
//</editor-fold>
}
