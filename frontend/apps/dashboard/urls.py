from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('record/', views.record_audio, name='record'),
    path('recordings/', views.recordings_list, name='recordings_list'),
    path('recordings/<int:recording_id>/', views.recording_detail, name='recording_detail'),
    path('reports/', views.reports_list, name='reports_list'),
]
