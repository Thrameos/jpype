public class Source
{
  public interface I
  {
    default String toString(int x) { return "I.toString(int)"; }

    default int hashCode(int seed) { return 42; }

    default boolean equals(String s) { return true; }

    default String name(int x) { return "I.name(int)"; }
  }

  public static class Impl implements I
  {
    public String toString() { return "impl"; }
  }

  public static I publicClass() { return new Impl(); }

  public static I anonymousClass()
  {
    return new I()
    {
      public String toString() { return "impl"; }
    };
  }
}
