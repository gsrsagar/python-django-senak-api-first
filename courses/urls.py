from django.urls import path

from courses.views import CourseDetailView, CourseListCreateView

urlpatterns = [
    path('', CourseListCreateView.as_view(), name='course-list-create'),
    path('<int:course_id>/', CourseDetailView.as_view(), name='course-detail'),
]
