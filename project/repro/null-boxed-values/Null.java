public class Null
{
  public static void main(String[] args)
  {
    Integer n = null;
    System.out.println("null == null2: " + (n == (Integer) null));
    try
    {
      System.out.println(n < 0);
    } catch (NullPointerException ex)
    {
      System.out.println("n < 0: NullPointerException");
    }
    try
    {
      int i = n;
      System.out.println(i);
    } catch (NullPointerException ex)
    {
      System.out.println("int i = n: NullPointerException");
    }
  }
}
