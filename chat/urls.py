from django.urls import path
from . import views

urlpatterns = [
    path('', views.chat_list, name='chat_list'),
    path('<str:username>/', views.conversation, name='conversation'),
]
