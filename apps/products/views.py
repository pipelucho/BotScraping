from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import api_view
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.views.generic import TemplateView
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
