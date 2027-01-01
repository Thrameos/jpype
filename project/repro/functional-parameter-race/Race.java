import java.lang.reflect.Array;
import java.lang.reflect.Method;

public class Race
{
  public static String f(java.util.function.Supplier s)
  {
    return "ok";
  }

  public static int run(Object tm) throws Exception
  {
    Method count = tm.getClass().getMethod("interfaceParameterCount", Class.class);
    Method find = tm.getClass().getMethod("findClass", Class.class);
    Class<?> icls = java.util.function.Supplier.class;
    find.invoke(tm, icls);
    final int[] errors = {0};
    final boolean[] stop = {false};
    Thread reader = new Thread(() ->
    {
      while (!stop[0])
      {
        try
        {
          count.invoke(tm, icls);
        } catch (Exception e)
        {
          errors[0]++;
        }
      }
    });
    reader.start();
    Class<?>[] base = {String.class, Object.class, Integer.class, Long.class,
      java.util.List.class, java.util.Map.class, Number.class, Runnable.class,
      Thread.class, Math.class, java.util.Set.class, Double.class};
    for (Class<?> b : base)
    {
      Class<?> c = b;
      for (int d = 0; d < 250; d++)
      {
        c = Array.newInstance(c, 0).getClass();
        find.invoke(tm, c);
      }
    }
    stop[0] = true;
    reader.join();
    return errors[0];
  }
}
