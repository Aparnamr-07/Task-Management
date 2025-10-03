from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin-django/', admin.site.urls),
    path('', include('App.urls')),          # Web views
    path('api/', include('App.urls_api')),  # API endpoints
]