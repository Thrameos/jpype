import java.util.ArrayList;
import java.util.List;

public class Holder
{
  public static boolean selfEquals(Runnable r)
  {
    return r.equals(r);
  }

  public static boolean contains(Runnable r)
  {
    List<Object> list = new ArrayList<>();
    list.add(r);
    return list.contains(r);
  }

  public static boolean remove(Runnable r)
  {
    List<Object> list = new ArrayList<>();
    list.add(r);
    return list.remove((Object) r);
  }

  public static boolean hashStable(Runnable r)
  {
    return r.hashCode() == r.hashCode();
  }

  public static void put(List<Object> list, Runnable r)
  {
    list.add(r);
  }

  public static boolean has(List<Object> list, Runnable r)
  {
    return list.contains(r);
  }
}
