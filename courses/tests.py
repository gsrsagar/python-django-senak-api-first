from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from accounts.tokens import create_access_token


class CourseRBACTests(APITestCase):
    def setUp(self):
        self.list_create_url = reverse('course-list-create')
        self.admin_user = User.objects.create_user(
            username='admin_user',
            email='admin@example.com',
            password='AdminPassword123!',
            role=User.Role.ADMIN,
        )
        self.regular_user = User.objects.create_user(
            username='regular_user',
            email='user@example.com',
            password='UserPassword123!',
            role=User.Role.USER,
        )

    def test_unauthenticated_cannot_access_courses(self):
        res = self.client.get(self.list_create_url)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_regular_user_forbidden_from_courses(self):
        token = create_access_token(self.regular_user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        res = self.client.get(self.list_create_url)
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

        res_post = self.client.post(
            self.list_create_url,
            {'course_name': 'Python 101', 'price': '99.99', 'duration': '6 weeks'},
            format='json',
        )
        self.assertEqual(res_post.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_crud_courses(self):
        token = create_access_token(self.admin_user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

        # Create
        create_res = self.client.post(
            self.list_create_url,
            {'course_name': 'Django API Mastery', 'price': '149.50', 'duration': '8 weeks'},
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        course_id = create_res.data['id']

        # List
        list_res = self.client.get(self.list_create_url)
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 1)

        # Retrieve
        detail_url = reverse('course-detail', kwargs={'course_id': course_id})
        get_res = self.client.get(detail_url)
        self.assertEqual(get_res.status_code, status.HTTP_200_OK)
        self.assertEqual(get_res.data['course_name'], 'Django API Mastery')

        # Patch
        patch_res = self.client.patch(detail_url, {'price': '129.00'}, format='json')
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data['price'], '129.00')

        # Put (full update)
        put_res = self.client.put(
            detail_url,
            {'course_name': 'Django API Pro', 'price': '199.00', 'duration': '10 weeks'},
            format='json',
        )
        self.assertEqual(put_res.status_code, status.HTTP_200_OK)
        self.assertEqual(put_res.data['course_name'], 'Django API Pro')

        # Model __str__ & Service error/interface coverage
        from courses.models import Course
        from courses.services import CourseService, CourseServiceInterface

        course_obj = Course.objects.get(id=course_id)
        self.assertIn('Django API Pro', str(course_obj))

        service = CourseService()
        with self.assertRaises(ValueError):
            service.update_course(course_id, {'course_name': 'Only Name'}, partial=False)

        # Cover abstract interface methods
        self.assertIsNone(CourseServiceInterface.list_courses(service))
        self.assertIsNone(CourseServiceInterface.get_course(service, course_id))
        self.assertIsNone(CourseServiceInterface.create_course(service, {}))
        self.assertIsNone(CourseServiceInterface.update_course(service, course_id, {}))
        self.assertIsNone(CourseServiceInterface.delete_course(service, course_id))

        # Delete
        del_res = self.client.delete(detail_url)
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
