from django.http import HttpResponse
from django.shortcuts import render
from django.views import View

from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Post, Book
from .serializers import PostSerializer, BookSerializer


# Create your views here.
class PostViewSet(viewsets.ModelViewSet):
    queryset = Post.objects.all() #ORM -POST -> Table
    serializer_class = PostSerializer


def hello_view(request):
    return HttpResponse("Hello World")

def custom_response_view(request):
    response = HttpResponse("This is a custom response.")
    response['Authorization'] = '+91 9494948483'
    return response

def not_found_view(request):
    return HttpResponse("Page not found!", status=404)

class HelloClassView(View):
    def get(self, request):
        return HttpResponse("Hello from a class-based view!")




class BookViewSet(APIView):
    def get(self, request,pk=None):
        if pk:
            try:
                book = Book.objects.get(pk=pk)
                serializer = BookSerializer(book)
                return Response(serializer.data)
            except Book.DoesNotExist:
                return Response({'message': 'Book does not exist!'},
                                status=status.HTTP_404_NOT_FOUND)
        else:
            books = Book.objects.all()
            serializer = BookSerializer(books, many=True)
            return Response(serializer.data)

    def post(self, request):
        serializer = BookSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)

    def put(self, request,pk=None):
        try:
            book = Book.objects.get(pk=pk)
            serializer = BookSerializer(book, data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_202_ACCEPTED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Book.DoesNotExist:
            return Response({'message': 'Book does not exist!'},status=status.HTTP_404_NOT_FOUND)

    def delete(self, request,pk=None):
        try:
            book = Book.objects.get(pk=pk)
            book.delete()
            return Response({'message': 'Book deleted!'},status=status.HTTP_202_ACCEPTED)
        except Book.DoesNotExist:
            return Response({'message': 'Book does not exist!'},status=status.HTTP_404_NOT_FOUND)