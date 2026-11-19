from django.db import models

# Create your models here.


class Post(models.Model):
    title = models.CharField(max_length=100)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class Author(models.Model):
    id = models.AutoField(primary_key=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)

    def __str__(self):
        return self.first_name + ' ' + self.last_name


class Book(models.Model):
    id = models.AutoField(primary_key=True)
    title = models.CharField(max_length=100)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    author = models.ForeignKey(Author, on_delete=models.CASCADE)

# Create table Author(
#   id int primary key,
#   first_name varchar(100),
#   last_name varachar(100))
#
# Create table book (
#   id int primary key,
#   title varachar(100),
#   countent CHAR,
#   created_at datetime,
#   author_id int ,
#   foreign key(author_id) reference Author(id)
# )
#
#
#
#
