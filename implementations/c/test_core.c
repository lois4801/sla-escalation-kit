#include <assert.h>
#include <stdio.h>

typedef struct {
    double tokens;
    double capacity;
    double refill_per_sec;
    double last_sec;
} TokenBucket;

int bucket_consume(TokenBucket *b, double cost, double now_sec);
double compute_backoff_ms(int attempt, double base_ms, double cap_ms);
int evaluate_sla_level(double elapsed_ms, double target_ms);
double haversine_km(double lat1, double lon1, double lat2, double lon2);

int main(void) {
    TokenBucket b = {4.0, 4.0, 2.0, 0.0};
    assert(bucket_consume(&b, 3.0, 0.0) == 1);
    assert(bucket_consume(&b, 2.0, 0.0) == 0);
    assert(bucket_consume(&b, 2.0, 1.0) == 1);
    assert(compute_backoff_ms(0, 100.0, 500.0) == 100.0);
    assert(compute_backoff_ms(5, 100.0, 500.0) == 500.0);
    assert(evaluate_sla_level(50.0, 200.0) == 0 && evaluate_sla_level(220.0, 200.0) == 2);
    double km = haversine_km(44.6488, -63.5752, 43.6532, -79.3832);
    assert(km > 1200.0 && km < 1350.0);
    printf("C11 test_core passed (4/4)\n");
    return 0;
}
