from django.urls import path
from . import views
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    path('tasks/', views.api_get_tasks, name='api_get_tasks'),
    path('tasks/<int:pk>/', views.api_update_task, name='api_update_task'),
    path('tasks/<int:pk>/report/', views.api_get_task_report, name='api_get_task_report'),
]