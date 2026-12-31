public class Target
{
  public static int sum(int[] values)
  {
    int out = 0;
    for (int v : values)
      out += v;
    return out;
  }
}
