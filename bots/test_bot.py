"""
Bot de prueba simple
"""
import time
import logging

# Configuración del bot
BOT_NAME = "Bot de Prueba"
BOT_DESCRIPTION = "Bot simple para probar el sistema"
BOT_PARAMETERS = {
    "mensaje": {
        "type": "string",
        "required": False,
        "default": "Hola Mundo",
        "description": "Mensaje a mostrar"
    },
    "duracion": {
        "type": "integer",
        "required": False,
        "default": 5,
        "description": "Duración en segundos"
    }
}

logger = logging.getLogger('bots')


def run_scraper(parameters: dict, progress_callback=None):
    """
    Bot de prueba que simula trabajo
    
    Args:
        parameters: Parámetros de configuración
        progress_callback: Función para reportar progreso
    
    Returns:
        dict: Resultados de la prueba
    """
    
    mensaje = parameters.get('mensaje', 'Hola Mundo')
    duracion = int(parameters.get('duracion', 5))
    
    logger.info(f"Iniciando bot de prueba: {mensaje}")
    
    if progress_callback:
        progress_callback(0, "Iniciando...")
    
    # Simular trabajo
    for i in range(duracion):
        time.sleep(1)
        progress = int((i + 1) / duracion * 100)
        
        if progress_callback:
            progress_callback(progress, f"Procesando paso {i + 1} de {duracion}")
        
        logger.info(f"Progreso: {progress}%")
    
    result = {
        'mensaje': mensaje,
        'duracion': duracion,
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        'estado': 'completado'
    }
    
    if progress_callback:
        progress_callback(100, "¡Completado!")
    
    logger.info("Bot de prueba completado exitosamente")
    
    return result
