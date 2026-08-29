from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('group/create/', views.create_group, name='create_group'),
    path('group/<int:group_id>/', views.group_detail, name='group_detail'),
    path('group/<int:group_id>/invite/', views.send_invite, name='send_invite'),
    path('group/invite/<int:invite_id>/<str:action>/', views.handle_invite, name='handle_group_invite'),
    path('group/<int:group_id>/request_supervisor/', views.request_supervisor, name='group_request_supervisor'),
    path('group/<int:group_id>/create_plan/', views.create_plan, name='create_plan'),
    path('group/<int:group_id>/plan/', views.plan_detail, name='plan_detail'),
    path('group/<int:group_id>/milestone/<int:milestone_id>/comment/', views.add_milestone_comment, name='add_milestone_comment'),
    path('group/<int:group_id>/milestone/<int:milestone_id>/approve/', views.approve_milestone, name='approve_milestone'),
    path('api/search_students/', views.search_students, name='search_students'),
    path('api/search_supervisors/', views.search_supervisors, name='search_supervisors'),
]
