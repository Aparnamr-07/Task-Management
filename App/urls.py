from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('tasks/', views.tasks_view, name='tasks'),
    path('tasks/<int:pk>/', views.task_detail, name='task_detail'),
    path('manage/users/', views.manage_users, name='manage_users'),
    path('reports/', views.reports_view, name='reports'),
]