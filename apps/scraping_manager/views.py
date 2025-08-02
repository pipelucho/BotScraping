from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from .models import ScrapingTask
from .services import ScrapingService


class TaskListView(APIView):
    """API para listar tareas de scraping"""
    
    def get(self, request):
        tasks = ScrapingTask.objects.all()[:20]
        data = []
        
        for task in tasks:
            data.append({
                'id': task.id,
                'bot_name': task.bot_name,
                'status': task.status,
                'progress': task.progress,
                'created_at': task.created_at,
                'updated_at': task.updated_at
            })
        
        return Response(data)


class TaskDetailView(APIView):
    """API para detalles de una tarea específica"""
    
    def get(self, request, task_id):
        try:
            service = ScrapingService()
            task_data = service.get_task_status(task_id)
            return Response(task_data)
        except ValueError as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_404_NOT_FOUND
            )


@method_decorator(csrf_exempt, name='dispatch')
class ExecuteBotView(APIView):
    """API para ejecutar un bot"""
    
    def post(self, request):
        bot_name = request.data.get('bot_name')
        parameters = request.data.get('parameters', {})
        
        if not bot_name:
            return Response(
                {'error': 'bot_name es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            service = ScrapingService()
            task = service.execute_bot(bot_name, parameters)
            
            return Response({
                'task_id': task.id,
                'message': f'Bot {bot_name} ejecutado correctamente'
            })
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
