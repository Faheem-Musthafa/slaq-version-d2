from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.utils import timezone
import json
import logging

from .grpc_client import AIEngineClient
from .models import AnalysisResult
from ..recordings.models import AudioRecording

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@csrf_exempt
def trigger_analysis(request):
    """Trigger audio analysis via gRPC"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            recording_id = data.get('recording_id')
            audio_path = data.get('audio_path')
            target_transcript = data.get('target_transcript', '')
            
            # Validate recording exists
            try:
                recording = AudioRecording.objects.get(id=recording_id)
            except AudioRecording.DoesNotExist:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Recording not found'
                }, status=404)
            
            # Update recording status
            recording.status = 'processing'
            recording.save()
            
            # Create gRPC client
            client = AIEngineClient()
            
            # Trigger analysis
            response = client.analyze_audio(recording_id, audio_path, target_transcript)
            
            # Close client
            client.close()
            
            # Save analysis results
            if hasattr(response, 'result'):
                analysis_result = AnalysisResult.objects.create(
                    recording=recording,
                    actual_transcript=response.result.actual_transcript,
                    mismatched_chars=list(response.result.mismatched_chars),
                    mismatch_percentage=response.result.mismatch_percentage,
                    ctc_loss=response.result.ctc_loss,
                    severity=response.result.severity,
                    confidence=response.result.confidence,
                    processing_time=response.processing_time
                )
                
                # Update recording status
                recording.status = 'completed'
                recording.processed_at = timezone.now()
                recording.save()
            
            return JsonResponse({
                'status': 'success',
                'recording_id': recording_id,
                'analysis_result': {
                    'actual_transcript': response.result.actual_transcript,
                    'mismatch_percentage': response.result.mismatch_percentage,
                    'ctc_loss': response.result.ctc_loss,
                    'severity': response.result.severity,
                    'confidence': response.result.confidence
                },
                'processing_time': response.processing_time
            })
        except Exception as e:
            # Update recording status to failed
            try:
                if 'data' in locals():
                    recording_id = data.get('recording_id')
                    if recording_id:
                        recording = AudioRecording.objects.get(id=recording_id)
                        recording.status = 'failed'
                        recording.save()
            except:
                pass
            
            logger.error(f"Analysis trigger failed: {e}")
            return JsonResponse({
                'status': 'error',
                'message': f'Analysis failed: {str(e)}. Make sure AI Engine is running.'
            }, status=500)
    
    return JsonResponse({
        'status': 'error',
        'message': 'Only POST method allowed'
    }, status=405)

@login_required
def get_analysis_result(request, recording_id):
    """Get analysis result for a recording"""
    try:
        # Get analysis result
        try:
            analysis = AnalysisResult.objects.get(recording_id=recording_id)
        except AnalysisResult.DoesNotExist:
            return JsonResponse({
                'status': 'error',
                'message': 'Analysis result not found'
            }, status=404)
        
        return JsonResponse({
            'status': 'success',
            'result': {
                'id': analysis.id,
                'recording_id': analysis.recording.id,
                'actual_transcript': analysis.actual_transcript,
                'mismatched_chars': analysis.mismatched_chars,
                'mismatch_percentage': analysis.mismatch_percentage,
                'ctc_loss': analysis.ctc_loss,
                'severity': analysis.severity,
                'confidence': analysis.confidence,
                'processing_time': analysis.processing_time,
                'created_at': analysis.created_at.isoformat()
            }
        })
    except Exception as e:
        logger.error(f"Failed to get analysis result: {e}")
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)

@csrf_exempt
def get_analysis_status(request, recording_id):
    """Get analysis status via gRPC"""
    if request.method == 'GET':
        try:
            # Create/reuse gRPC client (singleton pattern)
            client = AIEngineClient()
            
            # Get analysis status (convert recording_id to string for gRPC)
            response = client.get_analysis_status(str(recording_id))
            
            # Don't close - reuse connection for subsequent requests
            
            return JsonResponse({
                'status': 'success',
                'recording_id': response.recording_id,
                'analysis_status': response.status,
                'progress': response.progress
            })
        except Exception as e:
            logger.error(f"Failed to get analysis status: {e}")
            return JsonResponse({
                'status': 'error',
                'message': f'Failed to get analysis status: {str(e)}. Make sure AI Engine is running.'
            }, status=500)
    
    return JsonResponse({
        'status': 'error',
        'message': 'Only GET method allowed'
    }, status=405)