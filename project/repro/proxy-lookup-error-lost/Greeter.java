public interface Greeter
{
  int required();

  default int answer()
  {
    return 7;
  }
}
