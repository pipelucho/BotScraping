from django.shortcuts import render
from django.views.generic import TemplateView
from django.http import JsonResponse
from django.views import View
from django.shortcuts import get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils.dateparse import parse_date
from apps.scraping_manager.services import ScrapingService
from apps.scraping_manager.models import ScrapingTask
import json


class DashboardView(TemplateView):
    """Vista principal del dashboard"""
    template_name = 'dashboard/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Obtener estadísticas generales
        context['total_tasks'] = ScrapingTask.objects.count()
        context['pending_tasks'] = ScrapingTask.objects.filter(
            status='PENDING'
        ).count()
        context['completed_tasks'] = ScrapingTask.objects.filter(
            status='SUCCESS'
        ).count()
        context['failed_tasks'] = ScrapingTask.objects.filter(
            status='FAILURE'
        ).count()

        # Obtener parámetros de filtro
        bot_filter = self.request.GET.get('bot', '')
        status_filter = self.request.GET.get('status', '')
        date_from = self.request.GET.get('date_from', '')
        date_to = self.request.GET.get('date_to', '')
        page = self.request.GET.get('page', 1)

        # Construir query base
        tasks = ScrapingTask.objects.all()

        # Aplicar filtros
        if bot_filter:
            tasks = tasks.filter(bot_name__icontains=bot_filter)
        
        if status_filter:
            tasks = tasks.filter(status=status_filter)
        
        if date_from:
            try:
                date_from_parsed = parse_date(date_from)
                if date_from_parsed:
                    tasks = tasks.filter(created_at__date__gte=date_from_parsed)
            except:
                pass
        
        if date_to:
            try:
                date_to_parsed = parse_date(date_to)
                if date_to_parsed:
                    tasks = tasks.filter(created_at__date__lte=date_to_parsed)
            except:
                pass

        # Ordenar por fecha más reciente
        tasks = tasks.order_by('-created_at')

        # Paginación
        paginator = Paginator(tasks, 10)  # 10 tareas por página
        try:
            tasks_page = paginator.page(page)
        except:
            tasks_page = paginator.page(1)

        # Obtener lista de bots únicos para el filtro
        available_bots = ScrapingTask.objects.values_list(
            'bot_name', flat=True
        ).distinct().order_by('bot_name')

        # Opciones de estado
        status_choices = [
            ('PENDING', 'Pendiente'),
            ('STARTED', 'Iniciado'),
            ('SUCCESS', 'Completado'),
            ('FAILURE', 'Fallido'),
        ]

        context.update({
            'tasks_page': tasks_page,
            'available_bots': available_bots,
            'status_choices': status_choices,
            'current_filters': {
                'bot': bot_filter,
                'status': status_filter,
                'date_from': date_from,
                'date_to': date_to,
            }
        })
        
        return context


class BotsManagementView(TemplateView):
    """Vista para gestionar los bots disponibles"""
    template_name = 'dashboard/bots.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        service = ScrapingService()
        available_bots = service.get_available_bots_serializable()
        
        # Convertir a lista para el template
        bots_list = []
        for bot_name, bot_data in available_bots.items():
            bots_list.append(bot_data)
        
        # Convertir a JSON para el template
        import json
        context['available_bots'] = bots_list
        context['available_bots_json'] = json.dumps(available_bots)
        
        return context


class TaskDetailView(TemplateView):
    """Vista para mostrar los detalles y productos de una tarea"""
    template_name = 'dashboard/task_detail.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        task_id = kwargs.get('task_id')
        
        try:
            task = ScrapingTask.objects.get(id=task_id)
            context['task'] = task
            
            # Extraer productos del resultado si existen
            products = []
            if task.result and isinstance(task.result, dict):
                products = task.result.get('products', [])
            
            context['products'] = products
            context['products_count'] = len(products)
            
        except ScrapingTask.DoesNotExist:
            context['error'] = f"Tarea {task_id} no encontrada"
        
        return context


class ProductsListView(View):
    """Vista AJAX para cargar productos con paginación"""
    
    def get(self, request, task_id):
        try:
            task = ScrapingTask.objects.get(id=task_id)
            
            if not task.result or not isinstance(task.result, dict):
                return JsonResponse({'products': [], 'total': 0})
            
            products = task.result.get('products', [])
            
            # Paginación simple
            page = int(request.GET.get('page', 1))
            per_page = int(request.GET.get('per_page', 20))
            start = (page - 1) * per_page
            end = start + per_page
            
            paginated_products = products[start:end]
            
            return JsonResponse({
                'products': paginated_products,
                'total': len(products),
                'page': page,
                'per_page': per_page,
                'total_pages': (len(products) + per_page - 1) // per_page
            })
            
        except ScrapingTask.DoesNotExist:
            return JsonResponse({'error': 'Tarea no encontrada'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)


class ExecuteBotView(View):
    """Vista para ejecutar un bot específico"""
    
    def post(self, request, bot_name):
        try:
            # Obtener parámetros del request
            data = json.loads(request.body) if request.body else {}
            
            # Ejecutar el bot
            service = ScrapingService()
            task = service.execute_bot(bot_name, data)
            
            return JsonResponse({
                'success': True,
                'task_id': task.id,
                'message': f'Bot {bot_name} ejecutado correctamente'
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=400)


class BotStatusView(View):
    """Vista para obtener el estado de una tarea"""
    
    def get(self, request, task_id):
        try:
            task = ScrapingTask.objects.get(id=task_id)
            return JsonResponse({
                'status': task.status,
                'result': task.result,
                'error': task.error_message,
                'progress': task.progress,
                'created_at': task.created_at.isoformat(),
                'updated_at': task.updated_at.isoformat()
            })
        except ScrapingTask.DoesNotExist:
            return JsonResponse({
                'error': 'Tarea no encontrada'
            }, status=404)
