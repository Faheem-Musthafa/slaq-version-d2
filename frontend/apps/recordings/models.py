from django.db import models
from apps.patients.models import Patient
import os

def audio_upload_path(instance, filename):
    """Generate upload path: recordings/patient_id/year/month/filename"""
    from django.utils import timezone
    now = timezone.now()
    return f'recordings/{instance.patient.id}/{now.year}/{now.month}/{filename}'

class AudioRecording(models.Model):
    """Audio recording submitted by patient"""
    
    STATUS_CHOICES = [
        ('pending', 'Pending Analysis'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='recordings')
    audio_file = models.FileField(upload_to=audio_upload_path)
    duration = models.FloatField()  # in seconds
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['patient', '-created_at']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"Recording {self.id} - {self.patient.user.username} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"
    
    @property
    def filename(self):
        return os.path.basename(self.audio_file.name)
    
    def delete(self, *args, **kwargs):
        """Delete audio file when model is deleted"""
        if self.audio_file:
            if os.path.isfile(self.audio_file.path):
                os.remove(self.audio_file.path)
        super().delete(*args, **kwargs)