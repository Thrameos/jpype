public class Harness
{
  public static boolean[] poke_boolean(boolean[] a)
  {
    a[0] = false;
    return a;
  }

  public static byte[] poke_byte(byte[] a)
  {
    a[0] = (byte) 9;
    return a;
  }

  public static char[] poke_char(char[] a)
  {
    a[0] = 'z';
    return a;
  }

  public static short[] poke_short(short[] a)
  {
    a[0] = (short) 9;
    return a;
  }

  public static int[] poke_int(int[] a)
  {
    a[0] = 9;
    return a;
  }

  public static long[] poke_long(long[] a)
  {
    a[0] = 9L;
    return a;
  }

  public static float[] poke_float(float[] a)
  {
    a[0] = 9f;
    return a;
  }

  public static double[] poke_double(double[] a)
  {
    a[0] = 9d;
    return a;
  }

  public static String[] poke_String(String[] a)
  {
    a[0] = "z";
    return a;
  }

  public static Object[] poke_Object(Object[] a)
  {
    a[0] = "z";
    return a;
  }

  public static Integer[] poke_Integer(Integer[] a)
  {
    a[0] = 9;
    return a;
  }

  public static Long[] poke_Long(Long[] a)
  {
    a[0] = 9L;
    return a;
  }

  public static Double[] poke_Double(Double[] a)
  {
    a[0] = 9d;
    return a;
  }

  public static Character[] poke_Character(Character[] a)
  {
    a[0] = 'z';
    return a;
  }

  public static Boolean[] poke_Boolean(Boolean[] a)
  {
    a[0] = false;
    return a;
  }

  public static String f(int[] a)
  {
    String seen = "int[] " + java.util.Arrays.toString(a);
    a[0] = 99;
    return seen;
  }

  public static String f(Object a)
  {
    return "Object";
  }

  public static String g(int[] a, Object b)
  {
    return "g(int[], Object)";
  }

  public static String g(Object a, long b)
  {
    return "g(Object, long)";
  }
}
