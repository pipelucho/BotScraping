import os
import importlib
import inspect
from typing import Dict, List, Any
from django.utils import timezone
from .models import ScrapingTask, BotConfiguration
from apps.products.models import Product, PriceHistory
import logging

logger = logging.getLogger('bots')


class ScrapingService:
    """Servicio principal para gestionar los bots de scraping (versión simple)"""
    
    def __init__(self):
        self.bots_dir = 'bots'
        self._discover_bots()
    
    def _discover_bots(self):
        """Descubre automáticamente los bots disponibles"""
        self.available_bots = {}
        
        # Ruta de la carpeta de bots
        bots_path = os.path.join(os.getcwd(), self.bots_dir)
        
        if not os.path.exists(bots_path):
            logger.warning(f"Directorio de bots no encontrado: {bots_path}")
            return
        
        # Buscar archivos .py en la carpeta bots
        for file in os.listdir(bots_path):
            if file.endswith('.py') and not file.startswith('__'):
                bot_name = file[:-3]  # Remover .py
                
                try:
                    # Importar el módulo
                    module_path = f"{self.bots_dir}.{bot_name}"
                    module = importlib.import_module(module_path)
                    
                    # Verificar que tiene función run_scraper
                    if hasattr(module, 'run_scraper'):
                        self.available_bots[bot_name] = {
                            'module': module,
                            'name': getattr(module, 'BOT_NAME', 
                                          bot_name.title()),
                            'description': getattr(module, 'BOT_DESCRIPTION', 
                                                 ''),
                            'parameters': getattr(module, 'BOT_PARAMETERS', 
                                                {}),
                        }
                        logger.info(f"Bot descubierto: {bot_name}")
                    else:
                        logger.warning(f"Bot {bot_name} no tiene función "
                                     "run_scraper")
                        
                except Exception as e:
                    logger.error(f"Error cargando bot {bot_name}: {e}")
        
        logger.info(f"Total de bots descubiertos: {len(self.available_bots)}")
    
    def get_available_bots(self) -> Dict[str, Dict[str, Any]]:
        """Retorna la lista de bots disponibles"""
        return self.available_bots
    
    def get_available_bots_serializable(self) -> Dict[str, Dict[str, Any]]:
        """Retorna la lista de bots disponibles sin módulos (serializable)"""
        serializable_bots = {}
        for bot_name, bot_info in self.available_bots.items():
            serializable_bots[bot_name] = {
                'name': bot_name,
                'display_name': bot_info['name'],
                'description': bot_info['description'],
                'parameters': bot_info['parameters'],
                'is_active': True  # Por ahora todos están activos
            }
        return serializable_bots
    
    def execute_bot(self, bot_name: str, 
                   parameters: Dict[str, Any] = None) -> ScrapingTask:
        """Ejecuta un bot de forma síncrona"""
        
        if bot_name not in self.available_bots:
            raise ValueError(f"Bot '{bot_name}' no encontrado")
        
        # Crear registro de la tarea
        task = ScrapingTask.objects.create(
            bot_name=bot_name,
            parameters=parameters or {},
            status='PENDING'
        )
        
        try:
            task.status = 'STARTED'
            task.started_at = timezone.now()
            task.save()
            
            logger.info(f"Ejecutando bot {bot_name}. Task ID: {task.id}")
            
            # Importar el módulo del bot
            module_path = f"{self.bots_dir}.{bot_name}"
            bot_module = importlib.import_module(module_path)
            
            # Función de callback para actualizar progreso
            def update_progress(progress: int, message: str = ""):
                task.progress = progress
                if message:
                    task.result = task.result or {}
                    task.result['progress_message'] = message
                task.save()
            
            # Ejecutar el bot
            result = bot_module.run_scraper(
                parameters=parameters or {},
                progress_callback=update_progress
            )
            
            # Actualizar con resultado exitoso
            task.status = 'SUCCESS'
            task.result = result
            task.progress = 100
            task.completed_at = timezone.now()
            task.save()
            
            logger.info(f"Bot {bot_name} completado exitosamente")
            
        except Exception as e:
            # Actualizar tarea con error
            task.status = 'FAILURE'
            task.error_message = str(e)
            task.completed_at = timezone.now()
            task.save()
            
            logger.error(f"Error ejecutando bot {bot_name}: {e}")
            raise
        
        return task
    
    def get_task_status(self, task_id: int) -> Dict[str, Any]:
        """Obtiene el estado de una tarea"""
        try:
            task = ScrapingTask.objects.get(id=task_id)
            return {
                'id': task.id,
                'bot_name': task.bot_name,
                'status': task.status,
                'progress': task.progress,
                'created_at': task.created_at.isoformat(),
                'started_at': task.started_at.isoformat() 
                             if task.started_at else None,
                'completed_at': task.completed_at.isoformat() 
                               if task.completed_at else None,
                'result': task.result,
                'error_message': task.error_message,
            }
        except ScrapingTask.DoesNotExist:
            raise ValueError(f"Tarea {task_id} no encontrada")
    
    def cancel_task(self, task_id: int) -> bool:
        """Cancela una tarea (versión simple - solo marca como cancelada)"""
        try:
            task = ScrapingTask.objects.get(id=task_id)
            
            if task.status in ['PENDING', 'STARTED']:
                task.status = 'REVOKED'
                task.completed_at = timezone.now()
                task.save()
                logger.info(f"Tarea {task_id} marcada como cancelada")
                return True
            else:
                logger.warning(f"No se puede cancelar tarea {task_id} "
                             f"con estado {task.status}")
                return False
                
        except ScrapingTask.DoesNotExist:
            raise ValueError(f"Tarea {task_id} no encontrada")
    
    def get_all_tasks(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Obtiene todas las tareas recientes"""
        tasks = ScrapingTask.objects.all().order_by('-created_at')[:limit]
        
        return [
            {
                'id': task.id,
                'bot_name': task.bot_name,
                'status': task.status,
                'progress': task.progress,
                'created_at': task.created_at.isoformat(),
                'started_at': task.started_at.isoformat() 
                             if task.started_at else None,
                'completed_at': task.completed_at.isoformat() 
                               if task.completed_at else None,
                'error_message': task.error_message,
            }
            for task in tasks
        ]


# Instancia global del servicio
scraping_service = ScrapingService()


def save_products_with_history(products_data, task):
    """
    Guarda productos con seguimiento de historial de precios
    
    Args:
        products_data: Lista de diccionarios con datos de productos
        task: Instancia de ScrapingTask
    
    Returns:
        dict: Estadísticas de productos guardados
    """
    stats = {
        'new_products': 0,
        'updated_products': 0,
        'price_history_records': 0,
        'errors': 0
    }
    
    for product_data in products_data:
        try:
            # Generar hash único del título
            title = product_data.get('title', '')
            if not title:
                stats['errors'] += 1
                continue
                
            title_hash = Product.generate_title_hash(title)
            
            # Buscar producto existente por hash
            existing_product = Product.objects.filter(
                title_hash=title_hash
            ).first()
            
            if existing_product:
                # Producto existe - actualizar y crear historial
                existing_product.current_price = product_data.get('current_price')
                existing_product.original_price = product_data.get('original_price')
                existing_product.discount_percentage = product_data.get('discount', 0)
                existing_product.rating = product_data.get('rating')
                existing_product.url = product_data.get('url', existing_product.url)
                existing_product.image_url = product_data.get('image_url', existing_product.image_url)
                existing_product.is_available = True
                existing_product.scraping_task = task
                existing_product.save()
                
                stats['updated_products'] += 1
                product = existing_product
                
            else:
                # Producto nuevo - crear
                product = Product.objects.create(
                    title=title,
                    title_hash=title_hash,
                    current_price=product_data.get('current_price'),
                    original_price=product_data.get('original_price'),
                    discount_percentage=product_data.get('discount', 0),
                    rating=product_data.get('rating'),
                    url=product_data.get('url', ''),
                    image_url=product_data.get('image_url', ''),
                    source=product_data.get('source', 'Unknown'),
                    scraping_task=task
                )
                
                stats['new_products'] += 1
            print(f"Producto guardado: {product.title} (ID: {product.id})")
            # Crear registro de historial de precio
            if product_data.get('current_price'):
                print("|||||||||||Creando registro de historial de precio")
                PriceHistory.objects.create(
                    product=product,
                    current_price=product_data.get('current_price'),
                    original_price=product_data.get('original_price'),
                    discount_percentage=product_data.get('discount', 0),
                    is_available=True,
                    scraping_task=task
                )
                
                stats['price_history_records'] += 1
                
        except Exception as e:
            logger.error(f"Error guardando producto: {e}")
            stats['errors'] += 1
            continue
    
    return stats
