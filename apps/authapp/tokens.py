import uuid
from datetime import datetime, timezone, timedelta

import jwt
from django.conf import settings


def _now():
    return datetime.now(tz=timezone.utc)


def generate_access_token(user) -> str:
    now = _now()
    payload = {
        'sub': str(user.id),
        'email': user.email,
        'type': 'access',
        'jti': str(uuid.uuid4()),
        'iat': now,
        'exp': now + timedelta(minutes=settings.JWT_ACCESS_TOKEN_LIFETIME_MINUTES),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def generate_refresh_token(user) -> str:
    now = _now()
    payload = {
        'sub': str(user.id),
        'email': user.email,
        'type': 'refresh',
        'jti': str(uuid.uuid4()),
        'iat': now,
        'exp': now + timedelta(days=settings.JWT_REFRESH_TOKEN_LIFETIME_DAYS),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    """Decode and verify a JWT. Raises jwt.PyJWTError subclasses on failure."""
    return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])


def is_blacklisted(jti: str) -> bool:
    from apps.authapp.models import TokenBlacklist
    return TokenBlacklist.objects.filter(jti=jti).exists()


def blacklist_token(jti: str, user, expires_at: datetime) -> None:
    from apps.authapp.models import TokenBlacklist
    TokenBlacklist.objects.get_or_create(
        jti=jti,
        defaults={'user': user, 'expires_at': expires_at},
    )
