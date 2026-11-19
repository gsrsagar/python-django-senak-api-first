from django.contrib import admin

from blog.models import Post
from blog.models import Author
from blog.models import Book

# Register your models here.
admin.site.register(Post)
admin.site.register(Author)
admin.site.register(Book)
