import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import api_view
from django.shortcuts import get_object_or_404, render
from django.http import JsonResponse
from django.views.generic import TemplateView
from django.db.models import Q, Count, Max, Min, Avg, Case, When, F, DecimalField
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from .models import Product, PriceHistory


class ProductListView(APIView):
    """API para listar productos"""
    
    def get(self, request):
        products = Product.objects.filter(is_available=True)[:50]
        data = []
        
        for product in products:
            data.append({
                'id': product.id,
                'title': product.title,
                'current_price': product.current_price,
                'original_price': product.original_price,
                'discount_percentage': product.discount_percentage,
                'rating': product.rating,
                'url': product.url,
                'image_url': product.image_url,
                'source': product.source,
                'scraped_at': product.scraped_at
            })
        
        return Response(data)


class ProductDetailView(APIView):
    """API para detalles de un producto"""
    
    def get(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
            data = {
                'id': product.id,
                'title': product.title,
                'description': product.description,
                'current_price': product.current_price,
                'original_price': product.original_price,
                'discount_percentage': product.discount_percentage,
                'rating': product.rating,
                'url': product.url,
                'image_url': product.image_url,
                'source': product.source,
                'category': product.category,
                'scraped_at': product.scraped_at,
                'savings': product.savings
            }
            return Response(data)
        except Product.DoesNotExist:
            return Response({'error': 'Producto no encontrado'}, status=404)


class ProductPriceHistoryView(TemplateView):
    """Vista para mostrar el historial de precios de un producto"""
    template_name = 'products/price_history.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        product_id = kwargs.get('pk')
        
        try:
            product = Product.objects.get(id=product_id)
            history = PriceHistory.objects.filter(
                product=product
            ).order_by('-recorded_at')
            
            # Si no hay historial, crear un registro con el precio actual
            if not history.exists() and product.current_price:
                original_price = (product.original_price or
                                  product.current_price)
                PriceHistory.objects.create(
                    product=product,
                    current_price=product.current_price,
                    original_price=original_price,
                    discount_percentage=product.discount_percentage,
                    is_available=product.is_available,
                    scraping_task=product.scraping_task
                )
                # Recargar el historial después de crear el registro
                history = PriceHistory.objects.filter(
                    product=product
                ).order_by('-recorded_at')
            
            context.update({
                'product': product,
                'price_history': history[:50],  # Limitar a 50 registros
            })
        except Product.DoesNotExist:
            context['error'] = 'Producto no encontrado'
        
        return context


@api_view(['GET'])
def price_history_api(request, product_id):
    """API para obtener historial de precios en formato JSON"""
    try:
        product = get_object_or_404(Product, id=product_id)
        history = PriceHistory.objects.filter(
            product=product
        ).order_by('-recorded_at')[:50]
        
        data = {
            'product': {
                'id': product.id,
                'title': product.title,
                'current_price': float(product.current_price or 0),
                'source': product.source,
            },
            'history': [
                {
                    'id': record.id,
                    'current_price': float(record.current_price),
                    'original_price': float(record.original_price or 0),
                    'discount_percentage': record.discount_percentage,
                    'recorded_at': record.recorded_at.isoformat(),
                    'is_available': record.is_available,
                }
                for record in history
            ]
        }
        
        return JsonResponse(data)
        
    except Product.DoesNotExist:
        return JsonResponse({'error': 'Producto no encontrado'}, status=404)


@api_view(['POST'])
def price_history_by_title(request):
    """
    API para obtener historial de precios por título del producto,
    retornando datos para gráfica de línea (precio y precio sin descuento).
    """
    import json
    print("Procesando solicitud de historial de precios por título")
    try:
        data = json.loads(request.body)
        title = data.get('title')
        source = data.get('source', 'Amazon')

        if not title:
            return JsonResponse({'error': 'Título requerido'}, status=400)

        # Generar hash del título para buscar
        title_hash = Product.generate_title_hash(title)

        print(f"Buscando producto por título: {title} (hash: {title_hash})")
        
        # Buscar registros directamente en PriceHistory
        # usando el producto que coincida con el título
        history = PriceHistory.objects.filter(
            product__title_hash=title_hash,
            product__source=source
        ).order_by('recorded_at')
        
        if not history.exists():
            print(f"No se encontró historial para el título: {title}")
            return JsonResponse({
                'product_title': title,
                'price_history': [],
                'datasets': {
                    'sale_price': [],
                    'original_price': [],
                    'dates': []
                }
            })

        # Obtener el producto del primer registro para información adicional
        product = history.first().product
        print(f"Producto encontrado: {product.title} (ID: {product.id})")

        # Preparar datos para la gráfica de líneas
        sale_price = []
        original_price = []
        dates = []

        for record in history:
            sale_price.append(float(record.current_price))
            original_price.append(
                float(record.original_price)
                if record.original_price
                else float(record.current_price)
            )
            dates.append(record.recorded_at.isoformat())
        print(f"Historial de precios encontrado: {len(history)} registros")
        response_data = {
            'product_title': product.title,
            'product_id': product.id,
            'source': product.source,
            'datasets': {
                'sale_price': sale_price,
                'original_price': original_price,
                'dates': dates
            },
            'total_records': len(sale_price)
        }

        return JsonResponse(response_data)

    except json.JSONDecodeError:
        return JsonResponse({'error': 'JSON inválido'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


class ProductSearchView(TemplateView):
    """Vista para buscar productos en la base de datos"""
    template_name = 'products/product_search.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        search_query = self.request.GET.get('q', '').strip()
        page = self.request.GET.get('page', 1)
        per_page = self.request.GET.get('per_page', '10')
        
        # Validar per_page
        try:
            per_page = int(per_page)
            if per_page not in [10, 25, 50, 100]:
                per_page = 10
        except (ValueError, TypeError):
            per_page = 10
        
        context['search_query'] = search_query
        context['per_page'] = per_page
        context['products'] = []
        context['total_results'] = 0
        context['page_obj'] = None
        
        if search_query:
            # Buscar productos que contengan el término de búsqueda
            products_queryset = Product.objects.filter(
                Q(title__icontains=search_query)
            ).annotate(
                history_count=Count('price_history'),
                latest_price=Max('price_history__current_price'),
                min_price=Min('price_history__current_price'),
                max_price=Max('price_history__current_price'),
                avg_price=Avg('price_history__current_price'),
                latest_record=Max('price_history__recorded_at')
            ).filter(
                history_count__gt=0  # Solo productos con historial
            ).order_by('-latest_record')
            
            # Paginación
            paginator = Paginator(products_queryset, per_page)
            context['total_results'] = paginator.count
            
            try:
                page_obj = paginator.page(page)
            except PageNotAnInteger:
                page_obj = paginator.page(1)
            except EmptyPage:
                page_obj = paginator.page(paginator.num_pages)
            
            context['products'] = page_obj
            context['page_obj'] = page_obj
            context['paginator'] = paginator
        
        return context


@api_view(['GET'])
def product_history_detail(request, product_id):
    """API para obtener el historial detallado de un producto"""
    try:
        product = get_object_or_404(Product, id=product_id)
        
        # Obtener todo el historial ordenado por fecha descendente
        history = PriceHistory.objects.filter(
            product=product
        ).order_by('-recorded_at')
        
        data = {
            'product': {
                'id': product.id,
                'title': product.title,
                'source': product.source,
                'url': product.url,
                'image_url': product.image_url,
            },
            'history': [
                {
                    'id': record.id,
                    'current_price': float(record.current_price),
                    'original_price': float(record.original_price or 0),
                    'discount_percentage': record.discount_percentage,
                    'recorded_at': record.recorded_at.isoformat(),
                    'recorded_at_formatted': record.recorded_at.strftime(
                        '%d/%m/%Y %H:%M'
                    ),
                    'is_available': record.is_available,
                    'search_classification': record.search_classification,
                    'savings': float(record.savings),
                }
                for record in history
            ],
            'stats': {
                'total_records': history.count(),
                'latest_price': float(history.first().current_price) if history.exists() else 0,
                'min_price': min([float(h.current_price) for h in history]) if history.exists() else 0,
                'max_price': max([float(h.current_price) for h in history]) if history.exists() else 0,
            }
        }
        
        return JsonResponse(data)
        
    except Product.DoesNotExist:
        return JsonResponse({'error': 'Producto no encontrado'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


class DropshippingView(TemplateView):
    """Vista para la página de dropshipping con productos del día"""
    template_name = 'products/dropshipping.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Importar configuración y servicio de divisas
        from .dropshipping_config import DropshippingConfig
        from .currency_service import CurrencyService
        
        # Obtener configuración del margen de ganancia
        profit_margin = DropshippingConfig.get_profit_margin()
        
        # Obtener fecha actual en zona horaria configurada (Colombia)
        from django.utils import timezone
        
        # Django usará automáticamente la zona horaria configurada en settings
        today = timezone.localtime().date()
        
        # Filtrar productos scrapeados hoy y disponibles
        products_queryset = Product.objects.filter(
            scraped_at__date=today,
            is_available=True
        ).order_by('-discount_percentage', '-scraped_at')
        
        # Crear lista con precios calculados para mostrar al cliente
        products = []
        for product in products_queryset:
            try:
                current_price = float(product.current_price or 0)
                original_price = float(product.original_price or 0)
                
                # Solo procesar productos con precio válido
                if current_price > 0 or original_price > 0:
                    # Calcular precios con margen incluido
                    # El cliente verá estos como precios originales
                    
                    if current_price > 0 and original_price > 0:
                        # Producto con descuento
                        factor = (1 + profit_margin / 100)
                        customer_original_price = original_price * factor
                        customer_current_price = current_price * factor
                        
                        # Mantener el mismo porcentaje de descuento visual
                        discount_percentage = product.discount_percentage
                    elif current_price > 0:
                        # Solo precio actual
                        factor = (1 + profit_margin / 100)
                        customer_current_price = current_price * factor
                        customer_original_price = customer_current_price
                        discount_percentage = 0
                    else:
                        # Solo precio original
                        factor = (1 + profit_margin / 100)
                        customer_original_price = original_price * factor
                        customer_current_price = customer_original_price
                        discount_percentage = 0
                    
                    # Convertir precios a COP
                    current_cop = CurrencyService.usd_to_cop(
                        customer_current_price
                    )
                    original_cop = CurrencyService.usd_to_cop(
                        customer_original_price
                    )
                    
                    # Asignar precios calculados al producto
                    product.customer_current_price = round(
                        customer_current_price, 2
                    )
                    product.customer_original_price = round(
                        customer_original_price, 2
                    )
                    product.customer_current_price_cop = current_cop
                    product.customer_original_price_cop = original_cop
                    product.customer_current_price_cop_formatted = (
                        CurrencyService.format_cop_price(current_cop)
                    )
                    product.customer_original_price_cop_formatted = (
                        CurrencyService.format_cop_price(original_cop)
                    )
                    product.display_discount = discount_percentage
                    
                    # Mantener precios reales para cálculos internos
                    product.real_current_price = current_price
                    product.real_original_price = original_price
                    
                    products.append(product)
            except (TypeError, ValueError):
                # Omitir productos con precios inválidos
                continue
        
        context.update({
            'products': products,
            'profit_margin': profit_margin,
            'whatsapp_number': DropshippingConfig.get_whatsapp_number(),
            'products_count': len(products),
            'today': today,
            'today_formatted': today.strftime('%d/%m/%Y'),
            'current_time_colombia': timezone.localtime(),
            'message_template': DropshippingConfig.get_message_template(),
            'trm_info': CurrencyService.get_trm_info()
        })
        
        return context


class DropshippingConfigView(TemplateView):
    """Vista para administrar la configuración de dropshipping"""
    template_name = 'products/dropshipping_config.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from .dropshipping_config import DropshippingConfig
        from .currency_service import CurrencyService
        
        context.update({
            'current_margin': DropshippingConfig.get_profit_margin(),
            'min_margin': DropshippingConfig.MIN_PROFIT_MARGIN,
            'max_margin': DropshippingConfig.MAX_PROFIT_MARGIN,
            'whatsapp_number': DropshippingConfig.get_whatsapp_number(),
            'message_template': DropshippingConfig.get_message_template(),
            'trm_info': CurrencyService.get_trm_info()
        })
        
        return context
    
    def post(self, request, *args, **kwargs):
        from .dropshipping_config import DropshippingConfig
        from django.contrib import messages
        from django.http import HttpResponseRedirect
        
        new_margin = request.POST.get('profit_margin')
        if new_margin:
            try:
                margin_value = float(new_margin)
                if DropshippingConfig.set_profit_margin(margin_value):
                    messages.success(
                        request, 
                        f'Margen de ganancia actualizado a {margin_value}%'
                    )
                else:
                    messages.error(
                        request,
                        f'El margen debe estar entre '
                        f'{DropshippingConfig.MIN_PROFIT_MARGIN}% y '
                        f'{DropshippingConfig.MAX_PROFIT_MARGIN}%'
                    )
            except ValueError:
                messages.error(request, 'Por favor ingresa un número válido')
        
        return HttpResponseRedirect(request.path)
