public class Target
{
  public static String asInteger(Integer v)
  {
    return "Integer";
  }

  public static String asLong(Long v)
  {
    return "Long";
  }

  public static String asDouble(Double v)
  {
    return "Double";
  }

  public static String asCharacter(Character v)
  {
    return "Character";
  }

  public static class Eq
  {
    public boolean equals(Integer v)
    {
      return true;
    }
  }

  public static boolean fromJava()
  {
    char c = 'c';
    return new Eq().equals(c);
  }
}
