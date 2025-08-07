"""
Bot para hacer scraping de Amazon
"""
import requests
from bs4 import BeautifulSoup
import time
import random
from fake_useragent import UserAgent
import logging
import os
import sys
import django

# Configurar Django para poder usar los modelos
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'scraping_project.settings')
django.setup()

from apps.products.models import Product, PriceHistory

# Configuración del bot
BOT_NAME = "Amazon Scraper"
BOT_DESCRIPTION = "Bot para extraer promociones y productos de Amazon"
BOT_PARAMETERS = {
    "search_query": {
        "type": "string",
        "required": True,
        "description": "Término de búsqueda en Amazon"
    },
    "max_pages": {
        "type": "integer",
        "required": False,
        "default": 3,
        "description": "Número máximo de páginas a procesar"
    },
    "min_discount": {
        "type": "integer",
        "required": False,
        "default": 20,
        "description": "Descuento mínimo en porcentaje"
    },
    "deal_type": {
        "type": "select",
        "required": False,
        "default": "deal_of_day",
        "options": [
            {"value": "deal_of_day", "label": "Ofertas del Día"},
            {"value": "all_discounts", "label": "Todas las Ofertas"}
        ],
        "description": "Selecciona el tipo de ofertas a buscar"
    },
    "page_delay": {
        "type": "integer",
        "required": False,
        "default": 5,
        "description": "Tiempo de espera entre páginas (segundos)"
    }
}

logger = logging.getLogger('bots')


