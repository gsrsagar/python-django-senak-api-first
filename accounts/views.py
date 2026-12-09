from django.contrib.auth import authenticate
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.serializers import (
    LoginSerializer,
    LogoutSerializer,
    RefreshTokenSerializer,
    RegisterSerializer,
    UserSerializer,
)
from accounts.tokens import blacklist_token, create_token_pair, decode_and_validate_token


class RegisterView(APIView):
    """Create a new user account with salted/hashed password and return JWT tokens."""

    permission_classes = (AllowAny,)
    authentication_classes = ()

    @extend_schema(request=RegisterSerializer, responses=UserSerializer)
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        tokens = create_token_pair(user)
        return Response(
            {
                'user': UserSerializer(user).data,
                **tokens,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """Authenticate user credentials and issue OAuth2 Bearer access & refresh tokens."""

    permission_classes = (AllowAny,)
    authentication_classes = ()

    @extend_schema(request=LoginSerializer)
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        username = serializer.validated_data['username']
        password = serializer.validated_data['password']
        user = authenticate(request, username=username, password=password)

        if user is None or not user.is_active:
            return Response(
                {'detail': 'Invalid username or password.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        tokens = create_token_pair(user)
        return Response(
            {
                'user': UserSerializer(user).data,
                **tokens,
            },
            status=status.HTTP_200_OK,
        )


class RefreshTokenView(APIView):
    """Validate refresh token and issue a new access/refresh token pair."""

    permission_classes = (AllowAny,)
    authentication_classes = ()

    @extend_schema(request=RefreshTokenSerializer)
    def post(self, request):
        serializer = RefreshTokenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        refresh_token = serializer.validated_data['refresh_token']

        try:
            payload = decode_and_validate_token(refresh_token, expected_type='refresh')
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_401_UNAUTHORIZED)

        try:
            user = User.objects.get(id=payload.get('user_id'), is_active=True)
        except User.DoesNotExist:
            return Response({'detail': 'User not found or inactive.'}, status=status.HTTP_401_UNAUTHORIZED)

        # Rotate refresh token by blacklisting the used one
        blacklist_token(refresh_token, user, expected_type='refresh')
        tokens = create_token_pair(user)
        return Response(tokens, status=status.HTTP_200_OK)


class LogoutView(APIView):
    """Revoke refresh token (and current access token if provided) on logout."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(request=LogoutSerializer)
    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        refresh_token = serializer.validated_data['refresh_token']

        try:
            blacklist_token(refresh_token, request.user, expected_type='refresh')
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        parts = auth_header.split()
        if len(parts) == 2 and parts[0].lower() == 'bearer':
            try:
                blacklist_token(parts[1], request.user, expected_type='access')
            except ValueError:
                pass

        return Response({'detail': 'Successfully logged out.'}, status=status.HTTP_200_OK)


class MeView(APIView):
    """Return the currently authenticated user's profile."""

    permission_classes = (IsAuthenticated,)

    @extend_schema(responses=UserSerializer)
    def get(self, request):
        return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)


class DeleteAccountView(APIView):
    """Delete the authenticated user's account."""

    permission_classes = (IsAuthenticated,)

    def delete(self, request):
        user = request.user
        user.delete()
        return Response({'detail': 'Account deleted successfully.'}, status=status.HTTP_204_NO_CONTENT)
