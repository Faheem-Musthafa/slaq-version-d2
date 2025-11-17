from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.core.files.storage import default_storage
import json
import logging

from .models import AudioRecording
from apps.patients.models import Patient
from apps.analysis.grpc_client import AIEngineClient

logger = logging.getLogger(__name__)


@csrf_exempt
def upload_recording(request):
    """Upload audio recording and trigger analysis"""
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Only POST allowed'}, status=405)
    
    # Check authentication
    if not request.user.is_authenticated:
        return JsonResponse({'status': 'error', 'message': 'Authentication required'}, status=401)
    
    try:
        user = request.user
        
        # Get or create patient profile
        try:
            patient = user.patient_profile
        except Patient.DoesNotExist:
            from datetime import date
            patient = Patient.objects.create(
                user=user,
                date_of_birth=date(1990, 1, 1)
            )
        
        # Get uploaded file
        audio_file = request.FILES.get('audio_file')
        if not audio_file:
            logger.error("No audio file in request.FILES")
            return JsonResponse({'status': 'error', 'message': 'No audio file provided'}, status=400)
        
        logger.info(f"Received audio file: {audio_file.name}, size: {audio_file.size}")
        
        # Get duration and target transcript
        duration = float(request.POST.get('duration', 0))
        target_transcript = request.POST.get('target_transcript', '')
        
        # Create recording
        recording = AudioRecording.objects.create(
            patient=patient,
            audio_file=audio_file,
            duration=duration,
            status='pending'
        )
        
        logger.info(f"Created recording {recording.id}, starting analysis...")
        
        # Trigger analysis via gRPC
        try:
            client = AIEngineClient()
            audio_path = recording.audio_file.path
            
            # Call analysis (synchronous - will wait for completion)
            response = client.analyze_audio(
                recording_id=str(recording.id),  # Convert to string for gRPC
                audio_path=audio_path,
                target_transcript=target_transcript
            )
            
            # Don't close - reuse connection (singleton pattern)
            
            # Analysis completed - save results to database
            from apps.analysis.models import AnalysisResult
            
            # Convert confidence from 0-1 to percentage
            confidence_percentage = response.result.confidence * 100
            
            AnalysisResult.objects.create(
                recording=recording,
                actual_transcript=response.result.actual_transcript,
                mismatched_chars=list(response.result.mismatched_chars),
                mismatch_percentage=response.result.mismatch_percentage,
                ctc_loss=response.result.ctc_loss,
                severity=response.result.severity,
                confidence=confidence_percentage,
                processing_time=response.processing_time
            )
            
            # Update recording status to completed
            recording.status = 'completed'
            recording.save()
            
            logger.info(f"Analysis completed and saved for recording {recording.id}")
            
        except Exception as e:
            logger.error(f"Failed to trigger analysis: {e}")
            # Update recording status to failed
            recording.status = 'failed'
            recording.save()
            
            return JsonResponse({
                'status': 'error',
                'message': f'Recording uploaded but analysis failed to start: {str(e)}',
                'recording_id': recording.id,
                'redirect_url': f'/dashboard/recordings/{recording.id}/'
            }, status=500)
        
        return JsonResponse({
            'status': 'success',
            'message': 'Recording uploaded successfully',
            'recording_id': recording.id,
            'redirect_url': f'/dashboard/recordings/{recording.id}/'
        })
        
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)


@login_required
def delete_recording(request, recording_id):
    """Delete a recording"""
    if request.method != 'DELETE':
        return JsonResponse({'status': 'error', 'message': 'Only DELETE allowed'}, status=405)
    
    try:
        recording = get_object_or_404(AudioRecording, id=recording_id)
        
        # Check if user owns this recording
        if recording.patient.user != request.user:
            return JsonResponse({'status': 'error', 'message': 'Unauthorized'}, status=403)
        
        recording.delete()
        
        return JsonResponse({
            'status': 'success',
            'message': 'Recording deleted successfully'
        })
        
    except Exception as e:
        logger.error(f"Delete failed: {e}")
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)
