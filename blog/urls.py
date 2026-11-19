from django.urls import path, include
from rest_framework.routers import DefaultRouter

from blog import views
from blog.views import PostViewSet, BookViewSet

router = DefaultRouter()

router.register(r'posts', PostViewSet)

#localhost:8000/apiblog/books
urlpatterns = [
    path('', views.hello_view, name='post_list'),
    path('create',views.custom_response_view,name='home'),
    path('books/', BookViewSet.as_view(), name='book-list'),
    path('books/<int:pk>', BookViewSet.as_view(), name='book-detail')
]
