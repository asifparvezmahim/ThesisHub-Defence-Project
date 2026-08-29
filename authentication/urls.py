from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('profile/<str:username>/', views.view_profile, name='view_profile'),
    path('request/send/<int:supervisor_id>/', views.send_request, name='send_request'),
    path('request/handle/<int:request_id>/<str:action>/', views.handle_request, name='handle_request'),
]
