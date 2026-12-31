public class Target implements Comparable<Target>
{
  @Override
  public int compareTo(Target other)
  {
    throw new IllegalStateException("my own message");
  }
}
