# integrity_app/models.py
from django.db import models

class CloudRecord(models.Model):
    """Registros válidos recibidos desde proveedores cloud"""
    provider  = models.CharField(max_length=50)   # AWS, GCP, Azure
    service   = models.CharField(max_length=100)  # EC2, S3, etc.
    cost      = models.FloatField()
    currency  = models.CharField(max_length=10)
    timestamp = models.DateTimeField()
    checksum  = models.CharField(max_length=64)   # SHA-256 del registro
    received_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.provider} | {self.service} | {self.cost}"


class AuditLog(models.Model):
    """Log inmutable de cada registro procesado (válido o inválido)"""
    STATUS_CHOICES = [
        ('ACCEPTED', 'Aceptado'),
        ('REJECTED', 'Rechazado'),
    ]
    raw_data   = models.JSONField()                      # dato original recibido
    status     = models.CharField(max_length=10, choices=STATUS_CHOICES)
    reason     = models.CharField(max_length=100, blank=True)  # causa del rechazo
    checksum   = models.CharField(max_length=64, blank=True)
    processed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.status} | {self.reason} | {self.processed_at}"