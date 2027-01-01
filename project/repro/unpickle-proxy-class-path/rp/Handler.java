package rp;

public class Handler implements java.lang.reflect.InvocationHandler, java.io.Serializable {
  public Object invoke(Object proxy, java.lang.reflect.Method method, Object[] args) {
    return method.getName().equals("name") ? "sq" : null;
  }
}
