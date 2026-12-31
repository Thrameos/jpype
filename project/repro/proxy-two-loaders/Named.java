public interface Named
{
  String name();

  static String use(Object o)
  {
    return ((Named) o).name();
  }
}
