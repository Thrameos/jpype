import java.util.ArrayList;
import java.util.List;

public class Heap
{
  private static List<Object> kept;

  public static void fill()
  {
    List<Object> list = new ArrayList<>(1 << 20);
    kept = list;
    for (int size = 1 << 20; size > 0; size /= 2)
    {
      try
      {
        while (true)
          list.add(new byte[size]);
      } catch (OutOfMemoryError ex)
      {
        // Go on with a smaller size
      }
    }
  }

  public static void free()
  {
    kept = null;
  }

  private static final Unseen UNSEEN = new Unseen();

  public static void fail(boolean now)
  {
    if (now)
      throw UNSEEN;
  }
}