def run_scraper(parameters: dict, progress_callback=None):
    """
    Función principal del scraper de Amazon
    
    Args:
        parameters: Parámetros de configuración
        progress_callback: Función para reportar progreso
    
    Returns:
        dict: Resultados del scraping
    """
    
    search_query = parameters.get('search_query', '')
    max_pages = int(parameters.get('max_pages', 3))
    min_discount = int(parameters.get('min_discount', 20))
    deal_type = parameters.get('deal_type', 'deal_of_day')
    page_delay = int(parameters.get('page_delay', 5))
    
    if not search_query:
        raise ValueError("search_query es requerido")
    
    logger.info(f"Iniciando scraping de Amazon para: {search_query}")
    logger.info(f"Configuración: {max_pages} páginas, descuento mín: "
                f"{min_discount}%, espera entre páginas: {page_delay}s")
    
    if progress_callback:
        progress_callback(10, "Configurando scraper...")
    
    # Configurar headers
    ua = UserAgent()
    headers = {
        'User-Agent': ua.random,
        'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Accept': ('text/html,application/xhtml+xml,application/xml;'
                   'q=0.9,*/*;q=0.8'),
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    }
    
    session = requests.Session()
    session.headers.update(headers)
    
    products = []
    
    for page in range(1, max_pages + 1):
        if progress_callback:
            progress = 20 + (page / max_pages) * 60
            progress_callback(
                int(progress),
                f"Procesando página {page} de {max_pages}"
            )
        
        try:
            # Construir URL de búsqueda
            base_url = (
                f"https://www.amazon.com/s?k="
                f"{search_query.replace(' ', '+')}"
            )
            
            # Si es la primera página, aplicar filtros
            if page == 1:
                # Hacer request a la página base para obtener los filtros
                logger.info(
                    f"Aplicando filtros de envío gratis y {deal_type}..."
                )
                initial_response = session.get(base_url, timeout=30)
                initial_response.raise_for_status()
                
                # Esperar a que cargue la página inicial
                logger.info("Esperando carga de página inicial...")
                initial_wait = max(2, page_delay - 3)
                time.sleep(random.uniform(initial_wait, page_delay))
                
                # Parsear HTML para encontrar los links de filtros
                initial_soup = BeautifulSoup(
                    initial_response.content, 'html.parser'
                )
                
                # Parámetro para envío gratis
                free_shipping_param = "p_n_is_free_shipping%3A10236242011"
                
                # Seleccionar tipo de descuento según el parámetro
                if deal_type == 'all_discounts':
                    # Parámetro para "Todos los descuentos"
                    discount_param = "p_n_deal_type%3A23566065011"
                    logger.info("Aplicando filtro: Todos los descuentos")
                else:
                    # Parámetro para oferta del día (por defecto)
                    discount_param = "p_n_deal_type%3A23566064011"
                    logger.info("Aplicando filtro: Oferta del día")

                # Buscar el link de filtro de envío gratis (método original)
                free_shipping_link = initial_soup.find(
                    'a',
                    class_='a-link-normal s-navigation-item',
                    string=lambda text: text and 'Envío Gratis' in text
                )
                
                # Método alternativo para envío gratis: buscar por span
                if not free_shipping_link:
                    free_shipping_elements = initial_soup.find_all(
                        'a',
                        class_='a-link-normal s-navigation-item'
                    )
                    for element in free_shipping_elements:
                        span = element.find(
                            'span', class_='a-size-base a-color-base'
                        )
                        if span and 'Envío Gratis' in span.get_text():
                            free_shipping_link = element
                            break
                
                # Buscar el link de filtro de oferta del día
                deal_of_day_link = initial_soup.find(
                    'a',
                    class_='a-link-normal s-navigation-item'
                )
                
                # Método más específico para oferta del día
                deal_elements = initial_soup.find_all(
                    'a',
                    class_='a-link-normal s-navigation-item'
                )
                for element in deal_elements:
                    span = element.find(
                        'span', class_='a-size-base a-color-base'
                    )
                    if span and 'Oferta del día' in span.get_text():
                        deal_of_day_link = element
                        break
                
                # Verificar si encontramos links dinámicos
                use_dynamic_url = False
                dynamic_href = None
                
                if free_shipping_link and free_shipping_link.get('href'):
                    href = free_shipping_link.get('href')
                    if href.startswith('/-/es/'):
                        # Si ya tiene envío gratis, buscar oferta del día
                        if deal_of_day_link and deal_of_day_link.get('href'):
                            deal_href = deal_of_day_link.get('href')
                            if deal_href.startswith('/-/es/'):
                                # Combinar ambos filtros si están disponibles
                                if discount_param in deal_href:
                                    dynamic_href = deal_href
                                    use_dynamic_url = True
                        
                        if not use_dynamic_url:
                            # Solo envío gratis encontrado dinámicamente
                            dynamic_href = href
                            use_dynamic_url = True
                
                # Construir URL final
                if use_dynamic_url and dynamic_href:
                    # Usar URL dinámica y añadir parámetros faltantes
                    url = f"https://www.amazon.com{dynamic_href}"
                    
                    # Verificar y añadir parámetros faltantes
                    if discount_param not in url:
                        separator = "&" if "?" in url else "?"
                        url += f"{separator}rh={discount_param}"
                    
                    # Añadir número de página
                    if f"page={page}" not in url:
                        url += f"&page={page}"
                    
                    logger.info("Filtros aplicados usando URLs dinámicas")
                else:
                    # Fallback: usar parámetros directos
                    combined_params = (
                        f"{free_shipping_param}%2C{discount_param}"
                    )
                    url = f"{base_url}&rh={combined_params}&page={page}"
                    logger.info("Filtros aplicados usando parámetros directos")
            else:
                # Para páginas siguientes, usar parámetros combinados
                free_param = "p_n_is_free_shipping%3A10236242011"
                combined_params = f"{free_param}%2C{discount_param}"
                url = f"{base_url}&rh={combined_params}&page={page}"
            
            logger.info(f"Scraping página {page}: {url}")
            
            # Hacer request con timeout más alto
            response = session.get(url, timeout=30)
            response.raise_for_status()
            
            # Esperar un momento para que la página cargue completamente
            logger.info(f"Página {page} descargada, esperando carga...")
            base_wait = max(3, page_delay - 2)  # Mínimo 3 segundos
            time.sleep(random.uniform(base_wait, page_delay))
            
            # Parsear HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Verificar que la página tenga contenido
            product_containers = soup.find_all(
                'div', {'data-component-type': 's-search-result'}
            )
            
            if not product_containers:
                logger.warning(f"No se encontraron productos en página {page}")
                logger.info("Esperando más tiempo para carga completa...")
                extra_wait = page_delay + 2
                time.sleep(random.uniform(extra_wait, extra_wait + 3))
                
                # Reintentar parsear si no hay productos
                product_containers = soup.find_all(
                    'div', {'data-component-type': 's-search-result'}
                )
            
            logger.info(f"Encontrados {len(product_containers)} productos "
                        f"en página {page}")
            
            for container in product_containers:
                # Solo imprimir para el primer producto encontrado
                if not hasattr(run_scraper, "_printed_first"):
                    run_scraper._printed_first = True
                    # Guardar el enlace del primer producto
                    link_elem = container.find('a', class_='a-link-normal')
                    if not link_elem:
                        h2_elem = container.find('h2')
                        link_elem = h2_elem.find('a') if h2_elem else None
                    product_url = (
                        f"https://www.amazon.com{link_elem.get('href')}"
                        if link_elem else ""
                    )
                try:
                    product_data = extract_product_data(
                        container, min_discount
                    )
                    if product_data:
                        products.append(product_data)
                        title_preview = product_data['title'][:50]
                        logger.info(f"Producto encontrado: {title_preview}...")
                
                except Exception as e:
                    logger.warning(f"Error procesando producto: {e}")
                    continue
            
            # Delay más largo entre páginas para evitar ser bloqueado
            if page < max_pages:  # No esperar después de la última página
                wait_time = random.uniform(page_delay, page_delay + 3)
                logger.info(f"Esperando {wait_time:.1f}s antes de la "
                            f"siguiente página...")
                time.sleep(wait_time)
            
        except Exception as e:
            logger.error(f"Error en página {page}: {e}")
            # Espera adicional si hay error para recuperarse
            error_wait = page_delay + 1
            time.sleep(random.uniform(error_wait, error_wait + 3))
            continue
    
    if progress_callback:
        progress_callback(90, "Procesando resultados finales...")
    
    # Filtrar y ordenar resultados
    filtered_products = [
        p for p in products if p.get('discount', 0) >= min_discount
    ]
    filtered_products.sort(key=lambda x: x.get('discount', 0), reverse=True)
    
    # Guardar productos en la base de datos
    if progress_callback:
        progress_callback(95, "Guardando productos en base de datos...")
    
    saved_products = save_products_to_db(
        filtered_products, search_query, progress_callback
    )
    
    result = {
        'total_products': len(products),
        'products_with_discount': len(filtered_products),
        'products_saved_to_db': saved_products,
        'search_query': search_query,
        'max_pages': max_pages,
        'min_discount': min_discount,
        'products': filtered_products[:50],  # Limitar a 50 productos
        'scraping_date': time.strftime('%Y-%m-%d %H:%M:%S')
    }
    
    if progress_callback:
        message = f"Completado: {len(filtered_products)} productos encontrados"
        progress_callback(100, message)
    
    logger.info(
        f"Scraping completado: {len(filtered_products)} productos "
        f"con descuento"
    )
    
    return result


