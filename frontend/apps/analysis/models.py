from django.db import models
from apps.recordings.models import AudioRecording

class AnalysisResult(models.Model):
    """AI analysis results from stutter detection"""
    
    SEVERITY_CHOICES = [
        ('none', 'No Stuttering'),
        ('mild', 'Mild'),
        ('moderate', 'Moderate'),
        ('severe', 'Severe'),
    ]
    
    recording = models.OneToOneField(AudioRecording, on_delete=models.CASCADE, related_name='analysis_result')
    actual_transcript = models.TextField()
    mismatched_chars = models.JSONField()  # List of mismatched characters
    mismatch_percentage = models.FloatField()
    ctc_loss = models.FloatField()
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES)
    confidence = models.FloatField()
    processing_time = models.FloatField()  # in seconds
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recording']),
            models.Index(fields=['severity']),
        ]
    
    def __str__(self):
        return f"Analysis {self.id} - {self.severity} - {self.mismatch_percentage:.1f}%"
    
    @property
    def is_stuttering_detected(self):
        return self.severity != 'none'
    
    def get_severity_display_color(self):
        """Return color code for UI display"""
        colors = {
            'none': '#10b981',  # green
            'mild': '#fbbf24',  # yellow
            'moderate': '#f97316',  # orange
            'severe': '#ef4444',  # red
        }
        return colors.get(self.severity, '#6b7280')