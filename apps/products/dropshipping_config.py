# Configuración para Dropshipping
# Archivo: apps/products/dropshipping_config.py

class DropshippingConfig:
    """
    Configuración centralizada para el sistema de dropshipping
    """
    
    # Margen de ganancia por defecto (en porcentaje)
    DEFAULT_PROFIT_MARGIN = 40
    
    # Número de WhatsApp para contacto
    WHATSAPP_NUMBER = '573143981166'
    
    # Configuraciones adicionales
    MIN_PROFIT_MARGIN = 10  # Margen mínimo permitido
    MAX_PROFIT_MARGIN = 200  # Margen máximo permitido
    
    # Mensajes personalizables
    WHATSAPP_MESSAGE_TEMPLATE = """¡Hola! 👋

Me interesa este producto:

🛍️ *{product_title}*

💰 *Precio: ${sale_price}*

¿Podrías darme más información sobre:
- Disponibilidad
- Tiempo de entrega
- Métodos de pago

{product_url}

¡Gracias!"""
    
    @classmethod
    def get_profit_margin(cls):
        """Obtiene el margen de ganancia actual"""
        return cls.DEFAULT_PROFIT_MARGIN
    
    @classmethod
    def set_profit_margin(cls, margin):
        """Establece un nuevo margen de ganancia"""
        if cls.MIN_PROFIT_MARGIN <= margin <= cls.MAX_PROFIT_MARGIN:
            cls.DEFAULT_PROFIT_MARGIN = margin
            return True
        return False
    
    @classmethod
    def get_whatsapp_number(cls):
        """Obtiene el número de WhatsApp configurado"""
        return cls.WHATSAPP_NUMBER
    
    @classmethod
    def get_message_template(cls):
        """Obtiene la plantilla de mensaje de WhatsApp"""
        return cls.WHATSAPP_MESSAGE_TEMPLATE
