from rest_framework import serializers

from courses.models import Course


class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ('id', 'course_name', 'price', 'duration', 'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at')
