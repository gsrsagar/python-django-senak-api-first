from abc import ABC, abstractmethod
from typing import Iterable

from django.shortcuts import get_object_or_404

from courses.models import Course


class CourseServiceInterface(ABC):
    """Service interface defining Course business operations."""

    @abstractmethod
    def list_courses(self) -> Iterable[Course]:
        pass

    @abstractmethod
    def get_course(self, course_id: int) -> Course:
        pass

    @abstractmethod
    def create_course(self, data: dict) -> Course:
        pass

    @abstractmethod
    def update_course(self, course_id: int, data: dict, partial: bool = False) -> Course:
        pass

    @abstractmethod
    def delete_course(self, course_id: int) -> None:
        pass


class CourseService(CourseServiceInterface):
    """Concrete Course service using Django ORM queries."""

    def list_courses(self) -> Iterable[Course]:
        return Course.objects.all()

    def get_course(self, course_id: int) -> Course:
        return get_object_or_404(Course, id=course_id)

    def create_course(self, data: dict) -> Course:
        return Course.objects.create(
            course_name=data['course_name'],
            price=data['price'],
            duration=data['duration'],
        )

    def update_course(self, course_id: int, data: dict, partial: bool = False) -> Course:
        course = self.get_course(course_id)
        fields = ('course_name', 'price', 'duration')
        for field in fields:
            if field in data:
                setattr(course, field, data[field])
            elif not partial:
                raise ValueError(f'Missing required field: {field}')
        course.save()
        return course

    def delete_course(self, course_id: int) -> None:
        course = self.get_course(course_id)
        course.delete()
