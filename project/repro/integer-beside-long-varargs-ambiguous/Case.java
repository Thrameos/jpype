public class Case {
    public static class B {
        public static String f(Integer a) { return "Integer"; }

        public static String f(long... a) { return "long..."; }
    }

    public static String javaSmall() { return B.f(2); }

    public static String javaLarge() { return B.f(1L << 40); }
}
