public class Case {
    public static class A {
        public static String f(long... a) { return "long..."; }
        public static String f(double... a) { return "double..."; }
    }

    public static String javaNone() { return A.f(); }

    public static String javaOne() { return A.f(1); }
}
