from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User


class AuthFlowTests(APITestCase):
    def setUp(self): # Arranage
        self.register_url = reverse('auth-register')
        self.login_url = reverse('auth-login')
        self.refresh_url = reverse('auth-refresh')
        self.logout_url = reverse('auth-logout')
        self.me_url = reverse('auth-me')
        self.delete_url = reverse('auth-delete')

    def test_register_hashes_and_salts_password(self):
        payload = {
            'username': 'alice',
            'email': 'alice@example.com',
            'password': 'StrongPassword123!',
            'role': 'USER',
        }
        response = self.client.post(self.register_url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('access_token', response.data)
        self.assertIn('refresh_token', response.data)
        self.assertEqual(response.data['token_type'], 'Bearer')

        user = User.objects.get(username='alice')
        self.assertNotEqual(user.password, 'StrongPassword123!')
        self.assertTrue(user.password.startswith('pbkdf2_sha256$'))
        self.assertTrue(user.check_password('StrongPassword123!'))

    def test_login_refresh_logout_and_delete_account(self):
        User.objects.create_user(
            username='bob',
            email='bob@example.com',
            password='BobPassword123!',
            role='USER',
        )

        # Login
        login_res = self.client.post(
            self.login_url,
            {'username': 'bob', 'password': 'BobPassword123!'},
            format='json',
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        access_token = login_res.data['access_token']
        refresh_token = login_res.data['refresh_token']

        # Access protected /me/
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        me_res = self.client.get(self.me_url)
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        self.assertEqual(me_res.data['username'], 'bob')

        # Refresh token
        refresh_res = self.client.post(
            self.refresh_url,
            {'refresh_token': refresh_token},
            format='json',
        )
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        new_access = refresh_res.data['access_token']
        new_refresh = refresh_res.data['refresh_token']

        # Logout
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {new_access}')
        logout_res = self.client.post(
            self.logout_url,
            {'refresh_token': new_refresh},
            format='json',
        )
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)

        # Blacklisted access token should be rejected
        me_after_logout = self.client.get(self.me_url)
        self.assertEqual(me_after_logout.status_code, status.HTTP_401_UNAUTHORIZED)

        # Login again and delete account
        login_res_2 = self.client.post(
            self.login_url,
            {'username': 'bob', 'password': 'BobPassword123!'},
            format='json',
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_res_2.data['access_token']}")
        delete_res = self.client.delete(self.delete_url)
        self.assertEqual(delete_res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(User.objects.filter(username='bob').exists())

    def test_models_tokens_auth_schema_and_error_paths(self):
        from datetime import datetime, timedelta, timezone as dt_timezone
        import jwt
        from django.conf import settings
        from accounts.models import BlacklistedToken
        from accounts.schema import JWTAuthenticationScheme
        from accounts.tokens import (
            blacklist_token,
            create_access_token,
            create_refresh_token,
            decode_and_validate_token,
        )

        # UserManager validation errors & create_superuser & __str__
        with self.assertRaises(ValueError):
            User.objects.create_user(username='', email='a@b.com', password='pw')
        with self.assertRaises(ValueError):
            User.objects.create_user(username='u', email='', password='pw')
        with self.assertRaises(ValueError):
            User.objects.create_user(username='u', email='a@b.com', password=None)

        su = User.objects.create_superuser(username='su', email='su@example.com', password='SuPassword123!')
        self.assertEqual(str(su), 'su (ADMIN)')

        # JWTAuthenticationScheme
        scheme = JWTAuthenticationScheme(target=None)
        self.assertEqual(scheme.get_security_definition(None)['scheme'], 'bearer')

        # Token errors: expired, invalid, wrong type
        expired_payload = {
            'token_type': 'access',
            'user_id': su.id,
            'jti': 'expired-jti',
            'exp': int((datetime.now(dt_timezone.utc) - timedelta(minutes=5)).timestamp()),
        }
        expired_tok = jwt.encode(expired_payload, settings.SECRET_KEY, algorithm='HS256')
        with self.assertRaises(ValueError):
            decode_and_validate_token(expired_tok, expected_type='access')
        with self.assertRaises(ValueError):
            decode_and_validate_token('not-a-jwt', expected_type='access')

        refresh_tok = create_refresh_token(su)
        with self.assertRaises(ValueError):
            decode_and_validate_token(refresh_tok, expected_type='access')

        # blacklist_token error paths & BlacklistedToken.__str__
        with self.assertRaises(ValueError):
            blacklist_token('bad-token', su)
        with self.assertRaises(ValueError):
            blacklist_token(refresh_tok, su, expected_type='access')
        malformed_tok = jwt.encode({'token_type': 'access'}, settings.SECRET_KEY, algorithm='HS256')
        with self.assertRaises(ValueError):
            blacklist_token(malformed_tok, su)

        blacklist_token(refresh_tok, su, expected_type='refresh')
        bt = BlacklistedToken.objects.first()
        self.assertIn('refresh:', str(bt))

        # Invalid login
        bad_login = self.client.post(self.login_url, {'username': 'su', 'password': 'wrong'}, format='json')
        self.assertEqual(bad_login.status_code, status.HTTP_401_UNAUTHORIZED)

        # Invalid refresh & refresh for inactive user
        bad_refresh = self.client.post(self.refresh_url, {'refresh_token': 'bad'}, format='json')
        self.assertEqual(bad_refresh.status_code, status.HTTP_401_UNAUTHORIZED)

        su.is_active = False
        su.save()
        valid_refresh_for_inactive = create_refresh_token(su)
        inactive_refresh = self.client.post(
            self.refresh_url,
            {'refresh_token': valid_refresh_for_inactive},
            format='json',
        )
        self.assertEqual(inactive_refresh.status_code, status.HTTP_401_UNAUTHORIZED)

        # Invalid Authorization header & inactive user access token
        self.client.credentials(HTTP_AUTHORIZATION='Token abc')
        self.assertEqual(self.client.get(self.me_url).status_code, status.HTTP_401_UNAUTHORIZED)

        inactive_access = create_access_token(su)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {inactive_access}')
        self.assertEqual(self.client.get(self.me_url).status_code, status.HTTP_401_UNAUTHORIZED)

        # Logout error paths
        su.is_active = True
        su.save()
        active_access = create_access_token(su)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {active_access}')
        bad_logout = self.client.post(self.logout_url, {'refresh_token': 'invalid'}, format='json')
        self.assertEqual(bad_logout.status_code, status.HTTP_400_BAD_REQUEST)

        # Logout with valid refresh + invalid access token in header (branch coverage)
        from unittest.mock import patch
        valid_refresh_2 = create_refresh_token(su)
        with patch('accounts.views.blacklist_token', side_effect=[None, ValueError('bad access')]):
            ok_logout = self.client.post(self.logout_url, {'refresh_token': valid_refresh_2}, format='json')
            self.assertEqual(ok_logout.status_code, status.HTTP_200_OK)
