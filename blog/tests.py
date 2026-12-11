from django.contrib import admin
from django.test import RequestFactory, TestCase
from django.urls import resolve, reverse
from rest_framework import status
from rest_framework.test import APIClient

from accounts.models import User
from accounts.tokens import create_access_token
from blog.models import Author, Book, Post
from blog.serializers import BookSerializer, PostSerializer
from blog.views import (
    BookViewSet,
    HelloClassView,
    custom_response_view,
    hello_view,
    not_found_view,
)


class BlogEndToEndTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.factory = RequestFactory()
        self.user = User.objects.create_user(
            username='blog_user',
            email='blog@example.com',
            password='BlogPassword123!',
            role=User.Role.USER,
        )
        self.token = create_access_token(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')

        self.author = Author.objects.create(first_name='Jane', last_name='Doe')
        self.post = Post.objects.create(title='First Post', content='Hello Django')
        self.book = Book.objects.create(
            title='Django Testing',
            content='End to end guide',
            author=self.author,
        )

    def test_models_and_admin_registration(self):
        self.assertEqual(str(self.post), 'First Post')
        self.assertEqual(str(self.author), 'Jane Doe')
        self.assertIn(Post, admin.site._registry)
        self.assertIn(Author, admin.site._registry)
        self.assertIn(Book, admin.site._registry)

    def test_serializers(self):
        post_data = PostSerializer(instance=self.post).data
        self.assertEqual(post_data['title'], 'First Post')
        book_data = BookSerializer(instance=self.book).data
        self.assertEqual(book_data['title'], 'Django Testing')

    def test_function_and_class_views(self):
        res_hello = self.client.get(reverse('post_list'))
        self.assertEqual(res_hello.status_code, 200)
        self.assertEqual(res_hello.content.decode(), 'Hello World')

        res_custom = self.client.get(reverse('home'))
        self.assertEqual(res_custom.status_code, 200)
        self.assertEqual(res_custom['Authorization'], '+91 9494948483')

        req = self.factory.get('/not-found/')
        res_404 = not_found_view(req)
        self.assertEqual(res_404.status_code, 404)

        res_cbv = HelloClassView.as_view()(self.factory.get('/hello-cbv/'))
        self.assertEqual(res_cbv.status_code, 200)
        self.assertEqual(res_cbv.content.decode(), 'Hello from a class-based view!')

    def test_book_viewset_crud_and_errors(self):
        list_url = reverse('book-list')
        self.assertEqual(resolve(list_url).func.view_class, BookViewSet)

        # GET list
        res_list = self.client.get(list_url)
        self.assertEqual(res_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_list.data), 1)

        # GET detail & 404
        detail_url = reverse('book-detail', kwargs={'pk': self.book.pk})
        res_detail = self.client.get(detail_url)
        self.assertEqual(res_detail.status_code, status.HTTP_200_OK)
        self.assertEqual(res_detail.data['title'], 'Django Testing')

        res_missing = self.client.get(reverse('book-detail', kwargs={'pk': 9999}))
        self.assertEqual(res_missing.status_code, status.HTTP_404_NOT_FOUND)

        # POST
        res_create = self.client.post(
            list_url,
            {'title': 'New Book', 'content': 'New content', 'author': self.author.pk},
            format='json',
        )
        self.assertEqual(res_create.status_code, status.HTTP_201_CREATED)

        # PUT valid, invalid, 404
        res_put = self.client.put(
            detail_url,
            {'title': 'Updated Book', 'content': 'Updated', 'author': self.author.pk},
            format='json',
        )
        self.assertEqual(res_put.status_code, status.HTTP_202_ACCEPTED)

        res_put_bad = self.client.put(detail_url, {'title': ''}, format='json')
        self.assertEqual(res_put_bad.status_code, status.HTTP_400_BAD_REQUEST)

        res_put_404 = self.client.put(
            reverse('book-detail', kwargs={'pk': 9999}),
            {'title': 'X', 'content': 'Y', 'author': self.author.pk},
            format='json',
        )
        self.assertEqual(res_put_404.status_code, status.HTTP_404_NOT_FOUND)

        # DELETE valid & 404
        res_del = self.client.delete(detail_url)
        self.assertEqual(res_del.status_code, status.HTTP_202_ACCEPTED)

        res_del_404 = self.client.delete(reverse('book-detail', kwargs={'pk': 9999}))
        self.assertEqual(res_del_404.status_code, status.HTTP_404_NOT_FOUND)
