public class Main
{
  public static void main(String[] args) throws Exception
  {
    System.out.println(Extends.hello());
    System.out.println(Implements.hello());
    System.out.println(Hidden.hello());
    new Extends();
    new Implements();
    new Extends.Good();
    Class.forName("Extends");
    System.out.println("java ok");
  }
}
