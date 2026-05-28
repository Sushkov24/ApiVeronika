import os
import time
import uuid

import redis
from fastapi import HTTPException

# Set DISABLE_RATE_LIMIT=1 to bypass all checks (e.g. for load testing)
_DISABLED = os.getenv('DISABLE_RATE_LIMIT', '').lower() in ('1', 'true', 'yes')

# (requests, window_seconds)
RATE_LIMITS = {
    'anonymous': (2, 60),
    'authenticated': (10, 60),
}


class RateLimiter:
    def __init__(self, redis_client: redis.Redis) -> None:
        self.redis = redis_client

    def check(self, identity: str, is_authenticated: bool) -> None:
        if _DISABLED:
            return
        limit_type = 'authenticated' if is_authenticated else 'anonymous'
        limit, period = RATE_LIMITS[limit_type]
        key = f'rate_limit:{identity}'

        now = time.time()
        window_start = now - period

        # Sliding window: remove entries older than the window
        self.redis.zremrangebyscore(key, 0, window_start)

        request_count = self.redis.zcard(key)

        if request_count >= limit:
            raise HTTPException(status_code=429, detail='Too many requests')

        # Record this request with a unique member so concurrent hits don't collide
        self.redis.zadd(key, {str(uuid.uuid4()): now})
        self.redis.expire(key, period)
