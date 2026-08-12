from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class Bucket:
    timestamps: list[float] = field(default_factory=list)


class InMemoryRateLimiter:
    def __init__(self, per_minute: int, burst: int):
        self.per_minute = per_minute
        self.burst = burst
        self.buckets: dict[str, Bucket] = {}

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        bucket = self.buckets.setdefault(key, Bucket())
        cutoff = now - 60
        bucket.timestamps = [stamp for stamp in bucket.timestamps if stamp >= cutoff]
        limit = min(self.per_minute, self.burst)
        if len(bucket.timestamps) >= limit:
            return False
        bucket.timestamps.append(now)
        return True