def extract_product_data(container, min_discount=0):
    """Extrae datos de un contenedor de producto"""
    
    try:
        # Título completo (importante para identificación única)
        title_elem = container.find('h2', class_='a-size-mini')
        if not title_elem:
            title_elem = container.find('span', class_='a-size-medium')
        if not title_elem:
            title_elem = container.find('h2')
        
        # Extraer título completo desde el span interno o aria-label
        if title_elem:
            # Primero intentar obtener desde aria-label del h2
            title = title_elem.get('aria-label', '').strip()
            
            # Si no tiene aria-label, obtener desde el span interno
            if not title:
                span_elem = title_elem.find('span')
                title = span_elem.get_text().strip() if span_elem else ""
            
            # Fallback: texto directo del elemento
            if not title:
                title = title_elem.get_text().strip()
        else:
            title = "Sin título"
        
        
        # Buscar precios usando los nuevos selectores
        current_price = None
        original_price = None
        discount = 0
        
        # Método principal: buscar precio actual en span.a-offscreen
        price_spans = container.find_all('span', class_='a-offscreen')
        
        if price_spans:
            # Recorrer todos los spans y extraer los valores numéricos
            prices = []
            for span in price_spans:
                text = span.get_text().strip()
                if 'US$' in text:
                    try:
                        price_value = text.split('US$')[-1].strip().replace(
                            ',', ''
                        )
                        price_float = float(price_value)
                        prices.append(price_float)
                    except ValueError as e:
                     
                        continue
            
            if prices:
                current_price = prices[0]
                original_price = prices[-1] if len(prices) > 1 else prices[0]
               

        if not current_price:
            return None  # Skip si no tiene precio
        

        if original_price and original_price > current_price:
            discount = round(
                ((original_price - current_price) / original_price) * 100, 1
            )
        
        # Si no tenemos precio original, usar el actual como base
        if not original_price:
            original_price = current_price
        
        final_price = current_price
        
        # Rating
        rating_elem = container.find('span', class_='a-icon-alt')
        rating = 0
        if rating_elem:
            rating_text = rating_elem.get_text()
            try:
                rating = float(rating_text.split()[0])
            except ValueError:
                pass
        
        # URL del producto
        link_elem = container.find('a', class_='a-link-normal')
        if not link_elem:
            h2_elem = container.find('h2')
            link_elem = h2_elem.find('a') if h2_elem else None
        product_url = (
            f"https://www.amazon.com{link_elem.get('href')}"
            if link_elem else ""
        )
        
        # Imagen
        img_elem = container.find('img', class_='s-image')
        image_url = img_elem.get('src') if img_elem else ""
        
        # Costo de envío mejorado
        shipping_cost = "Unknown"
        is_free_shipping = False
        
        # Buscar diferentes variantes de envío gratis
        shipping_patterns = [
            lambda text: text and 'FREE' in text.upper(),
            lambda text: text and 'GRATIS' in text.upper(),
            lambda text: text and 'ENVÍO GRATIS' in text.upper(),
            lambda text: text and 'FREE SHIPPING' in text.upper(),
            lambda text: text and 'ENVIO GRATIS' in text.upper()
        ]
        
        for pattern in shipping_patterns:
            shipping_elem = container.find('span', string=pattern)
            if shipping_elem:
                shipping_cost = "FREE"
                is_free_shipping = True
                break
        
        # También buscar en textos que contengan "shipping"
        if not is_free_shipping:
            shipping_elem = container.find(
                'span',
                string=lambda text: text and 'shipping' in text.lower()
            )
            if shipping_elem and 'free' in shipping_elem.get_text().lower():
                shipping_cost = "FREE"
                is_free_shipping = True
        
        # Solo devolver si cumple el descuento mínimo
        if discount >= min_discount:
            product_data = {
                'title': title,
                'original_price': (
                    round(original_price, 2) if original_price
                    else current_price
                ),
                'current_price': round(current_price, 2),
                'final_price': round(final_price, 2),
                'discount': round(discount, 1),
                'discount_amount': (
                    round((original_price - current_price), 2)
                    if original_price else 0
                ),
                'rating': rating,
                'url': product_url,
                'image_url': image_url,
                'shipping_cost': shipping_cost,
                'is_free_shipping': is_free_shipping,
                'source': 'Amazon'
            }
            
            return product_data
        
        return None
        
    except Exception as e:
        logger.warning(f"Error extrayendo datos del producto: {e}")
        return None


