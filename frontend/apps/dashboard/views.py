from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Avg, Q
from django.utils import timezone
from datetime import timedelta
import json

from apps.recordings.models import AudioRecording
from apps.analysis.models import AnalysisResult
from apps.patients.models import Patient


@login_required
def dashboard(request):
    """Dashboard view with overview statistics"""
    user = request.user
    
    try:
        patient = user.patient_profile
    except Patient.DoesNotExist:
        # Create patient profile if it doesn't exist
        from datetime import date
        patient = Patient.objects.create(
            user=user,
            date_of_birth=date(1990, 1, 1)  # Default DOB
        )
    
    # Get recordings for this patient
    recordings = AudioRecording.objects.filter(patient=patient)
    
    # Calculate statistics
    total_recordings = recordings.count()
    completed_analyses = recordings.filter(status='completed').count()
    processing_count = recordings.filter(status__in=['processing', 'pending']).count()
    
    # Calculate average severity
    completed_recordings = recordings.filter(status='completed')
    severity_map = {'none': 0, 'mild': 1, 'moderate': 2, 'severe': 3}
    
    if completed_recordings.exists():
        severity_scores = []
        for rec in completed_recordings:
            try:
                severity = rec.analysis_result.severity
                severity_scores.append(severity_map.get(severity, 0))
            except:
                pass
        
        if severity_scores:
            avg_score = sum(severity_scores) / len(severity_scores)
            reverse_map = {0: 'None', 1: 'Mild', 2: 'Moderate', 3: 'Severe'}
            avg_severity = reverse_map.get(round(avg_score), 'N/A')
        else:
            avg_severity = 'N/A'
    else:
        avg_severity = 'N/A'
    
    # Get recent recordings
    recent_recordings = recordings.order_by('-created_at')[:5]
    
    # Prepare chart data (last 7 days)
    chart_labels = []
    chart_data = []
    
    for i in range(6, -1, -1):
        date = timezone.now().date() - timedelta(days=i)
        chart_labels.append(date.strftime('%b %d'))
        
        # Get recordings for this date
        day_recordings = recordings.filter(
            created_at__date=date,
            status='completed'
        )
        
        if day_recordings.exists():
            scores = []
            for rec in day_recordings:
                try:
                    severity = rec.analysis_result.severity
                    scores.append(severity_map.get(severity, 0) * 25)  # Convert to 0-100 scale
                except:
                    pass
            
            if scores:
                chart_data.append(sum(scores) / len(scores))
            else:
                chart_data.append(0)
        else:
            chart_data.append(0)
    
    context = {
        'total_recordings': total_recordings,
        'completed_analyses': completed_analyses,
        'processing_count': processing_count,
        'avg_severity': avg_severity,
        'recent_recordings': recent_recordings,
        'chart_labels': json.dumps(chart_labels),
        'chart_data': json.dumps(chart_data),
    }
    
    return render(request, 'dashboard.html', context)


@login_required
def record_audio(request):
    """Audio recording page"""
    return render(request, 'record.html')


@login_required
def recordings_list(request):
    """List all recordings for the current patient"""
    user = request.user
    
    try:
        patient = user.patient_profile
    except Patient.DoesNotExist:
        from datetime import date
        patient = Patient.objects.create(
            user=user,
            date_of_birth=date(1990, 1, 1)
        )
    
    recordings = AudioRecording.objects.filter(patient=patient).order_by('-created_at')
    
    context = {
        'recordings': recordings,
    }
    
    return render(request, 'recordings_list.html', context)


@login_required
def recording_detail(request, recording_id):
    """View details of a specific recording and its analysis"""
    recording = get_object_or_404(AudioRecording, id=recording_id)
    
    # Check if user owns this recording
    if recording.patient.user != request.user:
        return redirect('dashboard')
    
    analysis = None
    if recording.status == 'completed':
        try:
            analysis = recording.analysis_result
        except AnalysisResult.DoesNotExist:
            pass
    
    context = {
        'recording': recording,
        'analysis': analysis,
    }
    
    return render(request, 'recording_detail.html', context)


@login_required
def reports_list(request):
    """List all analysis reports"""
    user = request.user
    
    try:
        patient = user.patient_profile
    except Patient.DoesNotExist:
        from datetime import date
        patient = Patient.objects.create(
            user=user,
            date_of_birth=date(1990, 1, 1)
        )
    
    # Get all completed analyses
    recordings = AudioRecording.objects.filter(
        patient=patient,
        status='completed'
    ).order_by('-created_at')
    
    context = {
        'recordings': recordings,
    }
    
    return render(request, 'reports_list.html', context)
