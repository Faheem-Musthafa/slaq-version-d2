"""
slaq_frontend URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from graphene_django.views import GraphQLView
from django.views.decorators.csrf import csrf_exempt

urlpatterns = [
    path('admin/', admin.site.urls),
    path('graphql/', csrf_exempt(GraphQLView.as_view(graphiql=True))),
    
    # Authentication URLs (web interface)
    path('', include('apps.authentication.urls')),
    
    # Dashboard URLs (web interface)
    path('dashboard/', include('apps.dashboard.urls')),
    
    # API URLs
    path('api/auth/', include('apps.authentication.urls')),
    path('api/patients/', include('apps.patients.urls')),
    path('api/recordings/', include('apps.recordings.urls')),
    path('api/analysis/', include('apps.analysis.urls')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)