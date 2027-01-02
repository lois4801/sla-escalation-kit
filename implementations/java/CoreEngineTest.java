public final class CoreEngineTest {
    private static void check(boolean cond, String msg) {
        if (!cond) throw new AssertionError(msg);
    }

    public static void main(String[] args) {
        var b = new CoreEngine.TokenBucket(4, 2, 0);
        check(b.consume(3, 0) && !b.consume(2, 0) && b.consume(2, 1), "token bucket failed");
        check(CoreEngine.computeBackoffMs(0, 100, 500) == 100.0 && CoreEngine.computeBackoffMs(5, 100, 500) == 500.0, "backoff failed");
        check("OK".equals(CoreEngine.evaluateSlaLevel(50, 200)) && "BREACH".equals(CoreEngine.evaluateSlaLevel(250, 200)), "SLA failed");
        double km = CoreEngine.haversineKm(44.6488, -63.5752, 43.6532, -79.3832);
        check(km > 1200 && km < 1350, "haversine failed");
        System.out.println("Java CoreEngineTest passed (4/4)");
    }
}
