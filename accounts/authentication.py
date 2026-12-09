from rest_framework import authentication, exceptions

from accounts.models import User
from accounts.tokens import decode_and_validate_token
import accounts.schema  # noqa: F401 - register OpenAPI Bearer scheme


class JWTAuthentication(authentication.BaseAuthentication):
    """Custom OAuth2 Bearer JWT authentication for Django REST Framework."""

    keyword = 'Bearer'

    def authenticate(self, request):
        auth_header = authentication.get_authorization_header(request).decode('utf-8')
        if not auth_header:
            return None

        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != self.keyword.lower():
            raise exceptions.AuthenticationFailed('Invalid Authorization header format. Expected: Bearer <token>.')

        token = parts[1]
        try:
            payload = decode_and_validate_token(token, expected_type='access')
        except ValueError as exc:
            raise exceptions.AuthenticationFailed(str(exc)) from exc

        user_id = payload.get('user_id')
        try:
            user = User.objects.get(id=user_id, is_active=True)
        except User.DoesNotExist as exc:
            raise exceptions.AuthenticationFailed('User not found or inactive.') from exc

        return (user, payload)

    def authenticate_header(self, request) -> str:
        return self.keyword
