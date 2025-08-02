from django.contrib import admin
from .models import ScrapingTask, BotConfiguration


@admin.register(ScrapingTask)
class ScrapingTaskAdmin(admin.ModelAdmin):
    list_display = ['id', 'bot_name', 'status', 'progress', 'created_at']
    list_filter = ['status', 'bot_name', 'created_at']
    search_fields = ['bot_name', 'task_id']
    ordering = ['-created_at']
    readonly_fields = ['task_id', 'created_at', 'updated_at']


@admin.register(BotConfiguration)
class BotConfigurationAdmin(admin.ModelAdmin):
    list_display = ['name', 'display_name', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'display_name']
