/* Priority SLA Breach & Multi-Tier Escalation Engine — C11 Reference Implementation (sla-escalation-kit) */
#include <math.h>

typedef struct {
    double tokens;
    double capacity;
    double refill_per_sec;
    double last_sec;
} TokenBucket;

int bucket_consume(TokenBucket *b, double cost, double now_sec) {
    double elapsed = now_sec > b->last_sec ? (now_sec - b->last_sec) : 0.0;
    double refilled = b->tokens + elapsed * b->refill_per_sec;
    b->tokens = refilled < b->capacity ? refilled : b->capacity;
    b->last_sec = now_sec;
    if (b->tokens >= cost) {
        b->tokens -= cost;
        return 1;
    }
    return 0;
}

double compute_backoff_ms(int attempt, double base_ms, double cap_ms) {
    if (attempt < 0) attempt = 0;
    double v = base_ms * pow(2.0, (double)attempt);
    return v < cap_ms ? v : cap_ms;
}

int evaluate_sla_level(double elapsed_ms, double target_ms) {
    if (elapsed_ms > target_ms) return 2;
    if (elapsed_ms >= target_ms * 0.8) return 1;
    return 0;
}

double haversine_km(double lat1, double lon1, double lat2, double lon2) {
    const double pi = 3.14159265358979323846;
    double dlat = (lat2 - lat1) * pi / 180.0;
    double dlon = (lon2 - lon1) * pi / 180.0;
    double a = pow(sin(dlat / 2.0), 2) + cos(lat1 * pi / 180.0) * cos(lat2 * pi / 180.0) * pow(sin(dlon / 2.0), 2);
    return 6371.0 * 2.0 * atan2(sqrt(a), sqrt(1.0 - a));
}
