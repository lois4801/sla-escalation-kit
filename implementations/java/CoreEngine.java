// Priority SLA Breach & Multi-Tier Escalation Engine — Java 21 Reference Implementation (sla-escalation-kit)
public final class CoreEngine {
    public static final class TokenBucket {
        private double tokens;
        private final double capacity;
        private final double refillPerSec;
        private double lastSec;

        public TokenBucket(double capacity, double refillPerSec, double nowSec) {
            this.tokens = capacity;
            this.capacity = capacity;
            this.refillPerSec = refillPerSec;
            this.lastSec = nowSec;
        }

        public boolean consume(double cost, double nowSec) {
            double elapsed = Math.max(0.0, nowSec - lastSec);
            tokens = Math.min(capacity, tokens + elapsed * refillPerSec);
            lastSec = nowSec;
            if (tokens >= cost) {
                tokens -= cost;
                return true;
            }
            return false;
        }
    }

    public static double computeBackoffMs(int attempt, double baseMs, double capMs) {
        return Math.min(capMs, baseMs * Math.pow(2.0, Math.max(0, attempt)));
    }

    public static String evaluateSlaLevel(double elapsedMs, double targetMs) {
        if (elapsedMs > targetMs) return "BREACH";
        if (elapsedMs >= targetMs * 0.8) return "WARN";
        return "OK";
    }

    public static double haversineKm(double lat1, double lon1, double lat2, double lon2) {
        double dLat = Math.toRadians(lat2 - lat1);
        double dLon = Math.toRadians(lon2 - lon1);
        double a = Math.pow(Math.sin(dLat / 2.0), 2)
            + Math.cos(Math.toRadians(lat1)) * Math.cos(Math.toRadians(lat2)) * Math.pow(Math.sin(dLon / 2.0), 2);
        return 6371.0 * 2.0 * Math.atan2(Math.sqrt(a), Math.sqrt(1.0 - a));
    }
}
