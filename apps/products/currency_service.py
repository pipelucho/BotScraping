import requests
from datetime import datetime, timedelta
from django.core.cache import cache
import logging

logger = logging.getLogger(__name__)


class CurrencyService:
    """Servicio para obtener y manejar tasas de cambio USD a COP"""
    
    # URLs de APIs para obtener TRM
    TRM_APIS = [
        {
            'name': 'Banco de la República',
            'url': 'https://www.banrep.gov.co/apiTRM/json/{}',
            'format': 'banrep'
        },
        {
            'name': 'API TRM',
            'url': 'https://api.trm.co/api/v1/currencies/USD?date={}',
            'format': 'trm_co'
        },
        {
            'name': 'ExchangeRate-API (fallback)',
            'url': 'https://api.exchangerate-api.com/v4/latest/USD',
            'format': 'exchange_api'
        }
    ]
    
    # TRM por defecto si no se puede obtener de las APIs
    DEFAULT_TRM = 4200.0
    
    @classmethod
    def get_current_trm(cls):
        """
        Obtiene la TRM actual del día con cache
        Returns: float - Tasa de cambio USD a COP
        """
        # Clave de cache basada en la fecha
        today = datetime.now().strftime('%Y-%m-%d')
        cache_key = f'trm_usd_cop_{today}'
        
        # Intentar obtener del cache primero
        trm = cache.get(cache_key)
        if trm:
            logger.info(f"TRM obtenida del cache: {trm}")
            return float(trm)
        
        # Si no está en cache, obtener de las APIs
        trm = cls._fetch_trm_from_apis()
        
        # Guardar en cache por 6 horas
        if trm:
            cache.set(cache_key, trm, 60 * 60 * 6)  # 6 horas
            logger.info(f"TRM obtenida y guardada en cache: {trm}")
        
        return trm or cls.DEFAULT_TRM
    
    @classmethod
    def _fetch_trm_from_apis(cls):
        """Intenta obtener la TRM de diferentes APIs"""
        today = datetime.now()
        
        for api in cls.TRM_APIS:
            try:
                trm = cls._fetch_from_api(api, today)
                if trm and trm > 0:
                    logger.info(f"TRM obtenida de {api['name']}: {trm}")
                    return trm
            except Exception as e:
                logger.warning(f"Error obteniendo TRM de {api['name']}: {e}")
                continue
        
        # Si falla con la fecha de hoy, intentar con ayer
        # (por si es fin de semana)
        yesterday = today - timedelta(days=1)
        for api in cls.TRM_APIS[:2]:  # Solo APIs de TRM colombianas
            try:
                trm = cls._fetch_from_api(api, yesterday)
                if trm and trm > 0:
                    logger.info(f"TRM obtenida de {api['name']} (ayer): {trm}")
                    return trm
            except Exception as e:
                logger.warning(
                    f"Error obteniendo TRM de ayer de {api['name']}: {e}"
                )
                continue
        
        logger.error(
            f"No se pudo obtener TRM, usando valor por defecto: "
            f"{cls.DEFAULT_TRM}"
        )
        return cls.DEFAULT_TRM
    
    @classmethod
    def _fetch_from_api(cls, api_config, date):
        """Obtiene TRM de una API específica"""
        try:
            if api_config['format'] == 'banrep':
                # Formato: YYYY-MM-DD
                date_str = date.strftime('%Y-%m-%d')
                url = api_config['url'].format(date_str)
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                
                # La respuesta del Banco de la República viene como texto
                data = response.json()
                if isinstance(data, dict) and 'valor' in data:
                    return float(data['valor'])
                elif (isinstance(data, list) and len(data) > 0 and
                      'valor' in data[0]):
                    return float(data[0]['valor'])
                    
            elif api_config['format'] == 'trm_co':
                # Formato: YYYY-MM-DD
                date_str = date.strftime('%Y-%m-%d')
                url = api_config['url'].format(date_str)
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                
                data = response.json()
                if 'data' in data and 'value' in data['data']:
                    return float(data['data']['value'])
                    
            elif api_config['format'] == 'exchange_api':
                # Esta API no usa fecha específica, da la tasa actual
                response = requests.get(api_config['url'], timeout=5)
                response.raise_for_status()
                
                data = response.json()
                if 'rates' in data and 'COP' in data['rates']:
                    return float(data['rates']['COP'])
                    
        except requests.RequestException as e:
            logger.warning(f"Error de red obteniendo TRM: {e}")
            raise
        except (KeyError, ValueError, TypeError) as e:
            logger.warning(f"Error procesando respuesta de TRM: {e}")
            raise
        
        return None
    
    @classmethod
    def usd_to_cop(cls, usd_amount):
        """
        Convierte un monto en USD a COP
        Args:
            usd_amount (float): Monto en dólares
        Returns:
            float: Monto en pesos colombianos
        """
        if not usd_amount or usd_amount <= 0:
            return 0
        
        trm = cls.get_current_trm()
        cop_amount = float(usd_amount) * trm
        return round(cop_amount, 0)  # Redondear a pesos enteros
    
    @classmethod
    def format_cop_price(cls, cop_amount):
        """
        Formatea un precio en COP con separadores de miles
        Args:
            cop_amount (float): Monto en pesos
        Returns:
            str: Precio formateado (ej: "$ 1.234.567")
        """
        if not cop_amount:
            return "$ 0"
        
        # Formatear con separador de miles
        formatted = f"{int(cop_amount):,}".replace(',', '.')
        return f"$ {formatted}"
    
    @classmethod
    def get_trm_info(cls):
        """
        Obtiene información completa sobre la TRM actual
        Returns:
            dict: Información de la TRM
        """
        trm = cls.get_current_trm()
        today = datetime.now()
        
        return {
            'trm': trm,
            'date': today.strftime('%Y-%m-%d'),
            'formatted_date': today.strftime('%d de %B de %Y'),
            'is_default': trm == cls.DEFAULT_TRM,
            'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
