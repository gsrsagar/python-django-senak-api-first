from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole
from courses.serializers import CourseSerializer
from courses.services import CourseService


class CourseListCreateView(APIView):
    """List all courses or create a new course (ADMIN role only)."""

    permission_classes = (IsAdminRole,)
    service = CourseService()

    @extend_schema(responses=CourseSerializer(many=True))
    def get(self, request):
        courses = self.service.list_courses()
        serializer = CourseSerializer(courses, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

   

    @extend_schema(request=CourseSerializer, responses=CourseSerializer)
    def post(self, request):
        serializer = CourseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        course = self.service.create_course(serializer.validated_data)
        return Response(CourseSerializer(course).data, status=status.HTTP_201_CREATED)


class CourseDetailView(APIView):
    """Retrieve, update, or delete a course by ID (ADMIN role only)."""

    permission_classes = (IsAdminRole,)
    service = CourseService()

    @extend_schema(responses=CourseSerializer)
    def get(self, request, course_id: int):
        course = self.service.get_course(course_id)
        return Response(CourseSerializer(course).data, status=status.HTTP_200_OK)

    @extend_schema(request=CourseSerializer, responses=CourseSerializer)
    def put(self, request, course_id: int):
        serializer = CourseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        course = self.service.update_course(course_id, serializer.validated_data, partial=False)
        return Response(CourseSerializer(course).data, status=status.HTTP_200_OK)

    @extend_schema(request=CourseSerializer, responses=CourseSerializer)
    def patch(self, request, course_id: int):
        serializer = CourseSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        course = self.service.update_course(course_id, serializer.validated_data, partial=True)
        return Response(CourseSerializer(course).data, status=status.HTTP_200_OK)

    def delete(self, request, course_id: int):
        self.service.delete_course(course_id)
        return Response(status=status.HTTP_204_NO_CONTENT)
