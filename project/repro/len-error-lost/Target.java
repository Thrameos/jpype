public class Target
{
  public int total;

  public Target()
  {
  }

  public Target(int[] values)
  {
    total = sum(values);
  }

  public static int sum(int[] values)
  {
    int out = 0;
    for (int v : values)
      out += v;
    return out;
  }

  public static String which(int[] values)
  {
    return "int[]";
  }

  public static String which(double[] values)
  {
    return "double[]";
  }
}