def extract_detailed_shipping_info(session, product_url):
    """Extrae información detallada de envío e importación"""
    
    if not product_url:
        return {
            'shipping_cost_detailed': 'Unknown',
            'import_charges': 'Unknown',
            'total_cost': 'Unknown'
        }
    
    try:
        logger.info(
            f"Obteniendo detalles de envío para: {product_url[:50]}..."
        )
        
        # Hacer request a la página del producto
        response = session.get(product_url)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        shipping_cost_detailed = 'Unknown'
        import_charges = 'Unknown'
        total_cost = 'Unknown'
        
        # Buscar en el buybox (estructura principal de Amazon)
        buybox = soup.find('div', id='desktop_qualifiedBuyBox')
        if not buybox:
            buybox = soup.find('div', class_='a-box-inner')
        
        if buybox:
            # Buscar información de envío en amazonGlobal_feature_div
            amazon_global = buybox.find('div', id='amazonGlobal_feature_div')
            if amazon_global:
                # Buscar texto con información de envío e importación
                shipping_text = amazon_global.get_text()
                
                # Extraer costos usando regex o búsqueda de texto
                import re
                
                # Buscar patrón: "Sin cargos de importación"
                import_pattern = r'sin cargos de importación|no import charges'
                # Buscar patrón: "US$X.XX de envío"
                shipping_pattern = (
                    r'US\$(\d+\.?\d*)\s*de envío|'
                    r'shipping.*US\$(\d+\.?\d*)'
                )
                
                if re.search(import_pattern, shipping_text, re.IGNORECASE):
                    import_charges = 'FREE'
                
                shipping_match = re.search(
                    shipping_pattern, shipping_text, re.IGNORECASE
                )
                if shipping_match:
                    shipping_cost = (
                        shipping_match.group(1) or shipping_match.group(2)
                    )
                    shipping_cost_detailed = f'US${shipping_cost}'
            
            # Buscar en delivery block para envío gratis
            delivery_block = buybox.find('div', id='deliveryBlockMessage')
            if delivery_block:
                delivery_text = delivery_block.get_text().lower()
                keywords = ['gratis', 'free', 'sin costo']
                if any(keyword in delivery_text for keyword in keywords):
                    if 'envío' in delivery_text or 'delivery' in delivery_text:
                        shipping_cost_detailed = 'FREE'
        
        # Buscar en la tabla de costos (método alternativo)
        cost_table = soup.find('table', class_='a-lineitem')
        if cost_table:
            rows = cost_table.find_all('tr')
            
            for row in rows:
                tds = row.find_all('td')
                if len(tds) >= 3:
                    label_td = tds[0]
                    price_td = tds[2]
                    
                    label_text = label_td.get_text().strip().lower()
                    price_text = price_td.get_text().strip()
                    
                    # Buscar envío
                    shipping_keywords = ['envío', 'shipping', 'amazonglobal']
                    if any(keyword in label_text for keyword in shipping_keywords):
                        shipping_cost_detailed = price_text
                    
                    # Buscar cargos de importación
                    import_keywords = ['importación', 'import', 'cargos estimados']
                    if any(keyword in label_text for keyword in import_keywords):
                        import_charges = price_text
                    
                    # Buscar total
                    if 'total' in label_text:
                        total_cost = price_text
        
        # Buscar envío gratis si aún no encontramos nada
        if shipping_cost_detailed == 'Unknown':
            free_shipping_patterns = [
                'free shipping',
                'envío gratis',
                'free delivery',
                'entrega gratis',
                'sin costo de envío'
            ]
            
            for pattern in free_shipping_patterns:
                shipping_elem = soup.find(
                    string=lambda text: text and pattern in text.lower()
                )
                if shipping_elem:
                    shipping_cost_detailed = 'FREE'
                    break
        
        # Si encontramos envío e importación pero no total, calcularlo
        if (shipping_cost_detailed != 'Unknown' and 
                import_charges != 'Unknown' and total_cost == 'Unknown'):
            
            try:
                if (shipping_cost_detailed == 'FREE' and 
                        import_charges == 'FREE'):
                    total_cost = 'FREE'
                elif (shipping_cost_detailed != 'FREE' and 
                      import_charges == 'FREE'):
                    total_cost = shipping_cost_detailed
                # Si ambos tienen costo, necesitaríamos sumarlo
            except Exception:
                pass
        
        return {
            'shipping_cost_detailed': shipping_cost_detailed,
            'import_charges': import_charges,
            'total_cost': total_cost
        }
        
    except Exception as e:
        logger.warning(f"Error obteniendo detalles de envío: {e}")
        return {
            'shipping_cost_detailed': 'Unknown',
            'import_charges': 'Unknown', 
            'total_cost': 'Unknown'
        }


