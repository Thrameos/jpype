package rp;

public class Make {
  public static Object make() {
    return java.lang.reflect.Proxy.newProxyInstance(
        Make.class.getClassLoader(), new Class<?>[] {Shape.class}, new Handler());
  }
}
