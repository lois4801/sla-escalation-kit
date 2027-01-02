// Priority SLA Breach & Multi-Tier Escalation Engine — C# / .NET 8 Reference Implementation (sla-escalation-kit)
namespace SlaEscalationKit;

public sealed class TokenBucket
{
    private double _tokens;
    private readonly double _capacity;
    private readonly double _refillPerSec;
    private double _lastSec;

    public TokenBucket(double capacity = 12.0, double refillPerSec = 4.0, double nowSec = 0.0)
    {
        _tokens = capacity;
        _capacity = capacity;
        _refillPerSec = refillPerSec;
        _lastSec = nowSec;
    }

    public bool Consume(double cost, double nowSec)
    {
        var elapsed = Math.Max(0.0, nowSec - _lastSec);
        _tokens = Math.Min(_capacity, _tokens + elapsed * _refillPerSec);
        _lastSec = nowSec;
        if (_tokens >= cost)
        {
            _tokens -= cost;
            return true;
        }
        return false;
    }
}

public static class CoreEngine
{
    public static double ComputeBackoffMs(int attempt, double baseMs = 120.0, double capMs = 10000.0) =>
        Math.Min(capMs, baseMs * Math.Pow(2.0, Math.Max(0, attempt)));

    public static string EvaluateSlaLevel(double elapsedMs, double targetMs = 180.0) =>
        elapsedMs > targetMs ? "BREACH" : elapsedMs >= targetMs * 0.8 ? "WARN" : "OK";

    public static double HaversineKm(double lat1, double lon1, double lat2, double lon2)
    {
        static double ToRad(double deg) => deg * Math.PI / 180.0;
        var dLat = ToRad(lat2 - lat1);
        var dLon = ToRad(lon2 - lon1);
        var a = Math.Pow(Math.Sin(dLat / 2.0), 2) +
                Math.Cos(ToRad(lat1)) * Math.Cos(ToRad(lat2)) * Math.Pow(Math.Sin(dLon / 2.0), 2);
        return 6371.0 * 2.0 * Math.Atan2(Math.Sqrt(a), Math.Sqrt(1.0 - a));
    }
}
