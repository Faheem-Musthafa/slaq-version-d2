from django.urls import path
from . import views

urlpatterns = [
    path('upload/', views.upload_recording, name='upload_recording'),
    path('<int:recording_id>/delete/', views.delete_recording, name='delete_recording'),
]
