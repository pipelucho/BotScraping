from django.db import models
from django.contrib.auth.models import User


class ScrapingTask(models.Model):
    """Modelo para rastrear las tareas de scraping"""
    
    STATUS_CHOICES = [
        ('PENDING', 'Pendiente'),
        ('STARTED', 'Iniciado'),
        ('SUCCESS', 'Exitoso'),
        ('FAILURE', 'Fallido'),
        ('RETRY', 'Reintentando'),
    ]
    
    id = models.AutoField(primary_key=True)
    task_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    bot_name = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    parameters = models.JSONField(default=dict, blank=True)
    result = models.JSONField(null=True, blank=True)
    error_message = models.TextField(null=True, blank=True)
    progress = models.IntegerField(default=0)  # Progreso en porcentaje
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Tarea de Scraping'
        verbose_name_plural = 'Tareas de Scraping'
    
    def __str__(self):
        return f"{self.bot_name} - {self.status} ({self.created_at})"
    
    @property
    def duration(self):
        """Calcula la duración de la tarea"""
        if self.started_at and self.completed_at:
            return self.completed_at - self.started_at
        return None


class BotConfiguration(models.Model):
    """Configuraciones específicas para cada bot"""
    
    name = models.CharField(max_length=100, unique=True)
    display_name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    default_parameters = models.JSONField(default=dict, blank=True)
    max_concurrent_tasks = models.IntegerField(default=1)
    timeout = models.IntegerField(default=300)  # Timeout en segundos
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Configuración de Bot'
        verbose_name_plural = 'Configuraciones de Bots'
    
    def __str__(self):
        return self.display_name
