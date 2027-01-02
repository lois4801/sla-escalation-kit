package slaescalation

import "testing"

func TestTokenBucket(t *testing.T) {
	b := NewTokenBucket(4, 2, 0)
	if !b.Consume(3, 0) || b.Consume(2, 0) || !b.Consume(2, 1) {
		t.Fatalf("unexpected token bucket behavior: %+v", b)
	}
}

func TestBackoff(t *testing.T) {
	if ComputeBackoffMs(0, 100, 500) != 100 || ComputeBackoffMs(5, 100, 500) != 500 {
		t.Fatal("backoff calculation failed")
	}
}

func TestCircuitBreaker(t *testing.T) {
	cb := NewCircuitBreaker(2)
	if cb.RecordFailure() != "CLOSED" || cb.RecordFailure() != "OPEN" || cb.RecordSuccess() != "CLOSED" {
		t.Fatalf("unexpected circuit state: %+v", cb)
	}
}

func TestSLAAndHaversine(t *testing.T) {
	if EvaluateSLALevel(50, 200) != "OK" || EvaluateSLALevel(170, 200) != "WARN" || EvaluateSLALevel(220, 200) != "BREACH" {
		t.Fatal("SLA classification mismatch")
	}
	km := HaversineKm(44.6488, -63.5752, 43.6532, -79.3832)
	if km < 1200 || km > 1350 {
		t.Fatalf("unexpected distance: %f", km)
	}
}
