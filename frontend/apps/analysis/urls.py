from django.urls import path
from . import views

urlpatterns = [
    path('trigger/', views.trigger_analysis, name='trigger_analysis'),
    path('<int:recording_id>/result/', views.get_analysis_result, name='get_analysis_result'),
    path('<int:recording_id>/status/', views.get_analysis_status, name='get_analysis_status'),
]
