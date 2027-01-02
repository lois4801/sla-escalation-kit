// Priority SLA Breach & Multi-Tier Escalation Engine — TypeScript Reference Implementation (sla-escalation-kit)

export type BreakerState = "CLOSED" | "OPEN" | "HALF_OPEN";

export interface TokenBucketState {
  tokens: number;
  capacity: number;
  refillPerSec: number;
  lastSec: number;
}

export function createBucket(capacity = 12.0, refillPerSec = 4.0, nowSec = 0): TokenBucketState {
  return { tokens: capacity, capacity, refillPerSec, lastSec: nowSec };
}

export function consumeToken(bucket: TokenBucketState, cost: number, nowSec: number): boolean {
  const elapsed = Math.max(0, nowSec - bucket.lastSec);
  bucket.tokens = Math.min(bucket.capacity, bucket.tokens + elapsed * bucket.refillPerSec);
  bucket.lastSec = nowSec;
  if (bucket.tokens >= cost) {
    bucket.tokens -= cost;
    return true;
  }
  return false;
}

export function computeBackoffMs(attempt: number, baseMs = 120.0, capMs = 10000): number {
  const safeAttempt = Math.max(0, Math.floor(attempt));
  return Math.min(capMs, baseMs * Math.pow(2, safeAttempt));
}

export function evaluateSlaLevel(elapsedMs: number, targetMs = 180.0): "OK" | "WARN" | "BREACH" {
  if (elapsedMs > targetMs) return "BREACH";
  if (elapsedMs >= targetMs * 0.8) return "WARN";
  return "OK";
}

export function haversineKm(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const toRad = (deg: number) => (deg * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLon = toRad(lon2 - lon1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
  return 6371 * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

export class CircuitBreaker {
  private failures = 0;
  private state: BreakerState = "CLOSED";
  private readonly threshold: number;

  constructor(threshold = 2) {
    this.threshold = threshold;
  }

  getState(): BreakerState {
    return this.state;
  }

  recordFailure(): BreakerState {
    this.failures += 1;
    if (this.failures >= this.threshold) this.state = "OPEN";
    return this.state;
  }

  recordSuccess(): BreakerState {
    this.failures = 0;
    this.state = "CLOSED";
    return this.state;
  }

  halfOpen(): BreakerState {
    if (this.state === "OPEN") this.state = "HALF_OPEN";
    return this.state;
  }
}
