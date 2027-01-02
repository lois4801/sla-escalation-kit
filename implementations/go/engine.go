// Package slaescalation provides the Go implementation of Priority SLA Breach & Multi-Tier Escalation Engine.
package slaescalation

import "math"

type TokenBucket struct {
	Tokens       float64
	Capacity     float64
	RefillPerSec float64
	LastSec      float64
}

func NewTokenBucket(capacity, refillPerSec, nowSec float64) *TokenBucket {
	return &TokenBucket{Tokens: capacity, Capacity: capacity, RefillPerSec: refillPerSec, LastSec: nowSec}
}

func (b *TokenBucket) Consume(cost, nowSec float64) bool {
	elapsed := math.Max(0, nowSec-b.LastSec)
	b.Tokens = math.Min(b.Capacity, b.Tokens+elapsed*b.RefillPerSec)
	b.LastSec = nowSec
	if b.Tokens >= cost {
		b.Tokens -= cost
		return true
	}
	return false
}

func ComputeBackoffMs(attempt int, baseMs, capMs float64) float64 {
	if attempt < 0 {
		attempt = 0
	}
	return math.Min(capMs, baseMs*math.Pow(2, float64(attempt)))
}

func EvaluateSLALevel(elapsedMs, targetMs float64) string {
	if elapsedMs > targetMs {
		return "BREACH"
	}
	if elapsedMs >= targetMs*0.8 {
		return "WARN"
	}
	return "OK"
}

func HaversineKm(lat1, lon1, lat2, lon2 float64) float64 {
	toRad := func(d float64) float64 { return d * math.Pi / 180.0 }
	dLat := toRad(lat2 - lat1)
	dLon := toRad(lon2 - lon1)
	a := math.Pow(math.Sin(dLat/2), 2) + math.Cos(toRad(lat1))*math.Cos(toRad(lat2))*math.Pow(math.Sin(dLon/2), 2)
	return 6371.0 * 2.0 * math.Atan2(math.Sqrt(a), math.Sqrt(1-a))
}

type CircuitBreaker struct {
	Failures  int
	Threshold int
	State     string
}

func NewCircuitBreaker(threshold int) *CircuitBreaker {
	return &CircuitBreaker{Threshold: threshold, State: "CLOSED"}
}

func (c *CircuitBreaker) RecordFailure() string {
	c.Failures++
	if c.Failures >= c.Threshold {
		c.State = "OPEN"
	}
	return c.State
}

func (c *CircuitBreaker) RecordSuccess() string {
	c.Failures = 0
	c.State = "CLOSED"
	return c.State
}
