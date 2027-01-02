import test from "node:test";
import assert from "node:assert/strict";
import { createBucket, consumeToken, computeBackoffMs, evaluateSlaLevel, haversineKm, CircuitBreaker } from "./index.ts";

test("token bucket enforces capacity and refills over time", () => {
  const b = createBucket(4, 2, 0);
  assert.equal(consumeToken(b, 3, 0), true);
  assert.equal(consumeToken(b, 2, 0), false);
  assert.equal(consumeToken(b, 2, 1), true);
});

test("exponential backoff doubles and respects cap", () => {
  assert.equal(computeBackoffMs(0, 100, 500), 100);
  assert.equal(computeBackoffMs(2, 100, 500), 400);
  assert.equal(computeBackoffMs(5, 100, 500), 500);
});

test("circuit breaker opens at threshold and resets on success", () => {
  const cb = new CircuitBreaker(2);
  assert.equal(cb.recordFailure(), "CLOSED");
  assert.equal(cb.recordFailure(), "OPEN");
  assert.equal(cb.halfOpen(), "HALF_OPEN");
  assert.equal(cb.recordSuccess(), "CLOSED");
});

test("SLA evaluator and haversine distance compute accurate values", () => {
  assert.equal(evaluateSlaLevel(50, 200), "OK");
  assert.equal(evaluateSlaLevel(170, 200), "WARN");
  assert.equal(evaluateSlaLevel(250, 200), "BREACH");
  const km = haversineKm(44.6488, -63.5752, 43.6532, -79.3832);
  assert.ok(km > 1200 && km < 1350);
});
