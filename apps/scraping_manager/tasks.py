from celery import shared_task
from django.utils import timezone
from .models import ScrapingTask
import importlib
import logging

logger = logging.getLogger('bots')


@shared_task(bind=True)
def execute_scraping_bot(self, task_id: int, bot_name: str, parameters: dict):
    """Tarea de Celery para ejecutar un bot de scraping"""
    
    try:
        # Obtener la tarea de la base de datos
        task = ScrapingTask.objects.get(id=task_id)
        
        # Actualizar estado a iniciado
        task.status = 'STARTED'
        task.started_at = timezone.now()
        task.save()
        
        logger.info(f"Iniciando bot {bot_name} con task_id {task_id}")
        
        # Importar el módulo del bot
        module_path = f"bots.{bot_name}"
        bot_module = importlib.import_module(module_path)
        
        # Verificar que el bot tenga la función run_scraper
        if not hasattr(bot_module, 'run_scraper'):
            raise AttributeError(f"El bot {bot_name} no tiene función 'run_scraper'")
        
        # Función de callback para actualizar progreso
        def update_progress(progress: int, message: str = ""):
            task.progress = progress
            if message:
                task.result = task.result or {}
                task.result['progress_message'] = message
            task.save()
            
            # Actualizar estado de Celery
            self.update_state(
                state='PROGRESS',
                meta={'progress': progress, 'message': message}
            )
        
        # Ejecutar el bot con callback de progreso
        result = bot_module.run_scraper(
            parameters=parameters,
            progress_callback=update_progress
        )
        
        # Actualizar con resultado exitoso
        task.status = 'SUCCESS'
        task.result = result
        task.progress = 100
        task.completed_at = timezone.now()
        task.save()
        
        logger.info(f"Bot {bot_name} completado exitosamente")
        
        return result
        
    except ScrapingTask.DoesNotExist:
        error_msg = f"Tarea {task_id} no encontrada"
        logger.error(error_msg)
        raise Exception(error_msg)
        
    except ImportError as e:
        error_msg = f"Error importando bot {bot_name}: {str(e)}"
        logger.error(error_msg)
        
        # Actualizar tarea con error
        task.status = 'FAILURE'
        task.error_message = error_msg
        task.completed_at = timezone.now()
        task.save()
        
        raise Exception(error_msg)
        
    except Exception as e:
        error_msg = f"Error ejecutando bot {bot_name}: {str(e)}"
        logger.error(error_msg)
        
        # Actualizar tarea con error
        try:
            task.status = 'FAILURE'
            task.error_message = error_msg
            task.completed_at = timezone.now()
            task.save()
        except:
            pass  # En caso de que la tarea ya no exista
        
        raise Exception(error_msg)
