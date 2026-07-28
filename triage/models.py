from django.db import models
from django.utils import timezone

class TriageReport(models.Model):
    # Patient Input Data
    symptoms = models.TextField()
    language = models.CharField(max_length=50, default='English')
    image_url = models.CharField(max_length=255, null=True, blank=True)
    
    # AI Results
    cnn_result = models.CharField(max_length=100)
    confidence = models.CharField(max_length=20)
    ai_synthesis = models.TextField()
    
    # Blockchain Hash & Time
    report_hash = models.CharField(max_length=100, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Report #{self.id} - {self.cnn_result}"