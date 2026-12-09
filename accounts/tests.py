from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User


class AuthFlowTests(APITestCase):
    def setUp(self):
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
