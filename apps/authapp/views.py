from datetime import datetime, timezone

import jwt
from django.contrib.auth import authenticate, get_user_model
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .tokens import (
    blacklist_token,
    decode_token,
    generate_access_token,
    generate_refresh_token,
    is_blacklisted,
)

User = get_user_model()


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        email = request.data.get('email', '').strip()
        password = request.data.get('password', '')

        if not email or not password:
            return Response({'detail': 'Email and password are required.'}, status=400)

        user = authenticate(request, email=email, password=password)
        if not user:
            return Response({'detail': 'Invalid credentials or account is inactive.'}, status=401)

        access = generate_access_token(user)
        refresh = generate_refresh_token(user)
        return Response({'access': access, 'refresh': refresh})


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        payload = request.auth
        jti = payload['jti']
        expires_at = datetime.fromtimestamp(payload['exp'], tz=timezone.utc)
        blacklist_token(jti, request.user, expires_at)
        return Response({'detail': 'Successfully logged out.'})


class RefreshView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        raw_refresh = request.data.get('refresh', '')
        if not raw_refresh:
            return Response({'detail': 'Refresh token is required.'}, status=400)

        try:
            payload = decode_token(raw_refresh)
        except jwt.ExpiredSignatureError:
            return Response({'detail': 'Refresh token has expired.'}, status=401)
        except jwt.PyJWTError:
            return Response({'detail': 'Invalid refresh token.'}, status=401)

        if payload.get('type') != 'refresh':
            return Response({'detail': 'Expected a refresh token.'}, status=401)

        if is_blacklisted(payload['jti']):
            return Response({'detail': 'Token has been revoked.'}, status=401)

        user = User.objects.filter(id=payload['sub'], is_active=True).first()
        if not user:
            return Response({'detail': 'User not found or deactivated.'}, status=401)

        if user.invalidate_before is not None:
            iat = datetime.fromtimestamp(payload['iat'], tz=timezone.utc)
            if iat <= user.invalidate_before:
                return Response({'detail': 'Session invalidated.'}, status=401)

        new_access = generate_access_token(user)
        return Response({'access': new_access})
