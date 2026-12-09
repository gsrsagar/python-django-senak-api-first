from django.db import models
from django.utils import timezone


class Course(models.Model):
    """Course entity with name, price, and duration."""

    course_name = models.CharField(max_length=255)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    duration = models.CharField(max_length=100, help_text='e.g. 8 weeks, 40 hours')
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f'{self.course_name} (${self.price}, {self.duration})'
