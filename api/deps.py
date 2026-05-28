from typing import Optional

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from cache.redis_client import get_redis_client
from services.auth_service import decode_token
from services.rate_limiter import RateLimiter

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> str:
    if credentials is None:
        raise HTTPException(status_code=401, detail='Not authenticated')
    username = decode_token(credentials.credentials, 'access')
    if not username:
        raise HTTPException(status_code=401, detail='Invalid or expired access token')
    return username


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> Optional[str]:
    if credentials is None:
        return None
    return decode_token(credentials.credentials, 'access')


def get_limiter(redis_client=Depends(get_redis_client)) -> RateLimiter:
    return RateLimiter(redis_client)


def rate_limit_books(
    request: Request,
    current_user: str = Depends(get_current_user),
    limiter: RateLimiter = Depends(get_limiter),
) -> None:
    """Auth check + authenticated rate limit (10 req/min) for books endpoints."""
    limiter.check(current_user, is_authenticated=True)


def rate_limit_public(
    request: Request,
    user: Optional[str] = Depends(get_optional_user),
    limiter: RateLimiter = Depends(get_limiter),
) -> None:
    """Anonymous rate limit (2 req/min) for public endpoints; authenticated gets 10 req/min."""
    identity = user or (request.client.host if request.client else '127.0.0.1')
    limiter.check(identity, is_authenticated=user is not None)

