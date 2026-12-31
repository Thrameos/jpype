import java.lang.reflect.Proxy;

public class Target
{
  public interface HasStatic
  {
    static String foo()
    {
      return "static";
    }
  }

  public interface HasInstance
  {
    String foo();
  }

  public static class Plain implements HasStatic, HasInstance
  {
    @Override
    public String foo()
    {
      return "instance";
    }
  }

  private static Object make(Class<?>... interfaces)
  {
    return Proxy.newProxyInstance(Target.class.getClassLoader(), interfaces,
            (p, method, args) -> method.getName().equals("foo") ? "instance" : null);
  }

  public static Object proxy()
  {
    return make(HasStatic.class, HasInstance.class);
  }

  public static Object proxyReversed()
  {
    return make(HasInstance.class, HasStatic.class);
  }

  public static Object plain()
  {
    return new Plain();
  }

  public static String callFromJava(Object o)
  {
    return ((HasInstance) o).foo();
  }
}
