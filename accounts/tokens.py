from datetime import datetime, timedelta, timezone as dt_timezone
import uuid

import jwt
from django.conf import settings
from django.utils import timezone

from accounts.models import BlacklistedToken, User


def _get_jwt_settings() -> dict:
    return getattr(settings, 'JWT_AUTH', {})


def create_access_token(user: User) -> str:
    """Create a signed JWT access token for the given user."""
    jwt_settings = _get_jwt_settings()
    lifetime_minutes = jwt_settings.get('ACCESS_TOKEN_LIFETIME_MINUTES', 15)
    algorithm = jwt_settings.get('ALGORITHM', 'HS256')

    now = datetime.now(dt_timezone.utc)
    exp = now + timedelta(minutes=lifetime_minutes)

    payload = {
        'token_type': 'access',
        'sub': str(user.id),
        'user_id': user.id,
        'username': user.username,
        'email': user.email,
        'role': user.role,
        'jti': str(uuid.uuid4()),
        'iat': int(now.timestamp()),
        'exp': int(exp.timestamp()),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=algorithm)


def create_refresh_token(user: User) -> str:
    """Create a signed JWT refresh token for the given user."""
    jwt_settings = _get_jwt_settings()
    lifetime_days = jwt_settings.get('REFRESH_TOKEN_LIFETIME_DAYS', 7)
    algorithm = jwt_settings.get('ALGORITHM', 'HS256')

    now = datetime.now(dt_timezone.utc)
    exp = now + timedelta(days=lifetime_days)

    payload = {
        'token_type': 'refresh',
        'sub': str(user.id),
        'user_id': user.id,
        'jti': str(uuid.uuid4()),
        'iat': int(now.timestamp()),
        'exp': int(exp.timestamp()),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=algorithm)


def create_token_pair(user: User) -> dict:
    """Create an OAuth2-compatible Bearer access & refresh token pair."""
    jwt_settings = _get_jwt_settings()
    lifetime_minutes = jwt_settings.get('ACCESS_TOKEN_LIFETIME_MINUTES', 15)
    return {
        'access_token': create_access_token(user),
        'refresh_token': create_refresh_token(user),
        'token_type': 'Bearer',
        'expires_in': lifetime_minutes * 60,
    }


def decode_and_validate_token(token: str, expected_type: str = 'access') -> dict:
    """Decode, verify signature/expiration, and check blacklist for a JWT token."""
    jwt_settings = _get_jwt_settings()
    algorithm = jwt_settings.get('ALGORITHM', 'HS256')

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[algorithm])
    except jwt.ExpiredSignatureError as exc:
        raise ValueError('Token has expired.') from exc
    except jwt.InvalidTokenError as exc:
        raise ValueError('Invalid token.') from exc

    if payload.get('token_type') != expected_type:
        raise ValueError(f'Invalid token type. Expected {expected_type}.')

    jti = payload.get('jti')
    if not jti or BlacklistedToken.objects.filter(jti=jti).exists():
        raise ValueError('Token has been revoked.')

    return payload


def blacklist_token(token: str, user: User, expected_type: str | None = None) -> None:
    """Revoke a JWT token by storing its JTI in the BlacklistedToken table."""
    jwt_settings = _get_jwt_settings()
    algorithm = jwt_settings.get('ALGORITHM', 'HS256')

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[algorithm])
    except jwt.InvalidTokenError as exc:
        raise ValueError('Invalid or expired token.') from exc

    token_type = payload.get('token_type', '')
    if expected_type and token_type != expected_type:
        raise ValueError(f'Invalid token type. Expected {expected_type}.')

    jti = payload.get('jti')
    exp_ts = payload.get('exp')
    if not jti or not exp_ts:
        raise ValueError('Malformed token payload.')

    expires_at = datetime.fromtimestamp(exp_ts, tz=dt_timezone.utc)
    BlacklistedToken.objects.get_or_create(
        jti=jti,
        defaults={
            'token_type': token_type,
            'user': user,
            'blacklisted_at': timezone.now(),
            'expires_at': expires_at,
        },
    )
