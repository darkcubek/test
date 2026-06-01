from datetime import datetime, timezone

import jwt
from django.contrib.auth import get_user_model
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed


class EmailAuthBackend:
    """Django authentication backend: looks up users by email."""

    def authenticate(self, request, email=None, password=None, **kwargs):
        User = get_user_model()
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return None
        if user.check_password(password) and user.is_active:
            return user
        return None

    def get_user(self, user_id):
        User = get_user_model()
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None


class JWTAuthentication(BaseAuthentication):
    """DRF authentication class that validates Bearer JWT tokens."""

    def authenticate(self, request):
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return None

        raw_token = auth_header.split(' ', 1)[1].strip()

        # Import here to avoid circular imports at module load time
        from apps.authapp.tokens import decode_token, is_blacklisted

        try:
            payload = decode_token(raw_token)
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed('Token has expired.')
        except jwt.PyJWTError:
            raise AuthenticationFailed('Invalid token.')

        if payload.get('type') != 'access':
            raise AuthenticationFailed('Expected access token.')

        jti = payload.get('jti')
        if is_blacklisted(jti):
            raise AuthenticationFailed('Token has been revoked.')

        User = get_user_model()
        user = User.objects.filter(id=payload['sub'], is_active=True).first()
        if not user:
            raise AuthenticationFailed('User not found or deactivated.')

        if user.invalidate_before is not None:
            iat = datetime.fromtimestamp(payload['iat'], tz=timezone.utc)
            if iat <= user.invalidate_before:
                raise AuthenticationFailed('Session has been invalidated.')

        return (user, payload)

    def authenticate_header(self, request):
        return 'Bearer'