def save_products_to_db(products, search_query, progress_callback=None):
    """
    Guarda productos en la base de datos.
    - Busca productos existentes por título para evitar duplicados
    - Crea registros en PriceHistory para cada scraping
    """
    from apps.scraping_manager.models import ScrapingTask
    
    saved_count = 0
    new_products = 0
    price_histories = 0
    
    # Intentar obtener la tarea actual del contexto
    current_task = None
    try:
        # Si hay una tarea en ejecución, obtenerla
        current_task = ScrapingTask.objects.filter(
            status='STARTED'
        ).order_by('-started_at').first()
    except Exception:
        pass
    
    for i, product_data in enumerate(products):
        try:
            # Progreso opcional
            if progress_callback and i % 10 == 0:
                progress = 95 + (i / len(products)) * 4  # 95-99%
                progress_callback(
                    int(progress),
                    f"Guardando producto {i+1}/{len(products)}"
                )
            
            # Obtener o crear producto basado en título único
            product, created = Product.get_or_create_product(
                title=product_data['title'],
                url=product_data['url'],
                source='Amazon',
                description=product_data.get('description', ''),
                current_price=product_data.get('current_price'),
                original_price=product_data.get('original_price'),
                discount_percentage=product_data.get('discount', 0),
                rating=product_data.get('rating'),
                image_url=product_data.get('image_url', ''),
                category=product_data.get('category', ''),
                is_available=True,
                scraping_task=current_task,
            )
            
            if created:
                new_products += 1
                logger.info(f"Nuevo producto creado: {product.title[:50]}...")
            else:
                logger.info(
                    f"Producto existente encontrado: {product.title[:50]}..."
                )
            
            # Crear siempre registro en PriceHistory
            PriceHistory.objects.create(
                product=product,
                current_price=product_data.get('current_price'),
                original_price=product_data.get('original_price'),
                discount_percentage=product_data.get('discount', 0),
                rating=product_data.get('rating'),
                is_available=True,
                search_classification=search_query,  # Búsqueda
                scraping_task=current_task,
            )
            price_histories += 1
            saved_count += 1
            
        except Exception as e:
            title = product_data.get('title', 'Unknown')
            logger.error(f"Error guardando producto '{title}': {e}")
    
    logger.info(
        f"Guardado completado: {new_products} productos nuevos, "
        f"{price_histories} registros de precio, "
        f"{saved_count} productos procesados"
    )
    
    return {
        'total_processed': saved_count,
        'new_products': new_products,
        'price_histories': price_histories,
    }
