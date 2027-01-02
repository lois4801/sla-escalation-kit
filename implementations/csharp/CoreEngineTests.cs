using Xunit;

namespace SlaEscalationKit;

public sealed class CoreEngineTests
{
    [Fact]
    public void TokenBucketRefillsCorrectly()
    {
        var bucket = new TokenBucket(4, 2, 0);
        Assert.True(bucket.Consume(3, 0));
        Assert.False(bucket.Consume(2, 0));
        Assert.True(bucket.Consume(2, 1));
    }

    [Fact]
    public void BackoffRespectsCap()
    {
        Assert.Equal(100.0, CoreEngine.ComputeBackoffMs(0, 100.0, 500.0));
        Assert.Equal(500.0, CoreEngine.ComputeBackoffMs(5, 100.0, 500.0));
    }

    [Fact]
    public void SlaLevelClassifiesBreach()
    {
        Assert.Equal("OK", CoreEngine.EvaluateSlaLevel(50.0, 200.0));
        Assert.Equal("BREACH", CoreEngine.EvaluateSlaLevel(250.0, 200.0));
    }

    [Fact]
    public void HaversineComputesDistance()
    {
        var km = CoreEngine.HaversineKm(44.6488, -63.5752, 43.6532, -79.3832);
        Assert.InRange(km, 1200.0, 1350.0);
    }
}
